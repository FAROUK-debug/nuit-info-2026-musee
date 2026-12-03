import { defineConfig } from 'vite';
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';

// Each défi lives in defis/<id>/ with a module.json (the hall door) and, once ready, an index.html (its page).
// shortcut: read once at startup, restart `npm run dev` after adding a défi folder.
const defis = readdirSync('defis', { withFileTypes: true })
  .filter((d) => d.isDirectory() && !d.name.startsWith('_') && existsSync(`defis/${d.name}/module.json`))
  .map((d) => {
    const meta = JSON.parse(readFileSync(`defis/${d.name}/module.json`, 'utf8'));
    const page = existsSync(`defis/${d.name}/index.html`);
    return { id: d.name, ...meta, href: meta.href || (page ? `defis/${d.name}/` : null) };
  });

const input = { main: resolve('index.html') };
for (const d of defis) if (existsSync(`defis/${d.id}/index.html`)) input[d.id] = resolve(`defis/${d.id}/index.html`);

export default defineConfig({
  base: './', // works on any host or sub-folder (Ahmed's cloud, OVH mirror)
  define: { __DEFIS__: JSON.stringify(defis) },
  build: { rollupOptions: { input } },
});
