import '@fontsource/atkinson-hyperlegible/400.css';
import '@fontsource/atkinson-hyperlegible/700.css';
import '@fontsource-variable/fraunces';
import './style.css';
import data from '../content/exhibits.json';
import { mascotte } from './mascotte.js';
import '../defis/mascotte/mascotte.js'; // Mnémo, la mascotte (équipe C)
import { ask, owed, visited, score } from './quiz.js';
import { loadVisitorExhibits } from './visiteurs.js';

const defis = __DEFIS__; // from vite.config.js: [{ id, title, description, team, href }]
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const main = $('main');
const roomOrder = data.rooms.map((r) => r.id);
const exhibitsOf = (roomId) => data.exhibits.filter((e) => e.room === roomId).sort((a, b) => a.year - b.year);

let museum3d = null; // created on first 3D visit, then reused for both looks
let current = { mode: null, room: null, oeuvre: null };
let showStop = null; // 3D: move the camera to stop i, announce it, tell the guide (set by render3D)
let silentFocus = false; // focus moved by script: don't move the camera or re-announce

const MODES = {
  '3d': { label: 'Visite 3D', desc: 'Le musée en 3D complète, pour un ordinateur ou un téléphone récent.' },
  points: { label: 'Visite 3D légère', desc: 'Le même musée dessiné en points lumineux, comme un souvenir : rapide même sur un appareil ancien.' },
  texte: { label: 'Visite accessible', desc: 'Tout le contenu en texte, au clavier et au lecteur d’écran. La plus légère de toutes.' },
};
const is3D = (mode) => mode === '3d';
let fallback = false; // WebGL failed: the text visit stands in for the 3D

// ---- Game rules: rooms open one after the other ----
// Room 1 is open from the start. A room is open from the hall once visited; the first visit
// of the next room is only through the glowing door at the far end of the previous one.
const ORDER = data.rooms.filter((r) => r.id !== 'hall').map((r) => r.id); // salles 1→4, then the temporary room
const COVERS = { '2006-2015': 'm-pesa', '2016-2025': 'trou-noir-image', '2026-2035': 'dictionnaire-cachalots', '2036-2046': 'humains-sur-mars' };
const SEEN = 'salles-vues';
const seen = new Set((() => { try { return JSON.parse(localStorage.getItem(SEEN)) || []; } catch { return []; } })());
function markSeen(room) {
  if (room === 'hall' || seen.has(room)) return;
  seen.add(room);
  try { localStorage.setItem(SEEN, JSON.stringify([...seen])); } catch { /* progress just isn't kept */ }
}
let porte = null; // room the visitor is walking into through a door
// The text visit never locks rooms: a screen-reader visitor picks any room from the list
const isOpen = (room, mode = current.mode) => mode === 'texte' || room === 'hall' || room === ORDER[0] || seen.has(room) || porte === room;
function lockedMsg(room) {
  const missing = ORDER.slice(0, ORDER.indexOf(room)).filter((r) => !seen.has(r)).length;
  return missing
    ? `Vous ne pouvez pas entrer dans cette salle avant d’avoir visité ${missing > 1 ? 'les salles précédentes' : 'la salle précédente'}.`
    : 'Pour entrer dans cette salle, traversez la porte lumineuse au fond de la salle précédente.';
}
function sayLocked(room) {
  const texte = lockedMsg(room);
  mascotte('dire', { texte });
  announce(texte);
}

export function announce(msg) {
  const a = $('announcer');
  a.textContent = '';
  setTimeout(() => (a.textContent = msg), 50);
}

function notice(msg) {
  $('notice').hidden = !msg;
  $('notice').textContent = msg || '';
}

