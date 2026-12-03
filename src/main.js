import '@fontsource/atkinson-hyperlegible/400.css';
import '@fontsource/atkinson-hyperlegible/700.css';
import '@fontsource-variable/fraunces';
import './style.css';
import data from '../content/exhibits.json';
import { mascotte } from './mascotte.js';
import { ask, owed, visited, score } from './quiz.js';

const defis = __DEFIS__; // from vite.config.js: [{ id, title, description, team, href }]
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const main = $('main');
const roomOrder = data.rooms.map((r) => r.id);
const exhibitsOf = (roomId) => data.exhibits.filter((e) => e.room === roomId).sort((a, b) => a.year - b.year);

let museum3d = null; // created on first 3D visit, then reused for both looks
let current = { mode: null, room: null };
let silentFocus = false; // focus moved by script: don't move the camera or re-announce

const MODES = {
  '3d': { label: 'Visite 3D', desc: 'Le musée en 3D complète, pour un ordinateur ou un téléphone récent.' },
  points: { label: 'Visite 3D légère', desc: 'Le même musée dessiné en points lumineux, comme un souvenir : rapide même sur un appareil ancien.' },
  texte: { label: 'Visite accessible', desc: 'Tout le contenu en texte, au clavier et au lecteur d’écran. La plus légère de toutes.' },
};
const is3D = (mode) => mode === '3d' || mode === 'points';

export function announce(msg) {
  const a = $('announcer');
  a.textContent = '';
  setTimeout(() => (a.textContent = msg), 50);
}

function notice(msg) {
  $('notice').hidden = !msg;
  $('notice').textContent = msg || '';
}

// Suggested visit for this device; the visitor always chooses.
function suggestedMode() {
  if (!window.WebGL2RenderingContext) return 'texte';
  // Missing deviceMemory/hardwareConcurrency (Safari, Firefox) counts as a strong device.
  const weak = (navigator.deviceMemory && navigator.deviceMemory <= 4) || navigator.hardwareConcurrency <= 4;
  return weak ? 'points' : '3d';
}

