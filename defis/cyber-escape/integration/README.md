# Cyber Escape v2: integration guide

Files: `assets/cyber-escape.css` + `assets/cyber-escape.js` (no dependencies). Try `demo/index.html` via a local server
(`python -m http.server 8080`). HTTPS or localhost is required (Web Crypto).
The preview remains inside `defis/cyber-escape/`, embeds this challenge, and links back to the main challenge page.

## API
`CyberEscape.mount(elementOrSelector, { onExit, key })` · `CyberEscape.unmount()` · `CyberEscape.reset()`
- `onExit`: called by the "Retour au musée" buttons. Also fires a bubbling DOM event `cyber-escape:exit` on the container.
- `key`: localStorage key (default `museum-cyber-escape-v2`).
- CSS is scoped under `.ce`; colours are CSS variables (`--bg --pn --ln --tx --mu --br --ok --er`) you can override on your container.

## 1. Plain HTML
```html
<link rel="stylesheet" href="assets/cyber-escape.css">
<div data-cyber-escape></div>   <!-- auto-mounted -->
<script src="assets/cyber-escape.js"></script>
```
## 2. React
```jsx
import { useEffect, useRef } from 'react';
import './assets/cyber-escape.css'; import './assets/cyber-escape.js';
export default function CyberEscape({ onExit }) {
  const r = useRef();
  useEffect(() => { window.CyberEscape.mount(r.current, { onExit }); return () => window.CyberEscape.unmount(); }, []);
  return <div ref={r} />;
}
```
## 3. Vue 3
```vue
<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import './assets/cyber-escape.css'; import './assets/cyber-escape.js'
const el = ref(); const emit = defineEmits(['exit'])
onMounted(() => window.CyberEscape.mount(el.value, { onExit: () => emit('exit') }))
onBeforeUnmount(() => window.CyberEscape.unmount())
</script>
<template><div ref="el" /></template>
```
## 4. iframe (full style isolation)
`<iframe src="/defis/cyber-escape/integration/embed.html" style="width:100%;height:100vh;border:0"></iframe>`
and listen for the exit event from that frame:
```js
addEventListener('message', e => {
  if (e.origin === location.origin && e.data?.type === 'cyber-escape:exit') goHome();
});
```
Use this if your global CSS (e.g. bare `button{}` rules) bleeds into the game.

Note: flags are SHA-256 hashed, but the game runs client-side, so a determined player can read the code.
