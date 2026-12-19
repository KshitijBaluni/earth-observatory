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
`aria-activedescendant`, so focus never leaves the input. (Recorded in the Decisions table of `ARCHITECTURE.md`.)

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

## Fixed in the fourth pass (2026-12-19)

- 3D markers: the terrain view's records list is now the keyboard and screen-reader path to every marker.
  - It lists all four layers (biodiversity records were missing) and follows the layer chips: turning off Alerts
    hides alert records too, with "No records on the layers shown." when every layer is off.
  - One Tab stop. Up/Down, Home and End move between records (roving `tabindex`). Focusing a record centres the
    terrain on its marker and shows the marker's tooltip, which follows the marker as the camera moves; Enter opens
    the record panel, and Escape returns focus to the record.
  - It is a `region` named by its heading ("Uttarakhand: records", now an `h2`, was `h4` straight after the page
    `h1`) with a visually hidden description of the keys. Each record's colour dot is backed by a hidden kind label
    ("Alert", "Biodiversity", ...), so colour is not the only cue.
  - At ≤ 700 px the list used to be `display: none`, so phones and high zoom had no keyboard path. It is now
    visually hidden until keyboard focus enters it, then shown as an overlay at the top of the 3D view. Touch users
    see the same view as before.
- The globe (before entering a region) has no per-marker keyboard path of its own: every globe marker belongs to a
  pilot region, and the region buttons (already keyboard-operable) open that region's terrain and its list.
  Records that the terrain thins out (live regions with more than 80 alerts or species records) or that fall outside
  the region's map are still listed; focusing them opens nothing on the terrain, Enter still opens the record.

How it was checked: axe-core 4.10.2 (same rules) on the terrain view, 1440 and 375 px, light and dark: `main` has
one `heading-order` finding there at 1440 px, the branch has none. This is the first pass that ran axe on a 3D view
(WebGL through SwiftShader in headless Chromium). 16 scripted keyboard checks per theme and width (64 in all) pass,
on the API-served and the static site: Tab reaches the list, one Tab stop, arrows/Home/End, tooltip on focus,
Enter opens, Escape returns focus, layer chips, mobile overlay, back to globe clears the list. Connected mode was
checked through the API (empty state) and once with records standing in for live ones. Every other view is
pixel-identical to `main` at 1440 and 375 px in both themes (differences between two runs of `main` were noise and
went away on a re-check).

Design decision: one list per terrain view as the keyboard path, rather than making the canvas focusable and
cycling markers with keys inside it. The list already existed for mouse users and works with screen readers without
an ARIA live region. (The sixth pass made the canvas focusable for moving the camera only; markers are still
reached from the list.)

## Fixed in the fifth pass (2026-12-19)

- 3D globe and terrain at ≤ 700 px: the layer chips (Alerts … Auto-rotate) wrap to two or three rows, but the
  region chips were placed at a fixed 48 px from the top, so the two groups overlapped and some chips could not be
  tapped. Both groups now sit in one stacked column (regions first, then layers, 10 px apart) that grows with
  however many rows they wrap to. The visual order now matches the Tab order (regions, then layers); before, layers
  were drawn above the regions but reached after them. Above 700 px nothing changes: the wrapper is
  `display: contents` there.

How it was checked: screenshots of the globe and terrain at 320, 375, 768 and 1440 px, light and dark, Demo and
Connected (with stand-in live records), before and after. At 768 and 1440 px every chip box is identical and the
static terrain is pixel-identical (remaining differences are the animated globe and pulsing live markers, which
also differ between two runs of the same code). At 320 and 375 px the groups no longer overlap. Scripted Tab order
and the records-list overlay at 375 px work as before. Static site (no API) checked once at 375 and 1440 px.

## Fixed in the sixth pass (2026-12-19)

- 3D globe and terrain camera: the canvas is now one Tab stop (before the region chips) with the keyboard
  equivalents of dragging and scrolling. Arrow keys orbit (same direction as dragging), `+` / `=` zoom in and
  `-` zoom out. Zooming in close to a pilot region enters its terrain, as the mouse wheel does, and focus stays on
  the canvas. Keys with Ctrl, Alt or Meta are left to the browser, so Ctrl + still zooms the page. Using a key stops
  the terrain's auto-rotation, like a drag does.
- While the canvas has keyboard focus, the status box at the bottom left gets one more line, "Arrow keys orbit ·
  + and − zoom"; mouse and touch users never see it. The focus ring is drawn inside the canvas because the 3D view
  clips anything outside it.
- For screen readers the canvas is `role="application"` with `aria-roledescription="3D view"`, named "3D globe"
  or "3D terrain: <region>", and described by the key hint and the status box text.

How it was checked: scripted Playwright run in headless Chromium (WebGL through SwiftShader) at 1440 px (dark,
Demo) and 375 px (light, Connected with the demo records standing in for live ones, since the sandbox has none),
on the API-served site, plus 1440 and 375 px on the static site: one Tab from the top of `main` reaches the canvas;
arrow keys change the globe and terrain picture (about 50 times the pixel change of an idle frame); `+` enters the
Netherlands terrain with focus kept; `-` zooms the terrain out; Ctrl + `=` and other keys are not prevented; the
next Tab stop is the first region chip and the hint goes away; back to globe resets the name; no console errors
(the static site's only 404 is the expected `/api/v1/bootstrap`). Screenshots of every view at 1440 and 375 px,
both themes, Demo and Connected, with the 3D canvas masked, match the base branch apart from 1–2/255 noise that
also shows up between two runs of the base branch. axe was not re-run.

## Still open

- Story: inactive chapters are dimmed with opacity (contrast about 2–3:1) until scrolled into view. Needs a
  design decision: keep the effect, dim less, or not dim text.
- Screen-reader pass with NVDA and VoiceOver, and 200 %/400 % zoom checks.
