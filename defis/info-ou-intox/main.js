// "Info ou intox ?" page: sends the text to POST /api/intox (team B server, same domain as the museum).
// If the server is not there (local dev, static hosting), the same analysis runs in the browser (analyzer.js)
// and the page says so. No API key here: the page only ever talks to /api/intox.
import data from '../../content/exhibits.json';
import { analyserLocal, CRITERES, LABELS, MAX_CARACTERES, NIVEAUX } from './analyzer.js';
import { PRESETS } from './presets.js';
import { UI } from './i18n.js';
import './intox.css'; // after /src/defi.js (loaded first in <head>), so these rules win

// Same domain as the museum by default. For a backend on another origin (local FastAPI on :8000, say), build with
// VITE_INTOX_API_URL=http://localhost:8000/api/intox ; that server must then allow this origin (CORS, see README).
const API_URL = import.meta.env?.VITE_INTOX_API_URL || '/api/intox';
const API_TIMEOUT_MS = 20000;
const MIN_CARACTERES = 40;
const ETATS = ['ok', 'probleme', 'non_verifie'];
const ICONES = { ok: '✓', probleme: '✗', non_verifie: '?' };
const NIVEAU_CLASSE = { [NIVEAUX.fiable]: 'fiable', [NIVEAUX.aVerifier]: 'a-verifier', [NIVEAUX.douteux]: 'douteux', [NIVEAUX.insuffisant]: 'insuffisant' };

const $ = (sel) => document.querySelector(sel);
const el = (tag, props = {}, ...children) => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k.includes('-')) node.setAttribute(k, v); else node[k] = v;
  for (const c of children) if (c != null) node.append(c);
  return node;
};

const form = $('#form');
const textarea = $('#texte');
const btn = $('#analyser');
const errorBox = $('#texte-error');
const resultat = $('#resultat');
const details = $('#details');
const status = $('#status');

let lang = localStorage.getItem('intox-lang') === 'en' ? 'en' : 'fr';
let dernier = null; // { result, texte, mode } of the last analysis, re-rendered on language change
let enCours = null; // AbortController of the running request

// ---------- language ----------

function appliquerLangue() {
  const T = UI[lang];
  document.documentElement.lang = lang;
  document.title = T.docTitle;
  for (const n of document.querySelectorAll('[data-i18n]')) n.textContent = T[n.dataset.i18n];
  for (const n of document.querySelectorAll('[data-i18n-html]')) n.innerHTML = T[n.dataset.i18nHtml]; // our own static strings only
  for (const n of document.querySelectorAll('[data-i18n-aria]')) n.setAttribute('aria-label', T[n.dataset.i18nAria]);
  for (const b of document.querySelectorAll('[data-lang]')) b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
  majCompteur();
  rendreMethode();
}

function changerLangue(next) {
  if (next === lang) return;
  const ancienne = lang;
  lang = next;
  localStorage.setItem('intox-lang', lang);
  // a preset still untouched in the text box follows the language
  const preset = Object.values(PRESETS).find((p) => p[ancienne] === textarea.value);
  if (preset) textarea.value = preset[lang];
  appliquerLangue();
  if (dernier) analyser({ silencieux: true });
}

// ---------- form ----------

function majCompteur() {
  $('#texte-count').textContent = UI[lang].count(textarea.value.length);
}

function erreur(msg) {
  errorBox.textContent = msg;
  if (msg) textarea.setAttribute('aria-invalid', 'true');
  else textarea.removeAttribute('aria-invalid');
}

