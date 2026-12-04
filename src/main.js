import '@fontsource/atkinson-hyperlegible/400.css';
import '@fontsource/atkinson-hyperlegible/700.css';
import '@fontsource-variable/fraunces';
import './style.css';
import data from '../content/exhibits.json';
import { mascotte } from './mascotte.js';
import { ask, owed, visited, score } from './quiz.js';
import { loadVisitorExhibits } from './visiteurs.js';

const defis = __DEFIS__; // from vite.config.js: [{ id, title, description, team, href }]
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const main = $('main');
const roomOrder = data.rooms.map((r) => r.id);
const exhibitsOf = (roomId) => data.exhibits.filter((e) => e.room === roomId).sort((a, b) => a.year - b.year);

let v360 = null; // the 360° visit module (three.js), loaded on the first 3D visit
let closeCartel = () => {};
let current = { mode: null, room: null, oeuvre: null };
let showStop = null; // 3D: move the camera to stop i, announce it, tell the guide (set by render3D)
let silentFocus = false; // focus moved by script: don't move the camera or re-announce

const MODES = {
  '3d': { label: 'Visite 360°', desc: 'Les salles en images à 360°, rendues dans Blender : avancez avec les boutons, touchez une œuvre et Mnémo vous la raconte.' },
  texte: { label: 'Visite accessible', desc: 'Tout le contenu en texte, au clavier et au lecteur d’écran. La plus légère de toutes.' },
};
const is3D = (mode) => mode === '3d';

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
  return '3d'; // the 360° panoramas are light enough for old phones too
}

