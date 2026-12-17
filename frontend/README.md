# Tartarus Frontend

React 19 + Vite + Tailwind CSS v4 + React Router v7 application scaffold for **Tartarus**.

## Prerequisites

- Node.js `22.13+` or `24.x` (dependencies are locked in `package-lock.json`)

## Commands

```bash
cd frontend
npm ci
npm run dev
npm run lint
npm run build
```

CI runs `npm run lint` and `npm run build` on every pull request.

## Directory Structure

- `src/pages/` — Route-level placeholder pages (`UploadPage`, `ResultPage`, `HistoryPage`, `WikiPage`, `WikiArticlePage`, `CheatsheetPage`, `StyleguidePage`, `NotFoundPage`)
- `src/components/` — Shared layout and chrome (`Layout`, `Navbar`, `ThemeToggle`, `Footer`)
- `src/hooks/` — Reusable React hooks (`usePageTitle`, `useTheme`)
- `src/lib/` — Route constants and navigation helpers (`routes.js`)
- `src/styles/` — Tailwind CSS entry point (`index.css`), design tokens, fonts, theme mapping, and button styles

## Routes

| Path | Page |
| :--- | :--- |
| `/` | Upload |
| `/result/:id` | Analysis Result |
| `/history` | Analysis History |
| `/wiki` | Steganography Wiki |
| `/wiki/:slug` | Wiki Article |
| `/cheatsheet` | CTF Cheatsheet |
| `/styleguide` | Design tokens, headings and buttons (dev reference, not in the navbar) |
| `*` | 404 Not Found |

## Styling

Open `/styleguide` to see every colour, heading level and button in both modes.

- **Colours:** use the token utilities (`bg-paper`, `text-ink`, `border-line`, `text-crimson`). They follow day and night mode on their own, so you don't need `dark:` variants. Don't write HEX values or default Tailwind colours such as `stone-500` in components.
- **Readable text:** put `ink`, `ink-muted`, `crimson`, `maroon`, `gold` and `green` text on `paper` or `paper-raised`. Use `text-paper` on crimson, maroon, gold or green fills, and `text-ink` on `blossom` or `line`.
- **Type:** `h1` to `h6` are already styled. Use `font-display`, `font-sans` and `font-mono` elsewhere.
- **Buttons:** add `btn` plus `btn-primary`, `btn-secondary`, `btn-outline` or `btn-ghost` to a `<button>` or `<Link>`.

To add a colour, define it for both modes in `src/styles/tokens.css`, map it in `src/styles/theme.css`, and add it to `StyleguidePage.jsx`.
