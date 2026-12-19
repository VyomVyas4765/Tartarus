# Tartarus design tokens

Night is the default mode and day is the paper mode. Both come from the same token names, so a screen never needs a `dark:` variant.

The names are the ones the frontend already uses in `frontend/src/styles/tokens.css`. The **day values are unchanged** from what is merged. The **night values are new**, and three tokens are added. The live versions are in [`tartarus.css`](tartarus.css), and [`components.html`](components.html) shows every swatch with its measured contrast.

## Colour

Contrast is measured against `paper`, using the WCAG 2.1 formula. Every text colour is at least 4.5:1 on `paper`, `paper-raised` and `paper-high` in both modes.

| Token | Night | Day | Use | Night / day contrast on `paper` |
|---|---|---|---|---|
| `paper` | `#0b090a` | `#faf5ea` | Page ground | – |
| `paper-raised` | `#151213` | `#fffdf7` | Nav, panels, cards | fill |
| `paper-high` **new** | `#1f1a1b` | `#f1e8d6` | Inputs, hover rows, keys, code | fill |
| `ink` | `#f4eded` | `#1c1714` | Main text | 17.19 / 16.34 |
| `ink-muted` | `#ab9fa0` | `#5c5249` | Secondary text | 7.75 / 7.00 |
| `line` | `#2e2728` | `#dccfb9` | Rules in real tables, hex and inputs only | fill |
| `crimson` | `#ff5c6f` | `#b3152f` | Accent, Found, focus ring, primary fill | 6.63 / 6.30 |
| `maroon` | `#ff97a3` | `#6b1226` | Crimson hover | 9.65 / 11.10 |
| `blossom` | `#4a1f29` | `#f5c6d1` | Soft fill: flag highlight, drag-over, icon tiles | fill |
| `gold` | `#f0bd5c` | `#855a0c` | Timeout, file structure in hex | 11.48 / 5.57 |
| `green` | `#6fd39a` | `#2f6842` | Nothing found, ready | 10.84 / 6.07 |

Pairs that put text on a fill:

| Pair | Night | Day |
|---|---|---|
| `paper` text on `crimson` (primary button) | 6.63 | 6.30 |
| `paper` text on `ink` (secondary button) | 17.19 | 16.34 |
| `crimson` text on `blossom` (highlighted flag) | 4.62 | 4.53 |
| `ink` text on `blossom` | 11.97 | 11.74 |
| `crimson` text on `paper-high` (flag line, code) | 5.74 | 5.63 |

The lowest pair anywhere is `crimson` on `blossom` in day, at 4.53. The lowest text-on-surface pair is `gold` on `paper-high` in day, at 4.98.

The same rule as the merged frontend still holds: `crimson`, `maroon`, `gold`, `green` and `ink` work as text on any `paper` surface, and as fills with `paper` text on top. `blossom` and `line` are fills only.

**Motif colours** (decoration only, never text): branches `--bark` (night `#4a2228`, day `#1f1715`), blossoms `--bloom-1/2/3` (night `#e8304f` `#b81c3a` `#ff6f86`, day `#f3a6b8` `#e9819b` `#f9cdd7`) with `--bloom-core`, landscape `--hill` at three mist depths `--hill-1/2/3`, torii and pagoda `--mark` at `--mark-o`, the moon in `crimson` at `--moon`, falling petals `--petal-fall` with `--petal-tip`, the light `--sun`, and `--wave`, the seigaiha tile (40 × 20 px SVG).

### Mapping to the merged frontend

| This design | `frontend/src/styles/tokens.css` | Change |
|---|---|---|
| `paper` … `green` | same names | Day: none. Night: new values (table above). |
| `paper-high` | none | Add to both `:root`/`.light` and `.dark`, map in `theme.css` as `--color-paper-high`. |
| `--glow` (RGB triplet) | none | Only the hero light and the flag plane use it. |
| `--shadow`, `--edge` | none | Elevation tokens (below). |
| Headings `h1`–`h6` | Shippori Mincho | Inter 650–700, tracking -0.02 to -0.04em. Shippori Mincho stays for the captured seal only. |
| `.btn` radius | `rounded-md` (6px) | 10px (`--r-2`), height 44 / 34. |

## Type

