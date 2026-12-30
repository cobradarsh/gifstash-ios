# GIF Stash for iPhone

Saves GIFs and short videos from X (Twitter) as real `.gif` files and keeps them in one place, ready to send in
any chat. Built for an iPhone 14 Pro Max on iOS 16.5 and installed with TrollStore.

- **Save without leaving X**: hold a GIF or video, "Share via…", pick **GIF Stash**. A card shows the progress,
  then the saved clip playing, with a "Copy GIF" button; it closes by itself.
- **Or from a link**: copy a post's link, open the app and tap **+** (the app offers it when it sees a link on
  the clipboard). `gifstash://add?url=<link>` does the same from Shortcuts.
- **Library**: a two-column wall of the clips, all playing (hardware-decoded MP4, 120 Hz scrolling, true black).
  Search by account, the post's words, or a name you gave the clip. Star favourites.
- **Send**: tap a clip for Share GIF / Copy GIF / Share as Video, or hold it for the same menu. A clip can also be
  dragged out of the app.
- **Keyboard**: the saved clips inside any chat, on black. Switch on GIF Stash under Settings › GIF Stash › Keyboards and
  allow Full Access (that is what lets a keyboard read the shared library and write to the clipboard; it has no
  letter keys and makes no network calls). Tap a clip, tap the message box, Paste. "Keyboard plays clips" in the
  app's menu turns the moving previews into stills.
- Each clip is kept twice: the GIF (what chats want) and the original MP4 (smaller and sharper, for apps that
  take video). "Remake GIF" in a clip's More menu makes the GIF again at another quality.

## GIF Stash Button (the tweak, `Tweak/`)

For a jailbroken iPhone (RootHide, ElleKit): a button in the bar under the system keyboard, left of the dictation
key (or of the button another tweak put there). Tap it and the saved clips take the keyboard's place, playing;
tap one and its GIF is put on the clipboard and pasted into the message being written. The button shows GIF
Stash's icon as the active SnowBoard theme draws it, and the picker takes its accent colour from that icon.

- A chat app cannot read GIF Stash's container, so the tweak's SpringBoard half keeps a copy of the library in
  `<jailbreak root>/var/mobile/Library/GifStash` made of hard links (no extra space), brought up to date whenever
  the app or its extensions change the library and whenever a picker opens. The themed icon is copied there too.
- The app half hooks `-[UIKeyboardDockView layoutSubviews]` (plain runtime calls, no hooking library) and does
  nothing else until the button is pressed. iOS keeps two keyboard bars (a stand-in and the real one); both get
  the button, the visible one is used.
- The picker is a direct subview of the keyboard's window, not of `UIInputSetHostView`: that view offers every
  touch to the keyboard first, so anything laid over the keys from inside it never gets a tap (1.0.1 did this,
  and taps on a clip typed letters). While the picker is open the keyboard's content takes no touches.
- Built by `.github/workflows/tweak.yml` (Theos, roothide scheme, arm64 + arm64e); package `com.adarsh.gifstashkey`.
- Test hooks: with the file `diag` in that folder, numbered lines in `cmd.txt` (`field`, `state`, `tap`, `pick 0`,
  `shot <name>`, ...; see `Tweak/GifStashKeyDebug.m`) are run by the app in front, which logs to its own `tmp`.

## On an iPhone without a jailbreak (1.2.0 and later)

Signed with somebody else's certificate, the copy has that certificate's app group instead of its own. `GSSignedGroup()`
asks the system what the copy is signed with; the library then lies in the folder `GifStash` of that group (which every
app of the certificate shares, hence a name of its own), and the settings' names begin with `gifstash.`. An app signed for
the same group can put clips there: VidGrab inside a sideloaded X does (`<id>.gif`, `.mp4`, `.jpg`, and the `.json` last,
then the Darwin notification `com.cobradarsh.gifstash.changed`).

About keyboards, seen on iOS 27.0:

- A keyboard gets the height it asks for only when its content is tied to its view by constraints.
- The strip above a third-party keyboard and the globe row below it are drawn by the app one types in
  (`UIKBInputBackdropView`), which also cuts the keyboard's picture off at its edges. They keep iOS's colour: painting beyond
  the edges and answering YES to `_usesCustomBackground` in the keyboard changed nothing.
- A keyboard can insert text and nothing else (`insertText:` is all its interface has), so a GIF has to go through the
  clipboard and the user's tap on Paste.
- With two clips playing the keyboard uses about 12 MB; iOS leaves it about 165 MB more.

`tools/iphone18.py` drives the app over USB (it needs the Dev-signed copy for the test hooks).

## How a post is read

The public feed that X's own embed widget uses (`cdn.syndication.twimg.com/tweet-result`): no account, no keys.
**Refused since at least 30 December 2026**: it answers these requests with 403 (tried from two networks), while X's widget
sends something more now, hidden on purpose. So saving from a link and from the share sheet does not work until another way
is found; the app says so. VidGrab's way does not need it.
Posts that X only shows to signed-in accounts (age-restricted, private) cannot be read this way; the app says so.
`…/video/2` in a link picks that one clip of a post; otherwise every GIF and video of the post is saved.

## The GIF

`Shared/GSGifWriter.c` is the app's own encoder (ImageIO keeps every frame in memory until the end, which a share
extension cannot afford). A palette per frame (median cut), and from the second frame on only the pixels that
moved more than a few levels are drawn again; the rest is written as see-through. Settings:

| Quality  | Long side | Frames a second | Notes |
|----------|-----------|-----------------|-------|
| Small    | 320 px    | up to 12        | |
| Balanced | 480 px    | up to 16        | the default; every second frame of a 24 to 30 fps video |
| High     | 640 px    | up to 30        | every frame, smoothed gradients (error diffusion) |

A GIF covers at most the first 20 seconds of a video, and one that comes out above 20 MB is made again one
quality lower.

## Layout

- `Shared/` is compiled into both the app and the share extension: `GSTweet` (links, the feed), `GSImporter`
  (link to saved clip), `GSGifMaker` + `GSGifWriter` (video to GIF), `GSStore` (the library), `GSLoopView`.
- `App/` the app, `Share/` the share extension (`PlugIns/Share.appex`).
- The library lives in the app group container `group.com.cobradarsh.gifstash`, folder `Stash`: per clip
  `<id>.json`, `<id>.gif`, `<id>.mp4`, `<id>.jpg`. No index file, so the app and the extension cannot trip over
  each other.

## Build

No Xcode project. `build.sh` compiles with `xcrun clang`, signs ad hoc with the TrollStore entitlements and zips
`build/GifStash.ipa`; `.github/workflows/build.yml` runs it on every push to `main`, after `tests/run.sh`
(links, the feed's format, the encoder read back with ImageIO, a generated video turned into a GIF at each
quality). A further step saves a real post end to end; it needs the network and does not fail the build.

`tools/phone.sh install <ipa>` installs over SSH.

## Test hooks

Off unless `Library/Caches/gs-diag` exists in the app's data container when the app starts
(`tools/phone.sh enable`). Then `gifstash://_diag/<command>` writes its answer to `Library/Caches/gs-diag.log`:
`state`, `import?url=`, `gifcheck?id=`, `open?id=`, `dismiss`, `copy?id=`, `delete?id=`, `kb?do=on|off` (the keyboard's own
notes), `field?do=look|off` (a text box that takes pictures), `search`, `snapshot?name=`.
