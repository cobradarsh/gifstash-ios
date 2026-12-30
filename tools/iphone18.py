"""Drives GIF Stash on an iPhone without a jailbreak (iOS 27) over USB. Uses the steps of postshot/tools/iphone18.py (screen,
tap, hold, swipe, open, restart, openurl, infront, sleep; that project lies next to this one) and adds:

    hooks on | off              test hooks of the app (App/GSDiag.m); needs the Dev-signed copy (get-task-allow). "off" also
                                removes their log and pictures
    diag <command?query> [s]    run one, e.g. diag state, diag import?url=...  and print its answer (waits up to s seconds)
    shot <name>                 picture of the screen whatever is in front (screen: only while the app is)
    note <text>                 print a line

    python tools/iphone18.py <steps file> [folder for the pictures]
"""
import asyncio
import contextlib
import json
import os
import sys
import time

BID = os.environ.setdefault("PS_BUNDLE", "com.cobradarsh.gifstash")
os.environ["PS_FINAL"] = "1"  # the app has no PostShot helper to ask
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "postshot", "tools"))
import iphone18 as base  # noqa: E402
from pymobiledevice3.lockdown import create_using_usbmux  # noqa: E402
from pymobiledevice3.remote.core_device.hid_service import touch_session  # noqa: E402
from pymobiledevice3.remote.userspace_tunnel import UserspaceRsdTunnel  # noqa: E402
from pymobiledevice3.services.dvt.instruments.dvt_provider import DvtProvider  # noqa: E402
from pymobiledevice3.services.dvt.instruments.process_control import ProcessControl  # noqa: E402
from pymobiledevice3.services.dvt.instruments.screenshot import Screenshot  # noqa: E402
from pymobiledevice3.services.house_arrest import HouseArrestService  # noqa: E402

CACHES = "/Library/Caches/"
MARK, LOG = CACHES + "gs-diag", CACHES + "gs-diag.log"


class Stash(base.Phone):
    async def lines(self):
        try:
            return (await self.files.get_file_contents(LOG)).decode("utf-8", "replace").splitlines()
        except Exception:
            return []

    async def diag(self, command, seconds):
        event, before = command.partition("?")[0], len(await self.lines())
        await super().run(["openurl gifstash://_diag/" + command])
        end = time.time() + seconds
        while time.time() < end:
            for line in (await self.lines())[before:]:
                answer = json.loads(line)
                if answer.pop("event") == event:
                    answer.pop("t", None)
                    print("   ", json.dumps(answer, ensure_ascii=False)[:1800], flush=True)
                    return True
            await asyncio.sleep(0.25)
        print("    no answer to", command)
        return False

    async def run(self, steps):
        for line in (s.strip() for s in steps):
            what, _, rest = line.partition(" ")
            if not line or line.startswith("#"):
                continue
            if what == "note":
                print("==", rest, flush=True)
            elif what == "shot":
                print(">", line, flush=True)
                await self.picture(rest)
            elif what == "hooks":
                print(">", line, flush=True)
                if rest == "on":
                    await self.files.set_file_contents(MARK, b"1")
                else:
                    for name in await self.files.listdir(CACHES):
                        if name.startswith("gs-"):
                            await self.files.rm(CACHES + name, force=True)
            elif what == "diag":
                print(">", line, flush=True)
                command, _, seconds = rest.partition(" ")
                if not await self.diag(command, float(seconds or 8)):
                    return False
            elif not await super().run([line]):
                return False
        return True


async def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        steps = f.read().splitlines()
    out = sys.argv[2] if len(sys.argv) > 2 else "shots18"
    os.makedirs(out, exist_ok=True)
    async with UserspaceRsdTunnel(serial=base.UDID) as rsd:
        async with DvtProvider(rsd) as dvt, ProcessControl(dvt) as pc, Screenshot(dvt) as shots:
            usb = await create_using_usbmux(serial=base.UDID)
            wants = [s.strip().split(" ")[0] for s in steps if s.strip()]
            files = await HouseArrestService.create(usb, BID) if {"hooks", "diag"} & set(wants) else None
            async with touch_session(rsd) if any(s.strip().startswith(base.TOUCHES) for s in steps) else contextlib.nullcontext() as touch:
                phone = Stash(pc, shots, files, out, touch)
                phone.usb, phone.rsd = usb, rsd
                watching = asyncio.create_task(phone.watch(dvt))
                if touch:
                    phone.touch_id = await touch.active_touchscreen_service_id()
                try:
                    return await phone.run(steps)
                finally:
                    watching.cancel()
                    await asyncio.wait([watching])
                    if files:
                        await files.close()


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main()) else 1)
