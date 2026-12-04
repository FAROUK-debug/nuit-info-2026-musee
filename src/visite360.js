// The 360° visit (design approved 04-12, canvas « Musée 2006 → 2046 — design 3D + Mnémo »):
// Blender panoramas, buttons to move from stop to stop, artworks you touch to hear Mnémo tell them,
// a door at the end of each room (the room question is asked by main.js/quiz.js when you go through).
import salles from '../content/salles.json';
import questions from '../content/questions-mnemo.json';
import { createPano } from './pano.js';
import { dire, texte, ecouter, etat, pause, reprendre, estMuet, setMuet } from './voix.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const BASE = import.meta.env.BASE_URL;
const OWL = (pose) => `${BASE}assets/mascotte/${pose}.webp`;
const ICON = {
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16l13-8z" fill="currentColor"/></svg>',
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1" fill="currentColor"/><rect x="14" y="5" width="4" height="14" rx="1" fill="currentColor"/></svg>',
  left: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18l-6-6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
  right: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18l6-6-6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
  up: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
  down: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
  sound: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
  mute: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M16 9l5 6M21 9l-5 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
  close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
  coin: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 7v10M9 9.5h4.5a1.5 1.5 0 0 1 0 3h-3a1.5 1.5 0 0 0 0 3H15" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
};
const ERAS = ['2006-2015', '2016-2025', '2026-2035', '2036-2046'];

let pano = null;
let stopOf = {}; // room → current stop, kept while the visitor goes back and forth
let heardIntro = new Set();

export const salleExiste = (room) => !!salles[room]?.stops?.length;

