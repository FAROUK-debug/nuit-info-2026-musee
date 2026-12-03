// Self-check: the audit must flag the bad page and pass the good one.
import assert from 'node:assert/strict';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { audit, isFailing } from '../audit.mjs';

const here = p => pathToFileURL(fileURLToPath(new URL(p, import.meta.url))).href;

const bad = await audit(here('./bad.html'));
const ids = bad.violations.map(v => v.id);
for (const id of ['image-alt', 'color-contrast', 'button-name', 'label', 'html-has-lang']) assert.ok(ids.includes(id), `bad page should flag ${id}, got ${ids}`);
assert.ok(bad.keyboard.problems.some(p => p.msg.startsWith('No visible focus')), 'bad page should flag missing focus style');
assert.ok(isFailing(bad));

const good = await audit(here('./good.html'));
assert.ok(!isFailing(good), 'good page should pass: ' + JSON.stringify(good.violations.map(v => v.id)) + JSON.stringify(good.keyboard.problems));
console.log('audit self-check passed');
