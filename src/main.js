import '@fontsource/atkinson-hyperlegible/400.css';
import '@fontsource/atkinson-hyperlegible/700.css';
import '@fontsource-variable/fraunces';
import './style.css';
import data from '../content/exhibits.json';

const defis = __DEFIS__; // from vite.config.js: [{ id, title, description, team, href }]
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const main = $('main');
const roomOrder = data.rooms.map((r) => r.id);
const exhibitsOf = (roomId) => data.exhibits.filter((e) => e.room === roomId).sort((a, b) => a.year - b.year);

let museum3d = null; // created on first 3D visit, then reused
let current = { mode: null, room: null };

export function announce(msg) {
  const a = $('announcer');
  a.textContent = '';
  setTimeout(() => (a.textContent = msg), 50);
}

function notice(msg) {
  $('notice').hidden = !msg;
  $('notice').textContent = msg || '';
}

// ---- Routing: #/<mode>/<room>  (mode = 3d | texte) ----
function parseHash() {
  const [mode, room] = location.hash.replace(/^#\/?/, '').split('/');
  return {
    mode: mode === '3d' || mode === 'texte' ? mode : localStorage.getItem('mode') || '3d',
    room: roomOrder.includes(room) ? room : 'hall',
  };
}
const href = (mode, room) => `#/${mode}/${room}`;

async function route() {
  let { mode, room } = parseHash();
  if (mode === '3d' && !museum3d) {
    try {
      const { createMuseum3D } = await import('./scene.js'); // three.js only loads for the 3D visit
      museum3d = createMuseum3D($('museum'), (i) => main.querySelectorAll('.stop')[i]?.click());
    } catch (err) {
      console.error(err);
      notice("La 3D ne fonctionne pas sur cet appareil : voici la visite accessible, avec tout le contenu.");
      mode = 'texte';
    }
  }
  localStorage.setItem('mode', mode);
  const changed = mode !== current.mode || room !== current.room;
  current = { mode, room };
  renderChrome();
  mode === '3d' ? render3D(room) : renderTexte(room);
  if (changed) {
    const h1 = main.querySelector('h1');
    document.title = `${h1.textContent} — Musée 2046`;
    h1.focus();
  }
}

function renderChrome() {
  const { mode, room } = current;
  for (const m of ['3d', 'texte']) {
    const a = $(`mode-${m}`);
    a.href = href(m, room);
    m === mode ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  }
  $('brand').href = href(mode, 'hall');
  $('stage').hidden = mode !== '3d';
  document.body.dataset.mode = mode;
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
  return `${e.image ? `<figure><img src="${esc(e.image)}" alt="${esc(e.alt)}" loading="lazy"></figure>` : ''}
    <p class="lede">${esc(e.short)}</p>
    <p>${esc(e.long)}</p>
    <p class="source">Source : ${e.source.url ? `<a href="${esc(e.source.url)}">${esc(e.source.label)}</a>` : esc(e.source.label)}</p>`;
}

// ---- 3D visit: the canvas is decoration, the DOM list below drives it ----
function render3D(roomId) {
  const room = data.rooms.find((r) => r.id === roomId);
  let stops;
  if (roomId === 'hall') {
    const { rooms, doors } = hallDoors('3d');
    stops = [...rooms, ...doors];
  } else {
    stops = exhibitsOf(roomId).map((e) => ({ label: e.title, sub: e.year, kind: 'exhibit', exhibit: e }));
  }
  main.innerHTML = `
    <section class="hud" aria-labelledby="room-title">
      <h1 id="room-title" tabindex="-1">${esc(roomId === 'hall' ? data.museum.title : room.title)}</h1>
      <p class="period">${esc(room.period)}</p>
      <p class="help">Tab ou flèches : avancer · Entrée : ${roomId === 'hall' ? 'entrer' : 'ouvrir la fiche'}</p>
      <ul class="stops">${stops.map((s, i) => `<li>${
        s.kind === 'exhibit' ? `<button type="button" class="stop" data-i="${i}">${esc(s.label)}, ${s.sub}</button>`
        : s.href ? `<a class="stop" data-i="${i}" href="${esc(s.href)}">${esc(s.label)} <span>${esc(s.sub)}</span></a>`
        : `<button type="button" class="stop" data-i="${i}" aria-disabled="true">${esc(s.label)} <span>${esc(s.sub)}</span></button>`
      }</li>`).join('') || '<li>Les œuvres arrivent bientôt.</li>'}</ul>
      ${roomNav('3d', roomId)}
    </section>`;

  museum3d.showRoom(roomId, stops);
  const els = [...main.querySelectorAll('.stop')];
  els.forEach((el, i) => {
    el.addEventListener('focus', () => {
      museum3d.goTo(i);
      announce(stops[i].exhibit ? `${stops[i].label}, ${stops[i].sub}. ${stops[i].exhibit.short}` : `${stops[i].label}. ${stops[i].sub}`);
    });
    el.addEventListener('click', () => {
      museum3d.goTo(i);
      if (stops[i].exhibit) openFiche(stops[i].exhibit, el);
      else if (!stops[i].href) announce(`${stops[i].label} : bientôt ouvert.`);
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
function openFiche(e, from) {
  opener = from;
  $('fiche-title').textContent = e.title;
  $('fiche-meta').innerHTML = metaHTML(e);
  $('fiche-body').innerHTML = bodyHTML(e);
  $('fiche').showModal();
}
$('fiche-close').addEventListener('click', () => $('fiche').close());
$('fiche').addEventListener('close', () => opener?.focus());

// Skip link without breaking the hash router
$('skip').addEventListener('click', (ev) => { ev.preventDefault(); main.focus(); });

window.addEventListener('hashchange', route);
route();
