# Fix patterns

Copy-paste fixes for the problems that show up most. Plain HTML/CSS/JS first, React notes at the end.

## Visually hidden text (for screen readers only)
```css
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
```

## Skip link (first element in `<body>`)
```html
<a class="skip" href="#main">Aller au contenu</a>
<main id="main" tabindex="-1">…</main>
```
```css
.skip{position:absolute;left:-999px;top:0}
.skip:focus{left:1rem;top:1rem;z-index:1000;background:#fff;color:#000;padding:.5rem 1rem}
```

## Focus that is always visible
```css
:focus-visible{outline:3px solid #ffbf47;outline-offset:2px}
/* never: *:focus{outline:none} without a replacement */
```
Pick an outline colour with ≥ 3:1 contrast against every background it can appear on; a double ring (`outline` + `box-shadow` of a contrasting colour) works on any background, including 3D.
Sticky header hiding focus (WCAG 2.4.11): `html{scroll-padding-top:5rem}`.

## Button vs link
- Goes somewhere (URL changes) → `<a href>`. Does something on the page → `<button type="button">`.
- Icon-only button:
```html
<button type="button" aria-label="Fermer"><svg aria-hidden="true" focusable="false">…</svg></button>
```

## Images
```html
<img src="iphone.webp" alt="Premier iPhone, 2007, tenu dans une main" width="600" height="400">
<img src="divider.svg" alt="">  <!-- decorative -->
<figure><img src="…" alt="…"><figcaption>Long description or credit</figcaption></figure>
```

## Dialog / modal (use the native element)
```html
<button type="button" id="open-exhibit">Voir la fiche</button>
<dialog id="exhibit" aria-labelledby="exhibit-title">
  <h2 id="exhibit-title">Le smartphone (2007)</h2>
  <p>…</p>
  <button type="button" id="close-exhibit">Fermer</button>
</dialog>
<script>
const dlg=document.getElementById('exhibit'), opener=document.getElementById('open-exhibit');
opener.onclick=()=>dlg.showModal();                       // traps focus inside, Escape closes
document.getElementById('close-exhibit').onclick=()=>dlg.close();
dlg.addEventListener('close',()=>opener.focus());         // focus goes back
</script>
```

## Live region (announce changes without moving focus)
```html
<div id="announcer" class="sr-only" aria-live="polite"></div>
<script>
function announce(msg){const a=document.getElementById('announcer');a.textContent='';setTimeout(()=>a.textContent=msg,50)}
</script>
```
Use `aria-live="assertive"` only for errors that need immediate attention.

## Forms
```html
<label for="email">Adresse e-mail</label>
<input id="email" type="email" autocomplete="email" required aria-describedby="email-err">
<p id="email-err" class="error" hidden>Saisissez une adresse e-mail valide, par exemple nom@exemple.fr</p>
```
On error: show the message, set `aria-invalid="true"` on the input, move focus to the first invalid field.

## Reduced motion
```css
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}
}
```
```js
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
// read reduceMotion.matches before starting camera tweens / auto-rotation; listen for 'change'
```
Also offer an on-page toggle ("Animations: on/off") since many users never touch the OS setting.

## Pause control for anything moving > 5 s
```html
<button type="button" aria-pressed="false" id="pause">Mettre en pause les animations</button>
```

## Page title per view (single-page apps)
```js
document.title = `${room.name} — Musée 2046`;
```

## Language
```html
<html lang="fr"> … <span lang="en">open source</span>
```

## Touch targets
```css
button,a{min-height:24px;min-width:24px} /* 44px is better on mobile */
```

## React notes
- `htmlFor` instead of `for`; `aria-*` attributes are written as-is.
- After client-side route change: update `document.title` and move focus to the new `<h1>` (`ref.current.focus()` with `tabIndex={-1}`).
- Don't attach `onClick` to `div`/`span`; use `<button>`.
- React Three Fiber: keep the accessible DOM outside `<Canvas>` (siblings), or use `@react-three/a11y` only if already installed; the plain-DOM approach in 3d.md works without extra dependencies.
