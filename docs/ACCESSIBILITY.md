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

## Still open

- Story: inactive chapters are dimmed with opacity (contrast about 2–3:1) until scrolled into view. Needs a
  design decision: keep the effect, dim less, or not dim text.
- Heading order: panels use `h3` straight after the page `h1` (Overview, Planning). Changing to `h2` needs matching
  styles.
- Global search results: no combobox/listbox semantics and no arrow-key navigation; result count is not announced.
- 3D globe and terrain: canvas content (regions, markers) is mouse/touch only. Region buttons outside the canvas
  work with the keyboard; a keyboard path to individual 3D markers is not there yet.
- Table rows act as buttons (`tabindex="0"`, Enter) but are not announced as such.
- Screen-reader pass with NVDA and VoiceOver, and 200 %/400 % zoom checks.