// ---- Routing: #/ = entry screen, #/<mode>/<room>. 3D, or the accessible text visit (chosen, or when WebGL fails) ----
function parseHash() {
  const [mode, room] = location.hash.replace(/^#\/?/, '').split('/');
  const texte = mode === 'texte' || fallback || !window.WebGL2RenderingContext;
  return { mode: MODES[mode] ? (texte ? 'texte' : '3d') : null, room: roomOrder.includes(room) ? room : 'hall' };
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
      fallback = true;
    }
  }
  // A locked room (typed link, hall table, guide): stay where you were, Mnémo explains
  if (mode && !isOpen(room, mode)) {
    sayLocked(room);
    history.replaceState(null, '', current.mode ? href(current.mode, current.room) : href(mode, 'hall'));
    if (!current.mode) route();
    else routeDone();
    return;
  }
  // Leaving a room for another one: one question about the room just visited (Escape = stay)
  const due = mode && owed(room);
  if (due) {
    const ok = await ask(due, data.rooms.find((r) => r.id === due).title);
    if (seq !== routeSeq) return;
    if (!ok) {
      porte = null;
      history.replaceState(null, '', current.mode ? href(current.mode, current.room) : href(mode, 'hall'));
      if (!current.mode) route();
      else routeDone();
      return;
    }
  }
  const changed = mode !== current.mode || room !== current.room;
  current = { mode, room, oeuvre: changed ? null : current.oeuvre };
  renderChrome();
  if (!mode) renderAccueil();
  else if (is3D(mode)) render3D(room, mode);
  else renderTexte(room);
  if (mode) {
    visited(room);
    markSeen(room);
    porte = null;
    renderChrome();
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

// Top bar: where you are, rooms visited, quiz credits (seen before any question)
function renderChrome() {
  const { mode, room } = current;
  $('stage').hidden = !is3D(mode);
  document.body.dataset.mode = is3D(mode) ? '3d' : mode || 'accueil';
  $('status').hidden = !mode;
  // Switch between the two visits, in every state (the 3D link is gone when WebGL failed)
  const sw = $('mode-switch'), toTexte = mode !== 'texte';
  sw.hidden = !toTexte && (fallback || !window.WebGL2RenderingContext);
  sw.textContent = toTexte ? 'Visite accessible' : 'Visite 3D';
  sw.href = href(toTexte ? 'texte' : '3d', mode ? room : 'hall');
  if (!mode) return;
  const r = findRoom(room);
  $('st-room').textContent = room === 'hall' ? 'Le hall' : r.title.split(' — ')[0];
  $('st-rooms').textContent = `Salles : ${ORDER.slice(0, 4).filter((x) => seen.has(x)).length}/4`;
  $('st-credits').textContent = `Crédits : ${score().credits}`;
  const mouse = matchMedia('(pointer: fine)').matches;
  $('hint').textContent = mouse
    ? `Cliquez dans la salle pour viser à la souris · Z Q S D (W A S D) pour marcher · A / E (Q / E) pour tourner · clic : ${room === 'hall' ? 'entrer' : 'ouvrir'} · Échap : libérer la souris`
    : room === 'hall' ? 'Glissez pour regarder · touchez le sol pour marcher · touchez une salle ouverte pour y entrer'
      : 'Glissez pour regarder · touchez le sol pour marcher · touchez une œuvre pour l’ouvrir · la porte lumineuse mène à la salle suivante';
}

const roomTitle = (id) => (id === 'hall' ? data.museum.title : data.rooms.find((r) => r.id === id).title);

// Visit progress, shown in the text visit's hall
function scoreHTML() {
  const s = score();
  if (!s.faites) return `<p class="score">Petit jeu : en quittant chaque salle, une question vous attend. Vous avez ${s.credits} crédits pour en passer.</p>`;
  return `<p class="score">${s.faites === s.total ? 'Visite terminée !' : 'Votre visite :'} ${s.faites} salle(s) sur ${s.total} · ${s.justes} bonne(s) réponse(s) · ${s.credits} crédit(s).</p>`;
}

// ---- Entry screen: the story and one button ----
function renderAccueil() {
  try { localStorage.setItem('langue', 'fr'); } catch { /* French is the default anyway */ }
  main.innerHTML = `
    <h1 tabindex="-1">${esc(data.museum.title)} <span class="period">${esc(data.museum.subtitle)}</span></h1>
    <p class="lede">${esc(data.museum.story)}</p>
    <p class="score">Règle du jeu : seule la salle 1 est ouverte. Au fond de chaque salle, une porte lumineuse mène à la suivante.
      En sortant d’une salle, une question vous attend : vous avez ${score().credits} crédits pour en passer.</p>
    <p><a class="play" href="${href('3d', 'hall')}">Entrer dans le musée</a></p>
    <p><a href="${href('texte', 'hall')}">Visite accessible (texte seul)</a> : tout le contenu, au clavier et au lecteur d’écran.</p>`;
}

// Doors of the hall: one per room, then one per défi module
function hallDoors(mode) {
  const next = ORDER.findIndex((r) => !seen.has(r)); // first room not visited yet
  const arrowOn = next === -1 ? null : ORDER[Math.max(0, Math.min(next - 1, 3))]; // its door is in the room before it
  const rooms = ORDER.slice(0, 4).map((id) => {
    const r = findRoom(id), locked = !isOpen(id, mode);
    const cover = data.exhibits.find((e) => e.id === COVERS[id]) || exhibitsOf(id).find((e) => e.image);
    return {
      label: `${r.title}${locked ? ' (fermée)' : ''}`, short: r.title.split(' — ')[0], sub: r.period, kind: 'room', room: id,
      href: locked ? null : href(mode, id), locked, seen: seen.has(id), current: id === arrowOn, image: cover?.image,
    };
  });
  const doors = defis.map((d) => ({
    label: d.title, sub: d.href ? `Défi — équipe ${d.team}` : 'Défi — bientôt ouvert', href: d.href, kind: 'defi', desc: d.description,
  }));
  return { rooms, doors };
}

function roomNav(mode, room) {
  const i = roomOrder.indexOf(room);
  const link = (r, text) => (r ? `<li><a href="${href(mode, r.id)}" data-to="${r.id}">${text} : ${esc(r.title)}</a></li>` : '');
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
      <ul class="cards">${rooms.map((r) => `<li>${r.href ? `<a href="${r.href}"><strong>${esc(r.label)}</strong> <span>${esc(r.sub)}</span></a>`
        : `<p><strong>${esc(r.label)}</strong> <span>${esc(r.sub)} · visitez d’abord les salles précédentes</span></p>`}</li>`).join('')}</ul>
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
function render3D(roomId, look) {
  const room = data.rooms.find((r) => r.id === roomId);
  let stops;
  if (roomId === 'hall') {
    stops = hallDoors(look).rooms; // only the 4 rooms on the walls: the défis keep their own pages (and window.musee.ouvrirPorte)
  } else {
    const next = ORDER[ORDER.indexOf(roomId) + 1];
    stops = [
      ...exhibitsOf(roomId).map((e) => ({ label: e.title, sub: e.year, kind: 'exhibit', exhibit: e })),
      next && { label: `Porte lumineuse : ${findRoom(next).title}`, sub: 'Salle suivante', kind: 'door', next: true, href: href(look, next), to: next },
      { label: 'Porte du hall', sub: 'Retour au hall', kind: 'door', href: href(look, 'hall'), to: 'hall' },
    ].filter(Boolean);
  }
  main.innerHTML = `
    <section class="hud" aria-labelledby="room-title">
      <h1 id="room-title" tabindex="-1">${esc(roomId === 'hall' ? data.museum.title : room.title)}</h1>
      <p class="period">${esc(room.period)}</p>
      <p class="help">Tab ou flèches : avancer · Entrée : ${roomId === 'hall' ? 'entrer' : 'ouvrir la fiche ou passer la porte'}</p>
      <ul class="stops">${stops.map((s, i) => `<li>${
        s.kind === 'exhibit' ? `<button type="button" class="stop" data-i="${i}">${esc(s.label)}, ${s.sub}</button>`
        : s.href ? `<a class="stop" data-i="${i}" href="${esc(s.href)}"${s.to ? ` data-to="${s.to}"` : ''}>${esc(s.label)} <span>${esc(s.sub)}</span></a>`
        : `<button type="button" class="stop" data-i="${i}" aria-disabled="true">${esc(s.label)} <span>${esc(s.sub)}</span></button>`
      }</li>`).join('') || '<li>Les œuvres arrivent bientôt.</li>'}</ul>
    </section>`;

  museum3d.showRoom(roomId, stops, look);
  const els = [...main.querySelectorAll('.stop')];
  showStop = (i) => {
    museum3d.goTo(i);
    announce(stops[i].exhibit ? `${stops[i].label}, ${stops[i].sub}. ${stops[i].exhibit.short}` : `${stops[i].label}. ${stops[i].sub}`);
    if (stops[i].exhibit) focusOeuvre(stops[i].exhibit);
  };
  els.forEach((el, i) => {
    el.addEventListener('focus', () => { if (!silentFocus) showStop(i); });
    el.addEventListener('click', () => {
      museum3d.goTo(i);
      if (!stops[i].exhibit) {
        if (stops[i].locked) sayLocked(stops[i].room);
        else if (!stops[i].href) announce(`${stops[i].label} : bientôt ouvert.`);
        return;
      }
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
  announce(roomId === 'hall' ? `${room.title}. Seules les salles ouvertes se visitent.` : `${room.title}, ${exhibitsOf(roomId).length} œuvres. La porte lumineuse au fond mène à la salle suivante.`);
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

// A door (3D) or a "next room" link (text visit) lets the visitor into the room behind it
main.addEventListener('click', (ev) => { const a = ev.target.closest('[data-to]'); if (a) porte = a.dataset.to; });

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
const visitMode = () => current.mode || (fallback ? 'texte' : '3d');

async function allerSalle(salleId) {
  if (!findRoom(salleId)) throw new Error(`Salle inconnue : ${salleId}`);
  if (!isOpen(salleId)) { sayLocked(salleId); throw new Error(lockedMsg(salleId)); }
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
  changerMode: (mode) => (MODES[mode] ? navigate(href(mode === 'texte' ? 'texte' : '3d', current.mode ? current.room : 'hall')) : fail(`Mode inconnu : ${mode}`)), // 'points' now opens the 3D
  ouvrirPorte: async (defiId) => {
    const d = defis.find((x) => x.id === defiId);
    if (!d) throw new Error(`Porte inconnue : ${defiId}`);
    if (!d.href) throw new Error(`La porte « ${d.title} » n’est pas encore ouverte.`);
    location.href = d.href;
  },
};

// The voice guide is served by équipe B on the same domain; the museum works without it
const guideUrl = '/guide/guide.js'; // dans une variable : Vite ne cherche pas à le résoudre en dev
import(/* @vite-ignore */ guideUrl).catch(() => {});

window.addEventListener('hashchange', route);
loadVisitorExhibits(data.exhibits).finally(route);
