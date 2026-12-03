# Checklist — WCAG 2.2 AA mapped to RGAA 4.1 themes

RGAA 4.1 is the French standard, built on WCAG. Its 13 themes are used below so a French jury recognises them. WCAG numbers are given for lookup. ⚙ = the audit script catches most cases; 👁 = needs a human.

## 1. Images (RGAA theme 1)
- ⚙ 1.1.1 Every informative `<img>` has a meaningful `alt`; decorative ones have `alt=""`. Icons inside buttons: the button gets the name, the icon `aria-hidden="true"`.
- 👁 The alt says what the image *means here*, not "image of". For an exhibit photo: "First iPhone, 2007, held in a hand".
- ⚙ Canvas / SVG that carries information has a text alternative (`role="img"` + `aria-label`, or a parallel DOM, see 3d.md).

## 2. Frames (theme 2)
- ⚙ Every `<iframe>` has a `title`.

## 3. Colours (theme 3)
- ⚙ 1.4.3 Text contrast ≥ 4.5:1 (≥ 3:1 for text ≥ 24px, or ≥ 18.66px bold).
- ⚙/👁 1.4.11 UI parts and focus rings ≥ 3:1 against neighbours. Text over a 3D scene or image: put it on a solid panel, since contrast changes as the camera moves.
- 👁 1.4.1 Colour is never the only way to show information (add an icon, text or pattern).

## 4. Multimedia (theme 4)
- 👁 1.2.2 Videos with speech have captions; audio guides have a transcript.
- 👁 2.2.2 Anything that moves, blinks or auto-plays for more than 5 s can be paused. No autoplay sound.
- 👁 2.3.1 Nothing flashes more than 3 times per second.

## 5. Tables (theme 5)
- ⚙ Data tables use `<th>` with `scope`; a `<caption>` names the table. Never use tables for layout.

## 6. Links (theme 6)
- ⚙/👁 2.4.4 Link text makes sense alone ("See the 2030 room", not "click here"). Links that open a new tab say so.

## 7. Scripts / custom widgets (theme 7)
- ⚙ 4.1.2 Every interactive control has a name, a role and a state (`aria-expanded`, `aria-pressed`, `aria-current`).
- ⚙/👁 2.1.1 Everything works with the keyboard. 2.1.2 No keyboard trap (Tab always gets out, Escape closes overlays).
- 👁 4.1.3 Status changes (exhibit loaded, item added, error) are announced through a live region without moving focus.

## 8. Mandatory elements (theme 8)
- ⚙ 3.1.1 `<html lang="fr">` (or `en`); 3.1.2 passages in another language get their own `lang`.
- ⚙ 2.4.2 Each page/view has a unique, descriptive `<title>`. In a single-page app, update `document.title` on route change.
- ⚙ Valid HTML: unique `id`s, no nested interactive elements.

## 9. Structure (theme 9)
- ⚙ 1.3.1 One `<h1>`, headings in order (no h2 → h4 jumps). Landmarks: `<header>`, `<nav>`, `<main>`, `<footer>`.
- ⚙ Lists are real `<ul>/<ol>`.

## 10. Presentation (theme 10)
- ⚙/👁 2.4.7 Visible focus on every focusable element. 2.4.11 (new in 2.2) the focused element is not hidden behind a sticky header or overlay.
- 👁 1.4.4 Page works at 200% zoom; 1.4.10 no horizontal scroll at 320px width; 1.4.12 survives larger text spacing.
- 👁 Information is not given by CSS-only content or by position alone.

## 11. Forms (theme 11)
- ⚙ 3.3.2 Every field has a visible `<label>`. 👁 axe accepts a placeholder as a name, but RGAA does not: check by eye. Related fields in a `<fieldset>` with `<legend>`.
- 👁 3.3.1 Errors are described in text, next to the field, linked with `aria-describedby`, and announced.
- ⚙ 1.3.5 `autocomplete` on personal-data fields (name, email).
- 👁 3.3.7 (2.2) Don't make people re-type what they already gave. 3.3.8 (2.2) Login doesn't require a memory/cognitive test; allow paste and password managers.

## 12. Navigation (theme 12)
- ⚙ 2.4.1 A "skip to content" link is the first focusable element.
- 👁 2.4.3 Focus order follows the visual/logical order. When a dialog opens, focus goes into it; when it closes, focus returns to the button that opened it.
- 👁 2.4.5 Two ways to reach content (menu + search, or menu + sitemap).
- 👁 3.2.3 / 3.2.4 Navigation and components are consistent across pages. 3.2.6 (2.2) Help is in the same place on every page.

## 13. Consultation (theme 13)
- 👁 2.2.1 No time limit, or the user can extend it. (A "memories are fading" timer must be pausable or optional.)
- 👁 2.5.8 (2.2) Click/tap targets at least 24×24 px.
- 👁 2.5.1 / 2.5.7 (2.2) Drag or multi-finger gestures have a single-click alternative (e.g. orbit-drag in 3D → arrow buttons).
- 👁 2.3.3 Motion triggered by interaction can be turned off (honour `prefers-reduced-motion`).
- 👁 Downloadable documents (PDF) are accessible or have an HTML version.

## Manual checks (do these before hand-in)
1. **Keyboard only**: unplug the mouse mentally. Tab through the whole main journey; every control reachable, visible focus, Escape closes things, no trap.
2. **Screen reader**: NVDA (free, Windows) or VoiceOver (Cmd+F5 on Mac). Main journey: are headings, buttons and exhibit descriptions read sensibly?
3. **Zoom 200%** and **width 320px** (DevTools device mode): nothing cut off or overlapping.
4. **Reduced motion**: DevTools → Rendering → "Emulate prefers-reduced-motion: reduce". Animations stop or become instant.
5. **Contrast on top of 3D/images**: check the worst camera position, not the nicest one.
6. **Low-end device**: DevTools → Performance → CPU 4× slowdown. Still usable? Does the accessible/light mode work if WebGL fails?
