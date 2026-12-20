# Tartarus interface: "Abyss"

A full interface design for Tartarus (issue #6): 8 screens, desktop 1440 and phone 390, night and day mode, plus a components page and the design tokens.

**Figma (view only, no login needed):** https://www.figma.com/design/m3KwZAxwjRNfAuC8DJba8x/Tartarus-design?node-id=0-1

## The idea

Tartarus is where you go to find what an image is hiding, so the design is built around the one picture that explains steganography best: **an image split into its bit planes.**

The upload screen's hero is the red channel of a real sample image, split into its 8 bit planes and floating in 3D. The top planes show the picture. The lower ones turn to noise, except plane 0, where a flag glows as a line of text. You can drag it to turn it. The same planes then appear, flat and full size, in the results screen's bit-plane tab, so the first thing a visitor sees is a preview of what the tool will do for them.

**Why night first.** CTF players work at night, on laptops, next to terminals and hex editors that are dark. A dark default reads as a tool built for them, and it lets the crimson accent carry light the way the brief's red stamps carry ink. The brief's paper look is kept as a complete day mode. Both come from the same tokens, and the day values are exactly the ones already merged in `frontend/src/styles/tokens.css`.

**The brief, kept:**
- crimson accent on sumi ink
- red stamp verdicts
- an ensō brush-circle loader
- sliding tab panels
- a night mode and a paper mode
- the "captured" seal, the one place the mincho face appears
- cherry blossom, composed like a classic ink-and-blossom print and drawn in code in that print's proportions, sized to the first screen so it is all in view on landing: an angular, tapering bough rises from the bottom-right corner, and the same bough, mirrored and flattened, reaches along the top-left corner above the headline. Mountain ranges stand on the left and continue lower on the right, a lake lies in front with faint reflections and ripples, a torii stands at the water's edge, a three-tiered pagoda with curling eaves, columned walls, balustrades and a ringed spire stands against an ink-wash moon, and soft clouds with mist streaks drift at the top. The landscape is kept faint (fainter still in day mode) and the branches dimmed, all behind the content; the headline and caption carry a soft paper halo. Both branches sway gently, and petals ride a gusting wind from right to left, tumbling in 3D; they also drift across the 404 and 429 screens.
- one light source: a very soft light falls across every page from the top-right corner, a faint warm glow with slow, blurred shafts. Rose at night, warm gold by day. It sets the direction the rest of the lighting follows.
- seigaiha waves: a faint wave pattern rises into the footer on every screen, tinted crimson at night and blossom pink by day

**Hacker feel from what it does**, not from costume:
- keyboard first (`Ctrl K` command bar, `/` search, `1` to `4` for result tabs, arrow keys through bit planes)
- a live tool log
- a hex view with the flag highlighted in the real bytes
- copy buttons wherever a flag appears

## Everything on screen is real

`assets/challenge.png` was drawn in code for this design. It hides a flag three ways:
- a text comment in a PNG `tEXt` chunk
- a flag written as text in red bit plane 0
- a ZIP glued on after the image's `IEND`

Every number the screens show was read from that file: the hex rows, the offsets `0x6F803` and `0x6F80F`, the SHA-256, all 32 bit-plane tiles packed in `assets/planes.png` (each tile picked out with CSS `background-position` / `mask-position`), and the 139 trailing bytes. Tool output follows what `file`, `exiftool`, `pngcheck`, `binwalk` and `strings` print for it.

## Open it

The prototype is plain HTML, CSS and JS with no build step. Serve the folder so the plane masks load:

```sh
cd design/VyomVyas4765
python -m http.server 8000
```

Then open http://localhost:8000. Each screen has its own address, and `&theme=day` switches to paper mode:

| Screen | Address | Exports |
|---|---|---|
| Landing / upload | `index.html?screen=upload` | `01-upload-*` |
| Analysis in progress | `index.html?screen=analysis` | `02-analysis-*` |
| Results: tool cards | `index.html?screen=results` | `03-results-findings-*` |
| Results: bit-plane grid | `index.html?screen=results&tab=planes` | `04-results-bit-planes-*` |
| Results: hex view | `index.html?screen=results&tab=hex` | `05-results-hex-*` |
| Results: downloads | `index.html?screen=results&tab=downloads` | `06-results-downloads-*` |
| History | `index.html?screen=history` | `07-history-*` |
| History, empty | `index.html?screen=history&state=empty` | — (in prototype) |
| Wiki article | `index.html?screen=wiki` | `09-wiki-article-*` |
| Cheatsheet | `index.html?screen=cheatsheet` | `10-cheatsheet-*` |
| 404 | `index.html?screen=notfound` | `11-not-found-404-*` |
| Server error | `index.html?screen=notfound&state=error` | — (in prototype) |
| Rate limited | `index.html?screen=limited` | `13-rate-limited-429-*` |
| Components | `components.html` | `14-components-*` |
| Phone menu, open | `index.html?menu=open` (below 860 px) | attached to the PR |

`exports/` has 16 curated screenshots (`<name>-<desktop|mobile>-<night|day>.png`): all primary screens, tabs, and components in night desktop, plus day desktop and mobile night views for key screens (`01-upload` and `03-results-findings`). Desktop is 1440 wide, phone is 390 wide at 2x. Each frame is cut to its content's height.

## States covered

- **Tool cards:** running, found, nothing, error (wrong passphrase, with a retry field), timeout (with a longer retry), skipped (the tool does not read this format).
- **Upload:** idle, drag over, uploading, wrong type caught by magic bytes ("this is a ZIP, not a PNG"), too large, corrupt header.
- **Results:** a flag found automatically, and a lead the tools can't read for you (text in a bit plane).
- **Analysis:** tools finished, running and queued, plus findings shown before the last tool is done.
- **History:** filled, expired entry, empty.
- **Errors:** 404, server error with a request ID, rate limit with a countdown.
- **Toasts:** flag found, copied, timeout, offline.

## Ready to build

- Token names match the frontend's, with a mapping table in [`tokens.md`](tokens.md).
- Every text colour passes 4.5:1 in both modes. [`components.html`](components.html) measures them live.
- Every logo position is a `LOGO` placeholder slot, because the brand identity issue is still open. Sizes and clear space are in `tokens.md`.
- The passphrase field is masked with a show and hide toggle, and its example is placeholder text.
- There is no share link, because results are deleted after 24 hours.
- Icons are Lucide, already a frontend dependency.

### Numbers to confirm when the backend issues land

The upload limit (20 MB), the per-tool timeout (60 s), the rate limit (5 analyses per 10 minutes) and the list of 8 analyzers are placeholders. They are used the same way on every screen, so each one changes in one place.

## Credits

- Sample image and bit planes: generated for this design, no third-party image.
- Wiki screen text: adapted from `docs/wiki/bit-planes.md` by prakhar81980.
- Icons: [Lucide](https://lucide.dev), ISC licence.
- Fonts: Inter, JetBrains Mono and Shippori Mincho, SIL Open Font License.