export function render360(main, ctx) {
  const { room, data, href, mode, mascotte, score } = ctx;
  const S = salles[room];
  const r = data.rooms.find((x) => x.id === room);
  const all = data.exhibits;
  const oeuvres = S.hotspots.filter((h) => h.kind === 'oeuvre').map((h) => ({ ...h, e: all.find((e) => e.id === h.id) })).filter((h) => h.e);
  oeuvres.sort((a, b) => a.e.year - b.e.year);
  const porte = S.hotspots.find((h) => h.kind === 'porte');
  const porteRoom = data.rooms.find((x) => x.id === porte.id);
  const s = score();
  const label = room === 'hall' ? 'Le hall · 2046' : `${r.title.split('—')[0].trim()} · ${r.period}`;
  const name = room === 'hall' ? data.museum.title : r.title.split('—')[1]?.trim() || r.title;

  main.innerHTML = `
  <div class="v360">
    <header class="v-top">
      <a class="v-brand" href="#/3d/hall">Musée <span>2006 → 2046</span></a>
      <nav class="v-eras" aria-label="Frise des salles"><ol>
        <li><a href="${href(mode, 'hall')}" ${room === 'hall' ? 'aria-current="page"' : ''} style="--c:#f2b544"><span class="dot"></span><span class="t">Hall</span></a></li>
        ${ERAS.map((id) => { const x = data.rooms.find((y) => y.id === id); return `<li><a href="${href(mode, id)}" ${id === room ? 'aria-current="page"' : ''} style="--c:var(--era-${id})"><span class="dot"></span><span class="t">${x.period}</span></a></li>`; }).join('')}
      </ol></nav>
      <span class="v-credits" title="Crédits pour passer une question">${ICON.coin}<span>${s.credits}</span><span class="sr-only"> crédits</span></span>
      <button type="button" class="v-icon" id="v-mute" aria-pressed="${estMuet()}" aria-label="Voix de Mnémo">${estMuet() ? ICON.mute : ICON.sound}</button>
      <a class="v-access" href="${href('texte', room)}">Visite accessible</a>
    </header>

    <div class="v-title"><p class="v-kicker">${esc(label)}</p><h1 id="room-title" tabindex="-1">${esc(name)}</h1></div>

    <div class="v-spots" id="v-spots"></div>

    <div class="v-mnemo">
      <button type="button" class="v-owl" id="v-owl" aria-label="Mnémo : réécouter"><img src="${OWL('parle')}" alt=""></button>
      <p class="v-bubble" id="v-bubble" aria-live="polite"></p>
    </div>

    <nav class="v-move" aria-label="Se déplacer">
      <button type="button" class="v-icon" data-turn="-45" aria-label="Tourner à gauche">${ICON.left}</button>
      <button type="button" class="v-step" id="v-back" aria-label="Reculer">${ICON.down}<span aria-hidden="true">Reculer</span></button>
      <button type="button" class="v-step v-go" id="v-go">${ICON.up}<span>Avancer</span></button>
      <button type="button" class="v-icon" data-turn="45" aria-label="Tourner à droite">${ICON.right}</button>
    </nav>
    <p class="v-hint" aria-hidden="true">Glissez pour regarder · touchez une œuvre</p>

    <ul class="sr-only" aria-label="Œuvres de cette salle">${oeuvres.map((o, i) => `<li><button type="button" class="stop" data-i="${i}">${esc(o.e.title)}, ${o.e.year}</button></li>`).join('')}
      <li><a href="${href(mode, porte.id)}">Porte : ${esc(porteRoom.title)}</a></li></ul>
  </div>`;

  const $ = (sel) => main.querySelector(sel);
  // one viewer for the whole visit; the hotspot layer is recreated with each room page
  if (!pano) pano = createPano(document.getElementById('museum'), $('#v-spots'));
  else pano.setLayer($('#v-spots'));

  // ---- Mnémo: bubble = the words of the line playing ----
  const bubble = $('#v-bubble');
  const say = (key) => { bubble.textContent = texte(key); bubble.hidden = false; return dire(key); };
  $('#v-owl').addEventListener('click', () => say(room === 'hall' && !heardIntro.has('bienvenue') ? 'bienvenue' : `salle-${room}`));
  $('#v-mute').addEventListener('click', (e) => {
    setMuet(!estMuet());
    e.currentTarget.setAttribute('aria-pressed', estMuet());
    e.currentTarget.innerHTML = estMuet() ? ICON.mute : ICON.sound;
  });
  // Back in the hall with every era answered: Mnémo closes the visit (once per page load)
  if (room === 'hall' && score().faites === score().total && !heardIntro.has('fin')) {
    heardIntro.add('fin'); heardIntro.add(room); heardIntro.add('bienvenue');
    say('fin');
  } else if (!heardIntro.has(room)) {
    heardIntro.add(room);
    const first = room === 'hall' && !heardIntro.has('bienvenue') ? 'bienvenue' : `salle-${room}`;
    heardIntro.add(first);
    say(first);
  } else bubble.textContent = 'Touchez une œuvre : je vous raconte son histoire.';

  // ---- hotspots for this stop ----
  const at = () => stopOf[room] ?? 0;
  const dirFrom = (pos) => { const p = S.stops[at()]; return { x: pos[0] - p[0], y: pos[1] - p[1], z: pos[2] - p[2] }; };
  function spots() {
    return [
      ...oeuvres.map((o, i) => {
        const el = document.createElement('button');
        const d = dirFrom(o.pos);
        // far artworks line up behind near ones: only the ring, the name on hover / focus (no overlapping labels)
        el.type = 'button'; el.className = Math.hypot(d.x, d.z) > 9 ? 'spot loin' : 'spot';
        el.innerHTML = `<span class="ring"></span><span class="lbl"><strong>${esc(o.e.title)}</strong> · ${o.e.year}</span>`;
        el.setAttribute('aria-label', `Écouter : ${o.e.title}, ${o.e.year}`);
        el.addEventListener('click', () => openCartel(o.e, el));
        return { el, dir: vec(dirFrom(o.pos)) };
      }),
      (() => {
        const el = document.createElement('a');
        el.className = 'spot porte'; el.href = href(mode, porte.id);
        el.style.setProperty('--c', `var(--era-${porte.id})`);
        el.innerHTML = `<span class="lbl">${porte.id === 'hall' ? 'Retour au hall' : esc(porteRoom.title.split('—')[0].trim())} ${ICON.right}</span>`;
        return { el, dir: vec(dirFrom(porte.pos)) };
      })(),
    ];
  }
  const img = (i) => `${BASE}assets/salles/${room}/stop-${i}.webp`;
  async function go(i, opts) {
    stopOf[room] = Math.max(0, Math.min(S.stops.length - 1, i));
    $('#v-back').disabled = at() === 0;
    $('#v-go').disabled = at() === S.stops.length - 1;
    await pano.show(img(at()), spots(), opts);
    [at() - 1, at() + 1].filter((k) => k >= 0 && k < S.stops.length).forEach((k) => pano.preload(img(k)));
  }
  $('#v-go').addEventListener('click', () => go(at() + 1));
  $('#v-back').addEventListener('click', () => go(at() - 1));
  main.querySelectorAll('[data-turn]').forEach((b) => b.addEventListener('click', () => pano.turn(+b.dataset.turn)));
  go(at(), { keepLook: false });

  // ---- the cartel: Mnémo tells the artwork, the visitor can ask 2 recorded questions ----
  const panel = document.getElementById('cartel');
  let opener = null;
  function openCartel(e, from) {
    opener = from;
    panel.querySelector('.c-kicker').textContent = `${room === 'hall' ? 'Exposition du moment' : r.title.split('—')[0].trim()} · ${e.year}${e.fiction ? ' · Anticipation' : ''}`;
    panel.querySelector('h2').textContent = e.title;
    panel.querySelector('.c-short').textContent = e.short;
    const im = panel.querySelector('.c-img');
    im.src = `${BASE}${e.image}`; im.alt = e.alt || '';
    panel.querySelector('.c-source').innerHTML = `Source : ${e.source.url ? `<a href="${esc(e.source.url)}" target="_blank" rel="noopener">${esc(e.source.label)}</a>` : esc(e.source.label)}`;
    const qa = questions[e.id] || [];
    panel.querySelector('.c-ask').hidden = !qa.length;
    panel.querySelector('.c-chips').innerHTML = qa.map((q, k) => `<li><button type="button" data-k="${k}">${ICON.play}<span>${esc(q.question)}</span></button></li>`).join('');
    panel.querySelectorAll('.c-chips button').forEach((b) => b.addEventListener('click', () => {
      panel.querySelectorAll('.c-chips button').forEach((x) => x.removeAttribute('aria-current'));
      b.setAttribute('aria-current', 'true');
      play(`ask-${e.id}-${b.dataset.k}`);
    }));
    panel.hidden = false;
    document.body.classList.add('cartel-open');
    panel.querySelector('h2').focus();
    play(`oeuvre-${e.id}`);
    mascotte('fiche', { oeuvre: e.id, id: e.id, title: e.title, year: e.year, short: e.short, ouverte: true });
  }
  function play(key) {
    panel.dataset.key = key;
    dire(key);
  }
  function closeCartel() {
    if (panel.hidden) return;
    panel.hidden = true;
    document.body.classList.remove('cartel-open');
    pause();
    opener?.focus();
  }
  panel.querySelector('.c-close').onclick = closeCartel;
  panel.onkeydown = (ev) => { if (ev.key === 'Escape') closeCartel(); };
  panel.querySelector('.c-play').onclick = () => (etat().playing ? pause() : (etat().key === panel.dataset.key ? reprendre() : play(panel.dataset.key)));

  // subtitles: the words of the line, the part already said brighter
  const unlisten = ecouter((st) => {
    if (!document.body.contains(main.querySelector('.v360'))) return unlisten();
    const key = panel.dataset.key;
    if (!panel.hidden && st.key === key) {
      const words = texte(key);
      const k = st.d ? Math.round(words.length * Math.min(1, st.t / st.d)) : 0;
      panel.querySelector('.c-sub').innerHTML = `<span class="said">${esc(words.slice(0, k))}</span>${esc(words.slice(k))}`;
      panel.querySelector('.c-bar i').style.width = `${st.d ? (100 * st.t) / st.d : 0}%`;
      panel.querySelector('.c-time').textContent = st.d ? `${fmt(st.t)} / ${fmt(st.d)}` : '';
      panel.querySelector('.c-play').innerHTML = st.playing ? ICON.pause : ICON.play;
      panel.querySelector('.c-play').setAttribute('aria-label', st.playing ? 'Mettre Mnémo en pause' : 'Écouter Mnémo');
    }
  });

  // window.musee compatibility: stop i = artwork i of this room (by year)
  main.querySelectorAll('.stop').forEach((b) => b.addEventListener('click', () => openCartel(oeuvres[+b.dataset.i].e, b)));
  return {
    showStop: (i) => { const o = oeuvres[i]; if (o) pano.face(vec(dirFrom(o.pos))); },
    close: closeCartel,
  };
}

const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
function vec(d) { return { ...d, length: () => Math.hypot(d.x, d.y, d.z), clone() { return vec(d); } }; }