// ---- Routing: #/ = entry screen, #/<mode>/<room> (mode = 3d | points | texte) ----
function parseHash() {
  const [mode, room] = location.hash.replace(/^#\/?/, '').split('/');
  return { mode: MODES[mode] ? mode : null, room: roomOrder.includes(room) ? room : 'hall' };
}
const href = (mode, room) => `#/${mode}/${room}`;

let routeSeq = 0; // a newer navigation (e.g. browser Back while the quiz is open) cancels an older one
async function route() {
  const seq = ++routeSeq;
  if ($('quiz').open) $('quiz').close();
  let { mode, room } = parseHash();
  notice('');
  if (is3D(mode) && !museum3d) {
    try {
      const { createMuseum3D } = await import('./scene.js'); // three.js only loads for the 3D visits
      museum3d = createMuseum3D($('museum'), (i) => main.querySelectorAll('.stop')[i]?.click());
      if (seq !== routeSeq) return;
    } catch (err) {
      console.error(err);
      notice("La 3D ne fonctionne pas sur cet appareil : voici la visite accessible, avec tout le contenu.");
      mode = 'texte';
    }
  }
  if (mode) localStorage.setItem('mode', mode);
  // Leaving a room for another one: one question about the room just visited (Escape = stay)
  const due = mode && owed(room);
  if (due) {
    const ok = await ask(due, data.rooms.find((r) => r.id === due).title);
    if (seq !== routeSeq) return;
    if (!ok) {
      history.replaceState(null, '', current.mode ? href(current.mode, current.room) : href(mode, 'hall'));
      if (!current.mode) route();
      return;
    }
  }
  const changed = mode !== current.mode || room !== current.room;
  current = { mode, room };
  renderChrome();
  if (!mode) renderAccueil();
  else if (is3D(mode)) render3D(room, mode);
  else renderTexte(room);
  if (mode) {
    visited(room);
    if (changed) mascotte('salle', { room, title: roomTitle(room), period: data.rooms.find((r) => r.id === room).period, mode, oeuvres: exhibitsOf(room).map((e) => e.title) });
  }
  if (changed) {
    const h1 = main.querySelector('h1');
    document.title = `${h1.textContent} — Musée 2046`;
    silentFocus = true;
    h1.focus();
    silentFocus = false;
  }
}

function renderChrome() {
  const { mode, room } = current;
  for (const m of Object.keys(MODES)) {
    const a = $(`mode-${m}`);
    a.href = href(m, room);
    m === mode ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  }
  $('stage').hidden = !is3D(mode);
  document.body.dataset.mode = is3D(mode) ? '3d' : mode || 'accueil';
}

const roomTitle = (id) => (id === 'hall' ? data.museum.title : data.rooms.find((r) => r.id === id).title);

const LANGUES = { fr: 'Français', en: 'English', ar: 'العربية' };
const langue = () => { try { return localStorage.getItem('langue') || 'fr'; } catch { return 'fr'; } };

// Visit progress, shown in the hall
function scoreHTML() {
  const s = score();
  if (!s.faites) return `<p class="score">Petit jeu : en quittant chaque salle, une question vous attend. Vous avez ${s.credits} crédits pour en passer.</p>`;
  return `<p class="score">${s.faites === s.total ? 'Visite terminée !' : 'Votre visite :'} ${s.faites} salle(s) sur ${s.total} · ${s.justes} bonne(s) réponse(s) · ${s.credits} crédit(s).</p>`;
}

// ---- Entry screen: story, guide language, three equal choices ----
function renderAccueil() {
  const suggested = suggestedMode();
  const last = localStorage.getItem('mode');
  main.innerHTML = `
    <h1 tabindex="-1">${esc(data.museum.title)} <span class="period">${esc(data.museum.subtitle)}</span></h1>
    <p class="lede">${esc(data.museum.story)}</p>
    <fieldset class="langues">
      <legend>Langue de Mnémo, votre guide</legend>
      ${Object.entries(LANGUES).map(([l, name]) => `<label><input type="radio" name="langue" value="${l}" ${l === langue() ? 'checked' : ''}> <span lang="${l}"${l === 'ar' ? ' dir="rtl"' : ''}>${name}</span></label>`).join('')}
    </fieldset>
    <h2>Choisissez votre visite</h2>
    <p>Les trois visites montrent les mêmes salles et les mêmes œuvres. Vous pourrez changer à tout moment avec les boutons en haut de la page.</p>
    <ul class="cards choices">${Object.entries(MODES).map(([m, { label, desc }]) => `<li><a href="${href(m, 'hall')}">
      <strong>${label}</strong> <span>${desc}</span>
      ${m === suggested ? '<em class="tag">Conseillée pour cet appareil</em>' : ''}
      ${m === last && m !== suggested ? '<em class="tag">Votre dernier choix</em>' : ''}
    </a></li>`).join('')}</ul>`;
  main.querySelectorAll('input[name=langue]').forEach((r) => r.addEventListener('change', () => {
    try { localStorage.setItem('langue', r.value); } catch { /* choice just isn't kept */ }
    mascotte('langue', { lang: r.value });
  }));
}

// Doors of the hall: one per room, then one per défi module
function hallDoors(mode) {
  const rooms = data.rooms.filter((r) => r.id !== 'hall').map((r) => ({
    label: r.title, sub: r.period, href: href(mode, r.id), kind: 'room',
  }));
  const doors = defis.map((d) => ({
    label: d.title, sub: d.href ? `Défi — équipe ${d.team}` : 'Défi — bientôt ouvert', href: d.href, kind: 'defi', desc: d.description,
  }));
  return { rooms, doors };
}

function roomNav(mode, room) {
  const i = roomOrder.indexOf(room);
  const link = (r, text) => (r ? `<li><a href="${href(mode, r.id)}">${text} : ${esc(r.title)}</a></li>` : '');
  return `<nav class="room-nav" aria-label="Autres salles"><ul>
    ${room !== 'hall' ? `<li><a href="${href(mode, 'hall')}">Retour au hall</a></li>` : ''}
    ${link(i > 1 && data.rooms[i - 1], 'Salle précédente')}
    ${link(i > 0 && data.rooms[i + 1], 'Salle suivante')}
  </ul></nav>`;
}

// ---- Accessible visit: plain semantic HTML ----
function renderTexte(roomId) {
  const room = data.rooms.find((r) => r.id === roomId);
  if (roomId === 'hall') {
    const { rooms, doors } = hallDoors('texte');
    main.innerHTML = `
      <h1 tabindex="-1">${esc(data.museum.title)} <span class="period">${esc(data.museum.subtitle)}</span></h1>
      <p class="lede">${esc(data.museum.story)}</p>
      ${scoreHTML()}
      <h2>Les salles</h2>
      <ul class="cards">${rooms.map((r) => `<li><a href="${r.href}"><strong>${esc(r.label)}</strong> <span>${esc(r.sub)}</span></a></li>`).join('')}</ul>
      <h2>Les portes des défis</h2>
      <ul class="cards">${doors.map((d) => `<li>${d.href
        ? `<a href="${esc(d.href)}"><strong>${esc(d.label)}</strong> <span>${esc(d.desc)}</span></a>`
        : `<p><strong>${esc(d.label)}</strong> <span>${esc(d.desc)} (bientôt ouvert)</span></p>`}</li>`).join('')}</ul>`;
    return;
  }
  const items = exhibitsOf(roomId);
  main.innerHTML = `
    <h1 tabindex="-1">${esc(room.title)}</h1>
    <p class="period">${esc(room.period)}</p>
    <p class="lede">${esc(room.intro)}</p>
    ${items.length ? items.map(articleHTML).join('') : '<p>Cette salle se remplit : les œuvres arrivent bientôt.</p>'}
    ${roomNav('texte', roomId)}`;
}

function articleHTML(e) {
  return `<article class="exhibit" id="${esc(e.id)}">
    <h2>${esc(e.title)}</h2>
    <p class="meta">${metaHTML(e)}</p>
    ${bodyHTML(e)}
  </article>`;
}
const metaHTML = (e) => `${e.year}${e.fiction ? ' · <span class="tag">Anticipation</span>' : ''}`;
function bodyHTML(e) {
  return `${e.image && e.alt ? `<figure><img src="${esc(e.image)}" alt="${esc(e.alt)}" loading="lazy"></figure>` : ''}
    <p class="lede">${esc(e.short)}</p>
    <p>${esc(e.long)}</p>
    <p class="source">Source : ${e.source.url ? `<a href="${esc(e.source.url)}">${esc(e.source.label)}</a>` : esc(e.source.label)}</p>`;
}

// ---- 3D visit: the canvas is decoration, the DOM list below drives it ----
function render3D(roomId, look) {
  const room = data.rooms.find((r) => r.id === roomId);
  let stops;
  if (roomId === 'hall') {
    const { rooms, doors } = hallDoors(look);
    stops = [...rooms, ...doors];
  } else {
    stops = exhibitsOf(roomId).map((e) => ({ label: e.title, sub: e.year, kind: 'exhibit', exhibit: e }));
  }
  main.innerHTML = `
    <section class="hud" aria-labelledby="room-title">
      <h1 id="room-title" tabindex="-1">${esc(roomId === 'hall' ? data.museum.title : room.title)}</h1>
      <p class="period">${esc(room.period)}</p>
      <p class="help">Tab ou flèches : avancer · Entrée : ${roomId === 'hall' ? 'entrer' : 'ouvrir la fiche'}</p>
      ${roomId === 'hall' ? scoreHTML() : ''}
      <ul class="stops">${stops.map((s, i) => `<li>${
        s.kind === 'exhibit' ? `<button type="button" class="stop" data-i="${i}">${esc(s.label)}, ${s.sub}</button>`
        : s.href ? `<a class="stop" data-i="${i}" href="${esc(s.href)}">${esc(s.label)} <span>${esc(s.sub)}</span></a>`
        : `<button type="button" class="stop" data-i="${i}" aria-disabled="true">${esc(s.label)} <span>${esc(s.sub)}</span></button>`
      }</li>`).join('') || '<li>Les œuvres arrivent bientôt.</li>'}</ul>
      ${roomNav(look, roomId)}
    </section>`;

  museum3d.showRoom(roomId, stops, look);
  const els = [...main.querySelectorAll('.stop')];
  els.forEach((el, i) => {
    el.addEventListener('focus', () => {
      if (silentFocus) return;
      museum3d.goTo(i);
      announce(stops[i].exhibit ? `${stops[i].label}, ${stops[i].sub}. ${stops[i].exhibit.short}` : `${stops[i].label}. ${stops[i].sub}`);
      if (stops[i].exhibit) mascotte('oeuvre', { ...pick(stops[i].exhibit), ouverte: false });
    });
    el.addEventListener('click', () => {
      museum3d.goTo(i);
      if (!stops[i].exhibit) { if (!stops[i].href) announce(`${stops[i].label} : bientôt ouvert.`); return; }
      const wait = museum3d.restore(i); // light look: let the visitor see the memory come back first
      if (wait) announce('Le souvenir revient…');
      setTimeout(() => openFiche(stops[i].exhibit, el), wait);
    });
    el.addEventListener('keydown', (ev) => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[ev.key];
      if (!step) return;
      ev.preventDefault();
      els[(i + step + els.length) % els.length].focus();
    });
  });
  announce(`${room.title}, ${stops.length} ${roomId === 'hall' ? 'portes' : 'œuvres'}.`);
}

// ---- Exhibit card (native dialog: focus trap + Escape for free) ----
let opener = null;
const pick = (e) => ({ id: e.id, title: e.title, year: e.year, short: e.short });
function openFiche(e, from) {
  opener = from;
  mascotte('oeuvre', { ...pick(e), ouverte: true });
  $('fiche-title').textContent = e.title;
  $('fiche-meta').innerHTML = metaHTML(e);
  $('fiche-body').innerHTML = bodyHTML(e);
  $('fiche').showModal();
}
$('fiche-close').addEventListener('click', () => $('fiche').close());
$('fiche').addEventListener('close', () => {
  silentFocus = true;
  opener?.focus();
  silentFocus = false;
});

// Skip link without breaking the hash router
$('skip').addEventListener('click', (ev) => { ev.preventDefault(); main.focus(); });

window.addEventListener('hashchange', route);
route();
