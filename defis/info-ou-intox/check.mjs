// node defis/info-ou-intox/check.mjs  [--verbose | --json]
// --json prints every result as JSON for the Python parity check (score_reference.py).
// Runs the local analyzer on the 3 demo presets (FR and EN) and fails if one leaves its expected tier.
import { readFileSync } from 'node:fs';
import { analyserLocal } from './analyzer.js';
import { PRESETS } from './presets.js';

const { exhibits } = JSON.parse(readFileSync(new URL('../../content/exhibits.json', import.meta.url), 'utf8'));
const verbose = process.argv.includes('--verbose');
const asJson = process.argv.includes('--json');
const dump = [];
let failed = 0;

for (const [id, p] of Object.entries(PRESETS)) {
  for (const lang of ['fr', 'en']) {
    const r = analyserLocal(p[lang], { lang, exhibits, anneeCourante: 2026 });
    const ok = r.niveau === p.attendu && r.trace.oeuvre === p.oeuvre;
    if (!ok) failed++;
    if (asJson) { dump.push({ preset: id, lang, resultat: r }); continue; }
    console.log(`${ok ? 'OK  ' : 'FAIL'} ${id.padEnd(9)} ${lang}  ${String(r.score).padStart(3)}/100  ${r.niveau}  (attendu : ${p.attendu}; œuvre : ${r.trace.oeuvre}; non vérifiés : ${r.criteres_non_verifies})`);
    if (verbose || !ok) {
      for (const c of r.criteres) console.log(`       ${c.etat.padEnd(11)} ${String(c.points).padStart(3)}  ${c.id.padEnd(14)} ${c.raison}${c.citation ? `  ⟶ ${c.citation.slice(0, 70)}` : ''}`);
      for (const i of r.incertain) console.log(`       ? ${i}`);
    }
    for (const c of r.criteres) if (c.citation && !p[lang].includes(c.citation)) { failed++; console.log(`FAIL citation not in text: ${c.id}`); }
  }
}
if (asJson) process.stdout.write(JSON.stringify(dump));
process.exit(failed ? 1 : 0);