async function analyser({ silencieux = false } = {}) {
  const T = UI[lang];
  const texte = textarea.value.trim();
  if (!texte) { erreur(T.errEmpty); textarea.focus(); return; }
  if (texte.length < MIN_CARACTERES) { erreur(T.errTooShort); textarea.focus(); return; }
  erreur('');

  enCours?.abort();
  const controller = new AbortController();
  enCours = controller;
  btn.disabled = true;
  resultat.setAttribute('aria-busy', 'true');
  if (!silencieux) status.textContent = T.loading;

  try {
    const t0 = performance.now();
    let mode = 'serveur';
    let result = await appelerServeur(texte, controller.signal);
    if (controller.signal.aborted) return;
    if (!result) {
      mode = 'local';
      result = analyserLocal(texte, { lang, exhibits: data.exhibits });
    }
    result.trace = { ...result.trace, duree_ms: result.trace?.duree_ms ?? Math.round(performance.now() - t0) };
    dernier = { result, texte, mode };
    rendre(dernier);
    annoncer(dernier);
    // move focus to the result heading, except when only the language changed (focus stays on the FR/EN button)
    if (!silencieux) $('#resultat-titre').focus();
  } catch (e) {
    if (e.name === 'AbortError' || controller.signal.aborted) return;
    status.textContent = '';
    erreur(e.userMessage || String(e.message || e));
  } finally {
    if (enCours === controller) {
      enCours = null;
      btn.disabled = false;
      resultat.removeAttribute('aria-busy');
    }
  }
}

// Returns the server's result, or null when the server is not reachable / not there (→ local fallback).
// A server that answers "your text is invalid" (400, 413, 422) is not a missing server: that error is shown.
// No route at all (404/405, or an HTML page instead of JSON) means no server on this host: stop asking until reload.
// A 5xx or a timeout may be temporary, so those are retried on the next analysis.
let serveurAbsent = false;

function replier(raison) {
  console.info(`[intox] mode démo local : ${raison} (${API_URL})`);
  return null;
}

async function appelerServeur(texte, signal) {
  if (serveurAbsent) return null;
  const timeout = new AbortController();
  const timer = setTimeout(() => timeout.abort(), API_TIMEOUT_MS);
  const onAbort = () => timeout.abort();
  signal.addEventListener('abort', onAbort);
  try {
    const envoyer = (corps) => fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(corps),
      signal: timeout.signal,
    });
    const corps = { texte: texte.slice(0, MAX_CARACTERES) };
    let res = await envoyer({ ...corps, lang });
    // FastAPI answers 422 with a list in "detail" when its model forbids extra fields: the contract is only {texte}
    if (res.status === 422) {
      const body = await res.clone().json().catch(() => ({}));
      if (Array.isArray(body.detail)) res = await envoyer(corps);
    }
    if ([400, 413, 422].includes(res.status)) {
      const body = await res.json().catch(() => ({}));
      const detail = typeof body.detail === 'string' ? body.detail : typeof body.erreur === 'string' ? body.erreur : `HTTP ${res.status}`;
      throw Object.assign(new Error(detail), { userMessage: UI[lang].errServer(detail) });
    }
    if (res.status === 404 || res.status === 405) { serveurAbsent = true; return replier(`pas de route (HTTP ${res.status})`); }
    if (!res.ok) return replier(`HTTP ${res.status}`);
    const json = await res.json().catch(() => null);
    if (!json) { serveurAbsent = true; return replier("la réponse n'est pas du JSON"); }
    const probleme = formeInvalide(json);
    if (probleme) { serveurAbsent = true; return replier(`réponse hors contrat : ${probleme}`); }
    return completer(json);
  } catch (e) {
    if (e.userMessage) throw e;
    if (e.name === 'AbortError' && signal.aborted) throw e;
    return replier(`${e.name === 'AbortError' ? 'délai dépassé' : 'réseau ou CORS'} : ${e.message}`);
  } finally {
    clearTimeout(timer);
    signal.removeEventListener('abort', onAbort);
  }
}

// Returns what breaks the POST /api/intox contract, or '' when the answer can be shown. Optional fields
// (raison, citation, poids, par, trace) may be null or missing: the page fills them in.
function formeInvalide(r) {
  if (typeof r !== 'object' || Array.isArray(r)) return 'pas un objet';
  if (!Number.isFinite(r.score)) return 'score';
  if (typeof r.niveau !== 'string') return 'niveau';
  if (!Number.isFinite(r.criteres_verifies) || !Number.isFinite(r.criteres_non_verifies)) return 'criteres_verifies / criteres_non_verifies';
  if (!Array.isArray(r.criteres) || !r.criteres.length) return 'criteres';
  const mauvais = r.criteres.find((c) => !c || typeof c.label !== 'string' || !ETATS.includes(c.etat) || !Number.isFinite(c.points));
  if (mauvais) return `critère ${mauvais?.id ?? '?'} (label, etat ou points)`;
  if (r.incertain != null && !(Array.isArray(r.incertain) && r.incertain.every((s) => typeof s === 'string'))) return 'incertain';
  if (r.trace != null && typeof r.trace !== 'object') return 'trace';
  return '';
}