// ---- Routing: #/ = entry screen, #/<mode>/<room> (mode = 3d | points | texte) ----
function parseHash() {
  let [mode, room] = location.hash.replace(/^#\/?/, '').split('/');
  if (mode === 'points') mode = '3d'; // old links to the light 3D look
  // No entry menu any more (Ahmed, 04-12): the museum opens straight on the 360° hall, in French
  return { mode: MODES[mode] ? mode : '3d', room: roomOrder.includes(room) ? room : 'hall' };
}
const href = (mode, room) => `#/${mode}/${room}`;

let routeSeq = 0; // a newer navigation (e.g. browser Back while the quiz is open) cancels an older one
async function route() {
  const seq = ++routeSeq;
  if ($('quiz').open) $('quiz').close();
  let { mode, room } = parseHash();
  notice('');
  if (is3D(mode) && !v360) {
    try {
      v360 = await import('./visite360.js'); // three.js only loads for the 360° visit
      if (seq !== routeSeq) return;
    } catch (err) {
      console.error(err);
      notice("La 3D ne fonctionne pas sur cet appareil : voici la visite accessible, avec tout le contenu.");
      mode = 'texte';
    }
  }
  // A room without rendered panoramas (or the temporary exhibition, shown inside the hall) never
  // gets a black screen: its accessible visit opens instead.
  if (is3D(mode) && v360 && !v360.salleExiste(room)) {
    notice("Cette salle n'a pas encore sa visite 360° : voici sa visite accessible, avec tout le contenu.");
    mode = 'texte';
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
      else routeDone();
      return;
    }
  }
  const changed = mode !== current.mode || room !== current.room;
  current = { mode, room, oeuvre: changed ? null : current.oeuvre };
  renderChrome();
  if (!is3D(mode)) closeCartel();
  if (!mode) renderAccueil();
  else if (is3D(mode)) render3D(room);
  else renderTexte(room);
  if (mode) {
    visited(room);
    if (changed) mascotte('salle', { salle: room, room, title: roomTitle(room), period: data.rooms.find((r) => r.id === room).period, mode, oeuvres: exhibitsOf(room).map((e) => e.title) });
  }
  if (changed) {
    const h1 = main.querySelector('h1');
    document.title = `${h1.textContent} — Musée 2046`;
    silentFocus = true;
    h1.focus();
    silentFocus = false;
  }
  routeDone();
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
    <h2 tabindex="-1">${esc(e.title)}</h2>
    <p class="meta">${metaHTML(e)}</p>
    ${bodyHTML(e)}
  </article>`;
}
const metaHTML = (e) => `${e.year}${e.fiction ? ' · <span class="tag">Anticipation</span>' : ''}${
  e.origine === 'visiteur' ? ' · <span class="tag">Proposé par un visiteur · vérifié par DocAgent et l’équipe</span>' : ''}`;
function bodyHTML(e) {
  return `${e.image && e.alt ? `<figure><img src="${esc(e.image)}" alt="${esc(e.alt)}" loading="lazy"></figure>` : ''}
    <p class="lede">${esc(e.short)}</p>
    <p>${esc(e.long)}</p>
    <p class="source">Source : ${e.source.url ? `<a href="${esc(e.source.url)}">${esc(e.source.label)}</a>` : esc(e.source.label)}</p>`;
}

// ---- 3D visit: the canvas is decoration, the DOM list below drives it ----
function render3D(roomId) {
  closeCartel();
  const v = v360.render360(main, { room: roomId, data, href, mode: '3d', mascotte, score });
  showStop = v.showStop;
  closeCartel = v.close;
  announce(`${roomTitle(roomId)}.`);
}


// ---- Exhibit card (native dialog: focus trap + Escape for free) ----
let opener = null, ficheOeuvre = null;
const pick = (e) => ({ oeuvre: e.id, id: e.id, title: e.title, year: e.year, short: e.short });
function focusOeuvre(e) {
  current.oeuvre = e.id;
  mascotte('oeuvre', pick(e));
}
function openFiche(e, from) {
  opener = from;
  ficheOeuvre = e;
  mascotte('fiche', { ...pick(e), ouverte: true });
  $('fiche-title').textContent = e.title;
  $('fiche-meta').innerHTML = metaHTML(e);
  $('fiche-body').innerHTML = bodyHTML(e);
  $('fiche').showModal();
}
$('fiche-close').addEventListener('click', () => $('fiche').close());
$('fiche').addEventListener('close', () => {
  mascotte('fiche', { ...pick(ficheOeuvre), ouverte: false });
  silentFocus = true;
  opener?.focus();
  silentFocus = false;
});

// Skip link without breaking the hash router
$('skip').addEventListener('click', (ev) => { ev.preventDefault(); main.focus(); });

// ---- Remote control for the voice guide (équipe B): each call does exactly what a click does ----
let routeWaiters = [];
function routeDone() {
  routeWaiters.forEach((w) => w());
  routeWaiters = [];
}
function navigate(hash) {
  if (location.hash === hash) return Promise.resolve();
  return new Promise((resolve) => {
    routeWaiters.push(resolve);
    location.hash = hash;
  });
}
const fail = (msg) => Promise.reject(new Error(msg));
const findRoom = (id) => data.rooms.find((r) => r.id === id);
const findOeuvre = (id) => data.exhibits.find((e) => e.id === id);
// The dialog's close event (which puts focus back) comes a moment later: wait for it
const fermerFiche = () => new Promise((resolve) => {
  if (!$('fiche').open) return resolve();
  $('fiche').addEventListener('close', () => resolve(), { once: true });
  $('fiche').close();
});
const visitMode = () => current.mode || localStorage.getItem('mode') || suggestedMode();

async function allerSalle(salleId) {
  if (!findRoom(salleId)) throw new Error(`Salle inconnue : ${salleId}`);
  await navigate(href(visitMode(), salleId));
  // The visitor can cancel the room quiz (Escape): then they stay where they were
  if (current.room !== salleId) throw new Error('Le visiteur est resté dans la salle où il était.');
}

async function allerOeuvre(oeuvreId) {
  const e = findOeuvre(oeuvreId);
  if (!e) throw new Error(`Œuvre inconnue : ${oeuvreId}`);
  await fermerFiche();
  if (current.room !== e.room || !current.mode) await allerSalle(e.room);
  if (is3D(current.mode)) {
    const i = exhibitsOf(e.room).indexOf(e);
    silentFocus = true; // same as a visitor's Tab, without counting on the focus event (it waits while the window is in the background)
    main.querySelectorAll('.stop')[i].focus();
    silentFocus = false;
    showStop(i);
  } else {
    const h2 = document.getElementById(e.id).querySelector('h2');
    h2.focus();
    announce(`${e.title}, ${e.year}. ${e.short}`);
    focusOeuvre(e);
  }
}

async function ouvrirFiche(oeuvreId) {
  await allerOeuvre(oeuvreId);
  const e = findOeuvre(oeuvreId);
  if (is3D(current.mode)) {
    const opened = new Promise((r) => window.addEventListener('musee:fiche', r, { once: true }));
    main.querySelectorAll('.stop')[exhibitsOf(e.room).indexOf(e)].click(); // light look: the memory comes back first
    await opened;
  } else {
    openFiche(e, document.getElementById(e.id).querySelector('h2'));
  }
}

function voisine(step) {
  const list = exhibitsOf(current.room);
  if (!current.mode || !list.length) return fail('Il n’y a pas d’œuvre dans cette salle.');
  const i = list.findIndex((e) => e.id === current.oeuvre);
  const next = i === -1 ? list[step > 0 ? 0 : list.length - 1] : list[i + step];
  if (!next) return fail(step > 0 ? 'C’était la dernière œuvre de la salle.' : 'C’était la première œuvre de la salle.');
  return allerOeuvre(next.id);
}

window.musee = {
  etat: () => ({ mode: current.mode, salle: current.mode ? current.room : null, oeuvre: current.oeuvre, ficheOuverte: $('fiche').open }),
  salles: () => data.rooms.map(({ id, title, period, intro }) => ({ id, title, period, intro })),
  oeuvres: (salleId) => {
    if (!findRoom(salleId)) throw new Error(`Salle inconnue : ${salleId}`);
    return exhibitsOf(salleId).map((e) => ({ ...e }));
  },
  allerSalle,
  allerOeuvre,
  suivante: () => voisine(1),
  precedente: () => voisine(-1),
  ouvrirFiche,
  fermerFiche,
  changerMode: (mode) => (MODES[mode] ? navigate(href(mode, current.mode ? current.room : 'hall')) : fail(`Mode inconnu : ${mode}`)),
  ouvrirPorte: async (defiId) => {
    const d = defis.find((x) => x.id === defiId);
    if (!d) throw new Error(`Porte inconnue : ${defiId}`);
    if (!d.href) throw new Error(`La porte « ${d.title} » n’est pas encore ouverte.`);
    location.href = d.href;
  },
};

// The voice guide is served by équipe B on the same domain; the museum works without it
import(/* @vite-ignore */ '/guide/guide.js').catch(() => {});

window.addEventListener('hashchange', route);
loadVisitorExhibits(data.exhibits).finally(route);
