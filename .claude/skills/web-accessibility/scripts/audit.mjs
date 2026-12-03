#!/usr/bin/env node
// Accessibility audit: axe-core (WCAG 2.0-2.2 A/AA) + keyboard Tab walk.
// Usage: node audit.mjs <url> [url...] [--json]
// Exit 1 if any critical/serious issue or keyboard problem was found.
import { chromium } from 'playwright';
import { AxeBuilder } from '@axe-core/playwright';
import { pathToFileURL } from 'node:url';

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const MAX_TABS = 60;

async function tabWalk(page) {
  const stops = [], problems = [];
  let repeat = 0;
  for (let i = 0; i < MAX_TABS; i++) {
    await page.keyboard.press('Tab');
    const s = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return null;
      const cs = getComputedStyle(el);
      const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none';
      const name = (el.getAttribute('aria-label') || el.innerText || el.value || el.alt || el.title || '').trim().slice(0, 40);
      const sel = el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList[0] ? '.' + el.classList[0] : '');
      return { sel, name, ring, canvas: el.tagName === 'CANVAS' };
    });
    if (!s) { if (stops.length) break; else continue; }   // focus left the page: cycle done
    const prev = stops[stops.length - 1];
    if (prev && prev.sel === s.sel && prev.name === s.name) {
      if (++repeat >= 2) { problems.push({ severity: 'critical', msg: `Keyboard trap: focus stuck on ${s.sel}` }); break; }
      continue;
    }
    repeat = 0;
    if (stops.some(x => x.sel === s.sel && x.name === s.name)) break; // wrapped around
    stops.push(s);
    if (!s.ring) problems.push({ severity: 'serious', msg: `No visible focus style on ${s.sel} "${s.name}"` });
  }
  if (!stops.length) problems.push({ severity: 'serious', msg: 'Nothing on the page is reachable with Tab' });
  return { stops, problems };
}

export async function audit(url) {
  // Fall back to the installed Google Chrome / Edge when Playwright's own Chromium isn't downloaded.
  const browser = await chromium.launch()
    .catch(() => chromium.launch({ channel: 'chrome' }))
    .catch(() => chromium.launch({ channel: 'msedge' }));
  try {
    const page = await (await browser.newContext()).newPage(); // axe needs an explicit context
    await page.goto(url, { waitUntil: 'load', timeout: 30000 });
    await page.waitForTimeout(500); // let client-side rendering settle
    const axe = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    const keyboard = await tabWalk(page);
    const violations = axe.violations.map(v => ({
      id: v.id, impact: v.impact, help: v.help, url: v.helpUrl,
      wcag: v.tags.filter(t => /^wcag\d{3,}$/.test(t)).map(t => t.slice(4).split('').join('.')),
      nodes: v.nodes.map(n => n.target.join(' ')),
    }));
    return { url, violations, keyboard, incomplete: axe.incomplete.length };
  } finally {
    await browser.close();
  }
}

export function isFailing(r) {
  return r.violations.some(v => ['critical', 'serious'].includes(v.impact)) ||
    r.keyboard.problems.some(p => ['critical', 'serious'].includes(p.severity));
}

function toMarkdown(r) {
  const order = { critical: 0, serious: 1, moderate: 2, minor: 3 };
  const out = [`## ${r.url}`, isFailing(r) ? '❌ Critical/serious issues found' : '✅ No critical/serious issues found by automated checks', ''];
  const vs = [...r.violations].sort((a, b) => order[a.impact] - order[b.impact]);
  if (vs.length) {
    out.push('| Severity | Problem | WCAG | Elements | Rule |', '|---|---|---|---|---|');
    for (const v of vs) {
      const els = v.nodes.slice(0, 3).map(n => '`' + n.replace(/\|/g, '\\|') + '`').join(', ') + (v.nodes.length > 3 ? ` +${v.nodes.length - 3}` : '');
      out.push(`| ${v.impact} | ${v.help} | ${v.wcag.join(', ') || '-'} | ${els} | [${v.id}](${v.url}) |`);
    }
  }
  out.push('', `Keyboard: ${r.keyboard.stops.length} focus stops`);
  for (const p of r.keyboard.problems) out.push(`- ${p.severity}: ${p.msg}`);
  if (r.incomplete) out.push('', `${r.incomplete} rule(s) need manual review (axe "incomplete").`);
  out.push('', 'Automated checks catch about a third of issues: run the manual checks in references/checklist.md.');
  return out.join('\n');
}

const isMain = import.meta.url === pathToFileURL(process.argv[1] || '').href;
if (isMain) {
  const args = process.argv.slice(2);
  const json = args.includes('--json');
  const urls = args.filter(a => a !== '--json');
  if (!urls.length) { console.error('Usage: node audit.mjs <url> [url...] [--json]'); process.exit(2); }
  const results = [];
  for (const u of urls) results.push(await audit(u));
  console.log(json ? JSON.stringify(results, null, 2) : results.map(toMarkdown).join('\n\n'));
  process.exit(results.some(isFailing) ? 1 : 0);
}