const POIDS = Object.fromEntries(CRITERES.map((c) => [c.id, c]));
function completer(r) {
  return {
    ...r,
    incertain: r.incertain ?? [],
    criteres: r.criteres.map((c) => ({
      ...c,
      poids: c.poids ?? POIDS[c.id]?.poids ?? 0,
      par: c.par ?? POIDS[c.id]?.par ?? 'règle',
      raison: typeof c.raison === 'string' ? c.raison : '',
      citation: typeof c.citation === 'string' && c.citation ? c.citation : null,
    })),
  };
}

// ---------- rendering ----------

// One complete sentence for screen readers (#status is role="status"): score, verdict, criteria counted, mode.
function annoncer({ result: r, mode }) {
  const T = UI[lang];
  const score = Math.max(0, Math.min(100, Math.round(r.score)));
  status.textContent = T.done(score, T.niveaux[r.niveau] || r.niveau, r.criteres_verifies, r.criteres_non_verifies, mode === 'local');
}

function rendre({ result: r, texte, mode }) {
  const T = UI[lang];
  const niveauMots = T.niveaux[r.niveau] || r.niveau;
  const score = Math.max(0, Math.min(100, Math.round(r.score)));

  const card = $('#score-card');
  card.className = `score-card niveau-${NIVEAU_CLASSE[r.niveau] || 'inconnu'}`;
  $('#score-valeur').textContent = score;
  $('#score-niveau').textContent = niveauMots;
  $('#score-resume').textContent = r.criteres_non_verifies
    ? T.resume(r.criteres_verifies, r.criteres_non_verifies)
    : T.resumeAll(r.criteres_verifies);
  $('#score-bar-fill').style.width = `${score}%`;
  const badge = $('#mode-badge');
  badge.hidden = false;
  badge.textContent = mode === 'local' ? T.modeLocal : T.modeServer;
  badge.classList.toggle('local', mode === 'local');

  // what remains uncertain
  const ul = $('#incertain-liste');
  ul.replaceChildren(...(r.incertain.length ? r.incertain : [T.uncertainEmpty]).map((s) => el('li', { textContent: s })));

  // criteria, numbered in display order
  const numerotes = r.criteres.map((c, i) => ({ ...c, n: i + 1, trouvee: !!c.citation && texte.includes(c.citation) }));
  $('#criteres').replaceChildren(...numerotes.map((c) => rendreCritere(c, mode)));

  // annotated text
  $('#annote').replaceChildren(...annoter(texte, numerotes));

  // trace
  const tr = r.trace || {};
  const ms = tr.duree_ms ?? 0;
  let ligne = T.trace(tr.appels_ia ?? 0, ms, tr.cout_usd ?? 0);
  if (ms < 1000) ligne = ligne.replace(/[\d.,]+ s/, `${Math.max(1, Math.round(ms))} ms`);
  $('#trace').textContent = mode === 'local' ? `${ligne} · ${T.traceLocal}` : ligne;

  $('#score-wrap').hidden = false;
  details.hidden = false;
}

function rendreCritere(c, mode) {
  const T = UI[lang];
  const estMusee = c.id === 'musee';
  const par = mode === 'local' && (c.id === 'precision' || c.id === 'emotion') ? T.parLocal : (T.par[c.par] || c.par);
  const meta = [estMusee ? T.poidsMusee : T.poids(c.poids), T.points(c.points), `${T.decidedBy} ${par}`].join(' · ');
  const li = el('li', { className: `critere etat-${c.etat}` },
    el('div', { className: 'c-head' },
      el('span', { className: 'c-num', textContent: c.n, 'aria-hidden': 'true' }),
      el('h3', { className: 'c-label' }, el('span', { className: 'sr-only', textContent: `${c.n}. ` }), c.label),
      el('span', { className: `etat etat-${c.etat}` }, el('span', { 'aria-hidden': 'true', textContent: `${ICONES[c.etat]} ` }), T.etat[c.etat])),
    el('p', { className: 'c-meta', textContent: meta }),
    el('p', { className: 'c-raison', textContent: c.raison }));
  if (c.citation) {
    li.append(el('blockquote', { className: 'c-cite' },
      el('span', { className: 'sr-only', textContent: `${T.quote} : ` }),
      lang === 'fr' ? `« ${c.citation} »` : `“${c.citation}”`,
      c.trouvee ? null : el('span', { className: 'c-missing', textContent: ` ${T.quoteMissing}` })));
  }
  return li;
}

