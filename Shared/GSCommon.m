#import "GSCommon.h"
#include <TargetConditionals.h>
#include <dlfcn.h>
#include <mach/mach.h>
#if TARGET_OS_IPHONE
#include <os/proc.h>
#endif

NSString *const GSErrorDomain = @"GifStash";
NSString *const GSAppGroup = @"group.com.cobradarsh.gifstash";
NSString *const GSChangedDarwinName = @"com.cobradarsh.gifstash.changed";

NSError *GSMakeError(GSErrorCode code, NSString *message) {
    return [NSError errorWithDomain:GSErrorDomain code:code userInfo:@{NSLocalizedDescriptionKey: message ?: @"Something went wrong."}];
}

NSString *GSSignedGroup(void) {
    static NSString *group;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        NSFileManager *files = NSFileManager.defaultManager;
        if ([files containerURLForSecurityApplicationGroupIdentifier:GSAppGroup]) {
            group = GSAppGroup;
            return;
        }
        // iOS has no public call for "what am I signed with". These two are in its Security framework on every version.
        void *security = dlopen("/System/Library/Frameworks/Security.framework/Security", RTLD_LAZY);
        CFTypeRef (*fromSelf)(CFAllocatorRef) = security ? dlsym(security, "SecTaskCreateFromSelf") : NULL;
        CFTypeRef (*valueOf)(CFTypeRef, CFStringRef, CFErrorRef *) = security ? dlsym(security, "SecTaskCopyValueForEntitlement") : NULL;
        CFTypeRef task = fromSelf && valueOf ? fromSelf(NULL) : NULL;
        if (!task) return;
        id names = CFBridgingRelease(valueOf(task, CFSTR("com.apple.security.application-groups"), NULL));
        CFRelease(task);
        for (id name in [names isKindOfClass:NSArray.class] ? names : @[]) {
            if (![name isKindOfClass:NSString.class] || ![files containerURLForSecurityApplicationGroupIdentifier:name]) continue;
            group = name;
            break;
        }
    });
    return group;
}

double GSFootprintMB(void) {
    task_vm_info_data_t info;
    mach_msg_type_number_t count = TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, (task_info_t)&info, &count) != KERN_SUCCESS) return -1;
    return info.phys_footprint / 1048576.0;
}

double GSAvailableMB(void) {
#if TARGET_OS_IPHONE
    return os_proc_available_memory() / 1048576.0;
#else
    return -1;
#endif
}

NSString *GSByteString(long long bytes) {
    if (bytes < 1000) return [NSString stringWithFormat:@"%lld B", bytes];
    if (bytes < 1000 * 1000) return [NSString stringWithFormat:@"%.0f KB", bytes / 1000.0];
    if (bytes < 10 * 1000 * 1000) return [NSString stringWithFormat:@"%.1f MB", bytes / 1000000.0];
    if (bytes < 1000LL * 1000 * 1000) return [NSString stringWithFormat:@"%.0f MB", bytes / 1000000.0];
    return [NSString stringWithFormat:@"%.1f GB", bytes / 1000000000.0];
}
