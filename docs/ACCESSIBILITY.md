# Accessibility (WCAG 2.1 AA)

Tracking issue: #4. This file records what has been checked, what was fixed and what is still open.

## How it was checked (first pass, 2026-12-16)

- Automated: axe-core 4.10.2 (rules `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `best-practice`) on every view,
  light and dark theme, 1440 px wide, demo mode served statically. Connected mode was checked through the API
  (no live records, so only the empty state) at 1440 and 375 px, both themes.
- Keyboard: scripted Playwright run (skip link, table rows, detail panel, mobile menu, mode toggle, globe chips,
  reduced motion).
- Not done: a real screen reader (NVDA, VoiceOver), zoom to 200 %/400 % reflow, Windows high-contrast mode.

axe results: 132 contrast, 88 landmark, 6 nested-interactive, 4 heading-order and 2 missing-h1 findings before;
after, only the two items below that are still open.

## Fixed in the first pass

- Colour contrast: four tokens darkened or lightened to reach 4.5:1 for small text, including status badges
  (light `--gr`, `--am`; dark `--bl`, `--rd`). Hues are unchanged.
- Skip link ("Skip to content") as the first Tab stop; `main` receives focus.
- Landmarks: the top bar is a `banner`; all content sits in a landmark.
- Detail panel: hidden from Tab and screen readers while closed; Escape or Close returns focus to the row or
  marker that opened it. Pressing Enter on a table row no longer opens and immediately closes the panel.
- Mobile menu (≤ 800 px): `aria-expanded`, focus moves into the menu, Escape closes it and returns focus to the
  menu button; the closed menu is not reachable with Tab.
- State for assistive tech: `aria-pressed` on the Demo/Connected toggle and the globe layer chips.
- Maps with clickable markers use `role="group"` (not `img`), so the markers are announced.
- The Story view has a (visually hidden) `h1`.
- Reduced motion: when the system asks for it, the globe and terrain do not auto-rotate (the chip can still turn it on).
- Focus ring also shown for links and other focusable elements.

## Fixed in the second pass (2026-12-17)

- Heading order: panel titles are `h2` (were `h3` straight after the page `h1`), Planning's "Deliverables" is
  `h3` (was `h4`). Styles moved with them, so nothing looks different.
- Table rows: the ID cell holds a real `<button>` (announced as "ID, open details"), so rows are no longer a
  focusable `tr` with no role. The whole row is still clickable with the mouse; Enter and Space work on the
  button; closing the panel returns focus to it.
- Global search is an ARIA combobox: `aria-expanded`, `aria-controls`, a `listbox` of `option`s, Up/Down arrow
  keys move `aria-activedescendant` (focus stays in the input, wraps at both ends), Enter opens the chosen record.
  A polite status region announces "N records found" (and "first 8 shown" when there are more) or "No records match."

How it was checked: axe-core 4.10.2 (same rules) on every view except the two 3D views, 1440 and 375 px, light
and dark, static and API-served; Connected mode (empty state) through the API. Heading-order findings went from
4 to 0; nothing new was introduced. 22 scripted keyboard checks (row button, search combobox, focus return) pass.
Screenshots of every view at 1440 and 375 px, both themes, are pixel-identical to `main`, apart from the 3D globe,
which differs between two runs of `main` too (animated satellites).

Design decisions: clickable rows get a real button in the ID cell rather than `role="button"` on the `tr`,
which would drop the table's row and cell semantics. Search follows the ARIA combobox pattern with
`aria-activedescendant`, so focus never leaves the input. (To be copied into the Decisions table of
`ARCHITECTURE.md` once the open PRs that edit that file are merged.)

## Fixed in the third pass (2026-12-18)

- Scrolling tables: at ≤ 800 px two Planning tables ("What is real, simulated or not built", "Open decisions")
  scroll sideways but could not be reached with the keyboard (axe `scrollable-region-focusable`). Now any table
  wrapper (`.tw`) that overflows and holds nothing focusable gets `tabindex="0"`, `role="region"` and a name from
  its panel heading ("Open decisions (scrollable table)"), so Tab reaches it and the arrow keys scroll it. Checked
  after every render and on resize: at 1440 px, where nothing overflows, no Tab stop is added. Tables with row
  buttons or links are left alone, since moving focus through them already scrolls them.

How it was checked: axe-core 4.10.2 (same rules) on every view except the two 3D views, 1440 and 375 px, light
and dark, static and API-served, demo and Connected mode (empty state). `scrollable-region-focusable` went from 4
to 0; nothing new. Scripted keyboard checks: both Planning regions are reached with Tab at 375 px, ArrowRight
scrolls them, the focus ring shows, no Tab stop is added at 1440 px, and resizing adds or removes them. Screenshots
of every view are pixel-identical to the base branch, apart from the animated 3D globe.

Design decision: add the Tab stop only when the table actually overflows and has no focusable content, rather
than on every table, so wide screens and record tables get no extra Tab stops.

## Still open

- Story: inactive chapters are dimmed with opacity (contrast about 2–3:1) until scrolled into view. Needs a
  design decision: keep the effect, dim less, or not dim text.
- 3D globe and terrain: canvas content (regions, markers) is mouse/touch only. Region buttons outside the canvas
  work with the keyboard; a keyboard path to individual 3D markers is not there yet.
- Screen-reader pass with NVDA and VoiceOver, and 200 %/400 % zoom checks.