| Role | Face | Size / line height | Weight | Tracking |
|---|---|---|---|---|
| Display (upload headline) | Inter | 76 / 0.98 (44 on phones) | 700 | -0.04em |
| Page title (h1) | Inter | 48 / 1.1 (36 on phones) | 700 | -0.035em |
| Result file name | Inter | 40 / 1.1 (30 on phones) | 650 | -0.03em |
| Section (h2) | Inter | 24 / 1.1 | 650 | -0.02em |
| Card title (h3) | Inter | 18 / 1.3 | 650 | -0.01em |
| Lead | Inter | 19 / 1.5 (17 on phones) | 400 | 0 |
| Body | Inter | 16 / 1.55 | 400 | 0 |
| Small | Inter | 14 / 1.5 | 400–550 | 0 |
| Data | JetBrains Mono | 13 / 1.6 | 500 | 0, slashed zero |
| Stamp | Inter | 11.5 | 750 | 0.09em, uppercase |
| Seal | Shippori Mincho | 12 | 800 | uppercase |

- JetBrains Mono is only for real data: hex, offsets, hashes, flags, commands, tool names and timings. It is never used for labels or decoration.
- Numbers that change or line up (timers, sizes, offsets) use `font-variant-numeric: tabular-nums`.
- The fonts are the ones already in `frontend/package.json` (`@fontsource-variable/inter`, `@fontsource-variable/jetbrains-mono`, `@fontsource/shippori-mincho`). The prototype loads them from Google Fonts only so it opens without a build.

## Spacing

A 4-point scale. Gaps inside a component use 4 to 16; gaps between groups use 24 to 48; gaps between page sections use 64 to 128.

| Token | Value |
|---|---|
| `--s-1` | 4px |
| `--s-2` | 8px |
| `--s-3` | 12px |
| `--s-4` | 16px |
| `--s-5` | 24px |
| `--s-6` | 32px |
| `--s-7` | 48px |
| `--s-8` | 64px |
| `--s-9` | 96px |
| `--s-10` | 128px |

The page width is `min(1200px, 100% - 64px)`; on phones the side margin is 16px.

## Radius

| Token | Value | Use |
|---|---|---|
| `--r-1` | 6px | Inputs' inner parts, keys, hex, plane tiles, code |
| `--r-2` | 10px | Buttons, cards, panels, toasts |
| `--r-3` | 16px | App windows, drop zone, capture panel |
| `--r-pill` | 999px | Meta pills and tags only |

## Elevation

Surfaces are separated by a step in tone (`paper` → `paper-raised` → `paper-high`), not by borders or shadows.

| Token | Use |
|---|---|
| `--edge` | A 1px lit top edge (`inset 0 1px 0`) on raised surfaces, the way light catches a glass edge. |
| `--shadow` | Only on things that float above the page: toasts, the command bar, dialogs. |
| `--glow` | Only on the hero planes and the captured flag plane. Nothing else glows. |

## Motion

| Token | Value | Use |
|---|---|---|
| `--ease-out` | `cubic-bezier(0.16, 1, 0.3, 1)` | Everything that enters or settles |
| `--t-fast` | 140ms | Hover, press, colour changes |
| `--t-mid` | 260ms | Small state changes |
| `--t-slow` | 600ms | Tab indicator (420ms), panel slide-in (460ms) |

The authored moments are these:
- **The hero planes** assemble out of blur on load, staggered 110ms each.
- **The scan beams** sweep through the planes every 6s.
- **The gap** breathes, and dragging rotates the stack with inertia.
- **The ensō brush** draws itself while tools run.
- **The tab panel** slides in from the right.

Under `prefers-reduced-motion` every animation is cut to a single frame and the hero holds still.

## Logo usage

The brand identity issue (#5) is still open, so every logo position in these screens is a placeholder slot marked `LOGO`. The final mark drops into the same slots.

| Place | Slot size | Clear space | Night | Day |
|---|---|---|---|---|
| Navbar (desktop) | 28 × 28px, left of the wordmark | 7px (25% of the slot) on every side | Crimson or `paper` mark on `paper` | Crimson or `ink` mark on `paper` |
| Mobile header | 28 × 28px | 7px | same as navbar | same as navbar |
| Favicon | 32 × 32px and 16 × 16px | none, fills the square | Single-colour crimson on `#0b090a` | Single-colour crimson on `#faf5ea` |
| Landing / upload | Navbar only. The hero is the bit-plane stack, not the logo. | – | – | – |
| 404, 500, 429 | Navbar only | – | – | – |
| Footer | 28 × 28px, with the wordmark | 7px | same as navbar | same as navbar |

- Minimum size: 16px. Below 28px use a simplified single-colour version (no fine detail), the way the mentor asked for in the brand issue.
- The wordmark next to the slot is "Tartarus" in Inter 650, 17px, tracking -0.02em.
- The mark must read in one colour, because the nav and footer sit on `paper-raised` in both modes.

## Icons

[Lucide](https://lucide.dev) (ISC licence), already a frontend dependency as `lucide-react`. Stroke 1.8 at 18px, 2.4 inside stamps. No emoji or Unicode glyphs stand in for icons.