// Splits the text into plain parts and <mark>s for each quote found. Identical quotes share one mark
// (e.g. criteria 5 and 10 quoting the same sentence); a quote overlapping an earlier one is not marked twice.
function annoter(texte, criteres) {
  const T = UI[lang];
  const ranges = [];
  for (const c of criteres) {
    if (!c.trouvee) continue;
    const start = texte.indexOf(c.citation);
    const end = start + c.citation.length;
    const same = ranges.find((r) => r.start === start && r.end === end);
    if (same) { same.items.push(c); continue; }
    if (ranges.some((r) => start < r.end && r.start < end)) continue;
    ranges.push({ start, end, items: [c] });
  }
  ranges.sort((a, b) => a.start - b.start);
  const parts = [];
  let pos = 0;
  for (const r of ranges) {
    if (r.start > pos) parts.push(texte.slice(pos, r.start));
    const pire = r.items.find((c) => c.etat === 'probleme') || r.items.find((c) => c.etat === 'non_verifie') || r.items[0];
    const desc = r.items.map((c) => `${c.n} (${T.etat[c.etat]})`).join(', ');
    parts.push(el('mark', { className: `m-${pire.etat}` },
      el('span', { className: 'sr-only', textContent: `${T.markStart(desc, '')} ` }),
      texte.slice(r.start, r.end),
      el('sup', { className: 'm-num', 'aria-hidden': 'true', textContent: r.items.map((c) => c.n).join(',') }),
      el('span', { className: 'sr-only', textContent: ` ${T.markEnd}` })));
    pos = r.end;
  }
  if (pos < texte.length) parts.push(texte.slice(pos));
  return parts;
}

function rendreMethode() {
  const T = UI[lang];
  const M = T.method;
  const rows = CRITERES.map((c, i) => el('tr', {},
    el('td', { textContent: i + 1 }),
    el('td', { textContent: LABELS[lang][c.id] }),
    el('td', { textContent: T.par[c.par] }),
    el('td', { textContent: c.id === 'musee' ? T.poidsMusee : c.poids })));
  const table = el('table', { className: 'poids' },
    el('caption', { textContent: M.tableCaption }),
    el('thead', {}, el('tr', {}, ...M.cols.map((h) => el('th', { scope: 'col', textContent: h })))),
    el('tbody', {}, ...rows));
  const list = (items) => el('ul', {}, ...items.map((s) => el('li', { textContent: s })));
  $('#methode-contenu').replaceChildren(
    el('p', { textContent: M.intro }),
    el('div', { className: 'table-wrap' }, table),
    el('h3', { textContent: M.formulaTitle }), list(M.formula),
    el('h3', { textContent: M.limitsTitle }), list(M.limits));
}

// ---------- wiring ----------

form.addEventListener('submit', (e) => { e.preventDefault(); analyser(); });
textarea.addEventListener('input', () => { majCompteur(); if (errorBox.textContent) erreur(''); });
$('#effacer').addEventListener('click', () => {
  enCours?.abort();
  textarea.value = '';
  dernier = null;
  erreur('');
  status.textContent = '';
  $('#score-wrap').hidden = true;
  details.hidden = true;
  majCompteur();
  textarea.focus();
});
for (const b of document.querySelectorAll('[data-preset]')) {
  b.addEventListener('click', () => {
    textarea.value = PRESETS[b.dataset.preset][lang];
    majCompteur();
    analyser();
  });
}
for (const b of document.querySelectorAll('[data-lang]')) b.addEventListener('click', () => changerLangue(b.dataset.lang));

appliquerLangue();
