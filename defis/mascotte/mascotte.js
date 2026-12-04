// Mnémo, le hibou du musée (défi « Faire revenir une mascotte d'antan », équipe C).
// Le musée appelle window.mascotte.<action>(detail) (voir src/mascotte.js).
// Mnémo change d'époque avec la salle, retrouve la mémoire quand on lit les fiches, sait se taire,
// et prête son corps au guide vocal de l'équipe B (contrat : defis/mascotte/README.md).
// Il ne déplace jamais la visite : il dit comment faire, le visiteur garde la main.
import './mascotte.css';
import repos from '/assets/mascotte/repos.webp?url';
import parle from '/assets/mascotte/parle.webp?url';
import montre from '/assets/mascotte/montre.webp?url';
import content from '/assets/mascotte/content.webp?url';
import reflechit from '/assets/mascotte/reflechit.webp?url';

const POSES = { repos, parle, montre, content, reflechit };
const ERA = { '2006-2015': 'e2006', '2016-2025': 'e2016', '2026-2035': 'e2026', '2036-2046': 'e2036' };

// ---- Textes (fr / en / ar). Les intros de salle parlent comme leur époque. ----
const T = {
  fr: {
    nom: 'Mnémo, le hibou du musée',
    bonjour: "Bonjour, je suis Mnémo, l'archiviste du musée. Ma mémoire s'efface : chaque fiche que vous lisez m'en rend un morceau. Cliquez sur moi si vous êtes perdu.",
    hall: 'Le hall de 2046. Choisissez une salle, je voyage avec vous dans le temps.',
    temporaire: (d) => `${d.title} : ${d.oeuvres.length} œuvre(s), d'ici et d'ailleurs.`,
    eras: {
      e2006: (d) => `Salut !! 😀 Bienvenue en ${d.period}, je me suis mis à la mode : ${d.oeuvres.length} œuvres à voir, lol. Tab pour passer de l'une à l'autre !`,
      e2016: (d) => `Nouvelle salle débloquée 🔥 ${d.period} · ${d.oeuvres.length} œuvres · #science. Flèches ou Tab pour naviguer.`,
      e2026: (d) => `${d.period}. ${d.oeuvres.length} œuvres d'anticipation. Prenez votre temps.`,
      e2036: (d) => `Transmission du futur… ${d.period}. ${d.oeuvres.length} réussites qui n'ont pas encore eu lieu pour vous.`,
    },
    oeuvre: (d) => `« ${d.title} », ${d.year}. Entrée pour ouvrir la fiche.`,
    souvenir: (n, total) => `Ça me revient ! Mémoire : ${n}${total ? `/${total}` : ''}.`,
    memoirePleine: "Toute ma mémoire est revenue. Merci, vous avez sauvé le musée !",
    juste: (d) => `Bravo, c'est juste !${d.credits != null ? ` Crédits : ${d.credits}.` : ''}`,
    faux: "Pas tout à fait. La réponse est dans les fiches de cette salle : relisez-les, elle y est.",
    passe: 'Pas de souci, on y reviendra.',
    fin: (d) => `Tous les quiz sont finis : ${d.justes}/${d.total}. Mémoire sauvée, merci !`,
    inactif: "Toujours là ? Tab passe d'une œuvre à l'autre, Entrée ouvre la fiche, Échap la ferme.",
    clippy: "Il semble que vous visitiez un musée ! Voulez-vous de l'aide ? Et maintenant ? Et maintenant ?",
    aide: "Tab : œuvre suivante. Entrée : ouvrir la fiche. Échap : fermer. Le lien en haut ramène au hall. Alt+M : me réduire ou me rappeler.",
    fermer: 'Fermer la bulle', memoire: 'Mémoire de Mnémo',
    reglages: 'Réglages de Mnémo', bavardage: 'Bavardage', niveaux: ['Discrète', 'Normale', 'Bavarde'],
    muet: 'Faire taire Mnémo', modeClippy: 'Mode « Clippy » (insistant, pour comparer)', epoques: 'Costumes d\'époque',
    reduire: 'Réduire Mnémo', rappeler: 'Appeler Mnémo',
  },
  en: {
    nom: 'Mnémo, the museum owl',
    bonjour: "Hello, I'm Mnémo, the museum's archivist. My memory is fading: every card you read gives a piece back. Click me if you get lost.",
    hall: 'The hall of 2046. Pick a room, I travel through time with you.',
    temporaire: (d) => `${d.title}: ${d.oeuvres.length} exhibit(s), from here and elsewhere.`,
    eras: {
      e2006: (d) => `Hiii!! 😀 Welcome to ${d.period}, I'm in style now: ${d.oeuvres.length} exhibits, lol. Tab to go from one to the next!`,
      e2016: (d) => `New room unlocked 🔥 ${d.period} · ${d.oeuvres.length} exhibits · #science. Arrows or Tab to browse.`,
      e2026: (d) => `${d.period}. ${d.oeuvres.length} exhibits of anticipation. Take your time.`,
      e2036: (d) => `Transmission from the future… ${d.period}. ${d.oeuvres.length} achievements that haven't happened yet for you.`,
    },
    oeuvre: (d) => `"${d.title}", ${d.year}. Enter opens the card.`,
    souvenir: (n, total) => `It's coming back! Memory: ${n}${total ? `/${total}` : ''}.`,
    memoirePleine: 'All my memory is back. Thank you, you saved the museum!',
    juste: (d) => `Well done, that's right!${d.credits != null ? ` Credits: ${d.credits}.` : ''}`,
    faux: "Not quite. The answer is in this room's cards: read them again, it's there.",
    passe: "No problem, we'll come back to it.",
    fin: (d) => `All quizzes done: ${d.justes}/${d.total}. Memory saved, thank you!`,
    inactif: 'Still there? Tab goes to the next exhibit, Enter opens the card, Escape closes it.',
    clippy: "It looks like you're visiting a museum! Would you like help? How about now? And now?",
    aide: 'Tab: next exhibit. Enter: open the card. Escape: close. The link at the top goes back to the hall. Alt+M: hide or call me.',
    fermer: 'Close the bubble', memoire: "Mnémo's memory",
    reglages: 'Mnémo settings', bavardage: 'Chattiness', niveaux: ['Quiet', 'Normal', 'Chatty'],
    muet: 'Mute Mnémo', modeClippy: '"Clippy" mode (pushy, to compare)', epoques: 'Period costumes',
    reduire: 'Hide Mnémo', rappeler: 'Call Mnémo',
  },
  ar: {
    nom: 'منيمو، بومة المتحف',
    bonjour: 'مرحبًا، أنا منيمو، أمين أرشيف المتحف. ذاكرتي تتلاشى: كل بطاقة تقرؤها تعيد لي جزءًا منها. اضغط عليّ إن ضعت.',
    hall: 'بهو عام 2046. اختر قاعة، وسأسافر معك عبر الزمن.',
    temporaire: (d) => `${d.title}: ${d.oeuvres.length} عمل، من هنا ومن بعيد.`,
    eras: {
      e2006: (d) => `أهلااا!! 😀 مرحبًا بك في ${d.period}، لبست موضة ذلك الزمن: ${d.oeuvres.length} أعمال. Tab للانتقال بينها!`,
      e2016: (d) => `قاعة جديدة 🔥 ${d.period} · ${d.oeuvres.length} أعمال · #علوم. الأسهم أو Tab للتنقل.`,
      e2026: (d) => `${d.period}. ${d.oeuvres.length} أعمال استشرافية. خذ وقتك.`,
      e2036: (d) => `رسالة من المستقبل… ${d.period}. ${d.oeuvres.length} إنجازات لم تحدث بعد بالنسبة لك.`,
    },
    oeuvre: (d) => `«${d.title}»، ${d.year}. Enter لفتح البطاقة.`,
    souvenir: (n, total) => `بدأت أتذكر! الذاكرة: ${n}${total ? `/${total}` : ''}.`,
    memoirePleine: 'عادت إليّ ذاكرتي كلها. شكرًا، لقد أنقذت المتحف!',
    juste: (d) => `أحسنت، إجابة صحيحة!${d.credits != null ? ` الرصيد: ${d.credits}.` : ''}`,
    faux: 'ليس تمامًا. الإجابة في بطاقات هذه القاعة: أعد قراءتها.',
    passe: 'لا بأس، سنعود إليه لاحقًا.',
    fin: (d) => `انتهت كل الأسئلة: ${d.justes}/${d.total}. أُنقذت الذاكرة، شكرًا!`,
    inactif: 'هل ما زلت هنا؟ Tab للعمل التالي، Enter لفتح البطاقة، Escape لإغلاقها.',
    clippy: 'يبدو أنك تزور متحفًا! هل تريد مساعدة؟ والآن؟ والآن؟',
    aide: 'Tab: العمل التالي. Enter: فتح البطاقة. Escape: إغلاق. الرابط في الأعلى يعيدك إلى البهو. Alt+M: إخفائي أو استدعائي.',
    fermer: 'أغلق الفقاعة', memoire: 'ذاكرة منيمو',
    reglages: 'إعدادات منيمو', bavardage: 'كثرة الكلام', niveaux: ['هادئ', 'عادي', 'ثرثار'],
    muet: 'إسكات منيمو', modeClippy: 'وضع «كليبي» (ملحّ، للمقارنة)', epoques: 'أزياء العصور',
    reduire: 'إخفاء منيمو', rappeler: 'استدعاء منيمو',
  },
};

// ---- Réglages, mémorisés (le guide vocal les lit aussi : clé 'mascotte') ----
const KEY = 'mascotte';
let reglages = { bavard: 1, muet: false, reduit: false, clippy: false, epoques: true };
try { reglages = { ...reglages, ...JSON.parse(localStorage.getItem(KEY)) }; } catch { /* réglages abîmés : défauts */ }
function save() {
  localStorage.setItem(KEY, JSON.stringify(reglages));
  window.dispatchEvent(new CustomEvent('mascotte:reglages', { detail: { ...reglages } }));
}
let lang = T[localStorage.getItem('langue')] ? localStorage.getItem('langue') : 'fr';
const t = () => T[lang];

// ---- Mémoire : les fiches lues ----
let lues = new Set();
try { lues = new Set(JSON.parse(localStorage.getItem('mnemo-memoire')) || []); } catch { /* vide */ }
function totalOeuvres() {
  try { return window.musee.salles().reduce((n, s) => n + window.musee.oeuvres(s.id).length, 0); } catch { return 0; }
}

// ---- Interface ----
const root = document.createElement('aside');
root.className = 'mnemo';
// La place du guide vocal (équipe B) est dans Mnémo : une seule mascotte à l'écran.
const guideSlot = document.getElementById('guide-root') || Object.assign(document.createElement('div'), { id: 'guide-root' });
guideSlot.classList.add('mnemo-guide');
document.body.append(root);

let era = '';
const $ = (s) => root.querySelector(s);

function render() {
  const x = t();
  root.lang = lang;
  root.dir = lang === 'ar' ? 'rtl' : 'ltr';
  root.setAttribute('aria-label', x.nom);
  const total = totalOeuvres();
  root.innerHTML = `
    <p class="mnemo-live" role="status" aria-live="polite"></p>
    <div class="mnemo-bulle" hidden>
      <p class="mnemo-texte"></p>
      <button type="button" class="mnemo-fermer" aria-label="${x.fermer}">×</button>
    </div>
    <details class="mnemo-reglages">
      <summary>${x.reglages}</summary>
      <label>${x.bavardage}
        <input type="range" min="0" max="2" step="1" value="${reglages.bavard}" aria-valuetext="${x.niveaux[reglages.bavard]}">
      </label>
      <output>${x.niveaux[reglages.bavard]}</output>
      <label><input type="checkbox" name="muet" ${reglages.muet ? 'checked' : ''}> ${x.muet}</label>
      <label><input type="checkbox" name="epoques" ${reglages.epoques ? 'checked' : ''}> ${x.epoques}</label>
      <label><input type="checkbox" name="clippy" ${reglages.clippy ? 'checked' : ''}> ${x.modeClippy}</label>
      <button type="button" class="mnemo-reduire">${x.reduire}</button>
    </details>
    <div class="mnemo-corps">
      <label class="mnemo-memoire">${x.memoire}
        <progress max="${total || 1}" value="${Math.min(lues.size, total || 1)}">${lues.size}</progress>
      </label>
      <button type="button" class="mnemo-hibou" aria-expanded="false" title="${x.rappeler} (Alt+M)">
        <img src="" alt="" width="96" height="96"><span class="mnemo-sr">${x.rappeler}</span>
      </button>
    </div>`;
  $('.mnemo-bulle').after(guideSlot);
  root.classList.toggle('reduit', reglages.reduit);
  root.classList.toggle('clippy', reglages.clippy);
  setEra(era);
  pose('repos');
  $('.mnemo-hibou').onclick = () => ($('.mnemo-bulle').hidden || reglages.reduit ? (setReduit(false), say(x.aide, 'parle', 0, true)) : hide());
  $('.mnemo-fermer').onclick = hide;
  $('.mnemo-reduire').onclick = () => setReduit(true);
  $('input[type=range]').oninput = (e) => {
    reglages.bavard = Number(e.target.value); save();
    e.target.setAttribute('aria-valuetext', x.niveaux[reglages.bavard]);
    $('output').textContent = x.niveaux[reglages.bavard];
    resetIdle();
  };
  $('input[name=muet]').onchange = (e) => { reglages.muet = e.target.checked; save(); if (reglages.muet) hide(); };
  $('input[name=epoques]').onchange = (e) => { reglages.epoques = e.target.checked; save(); setEra(era); };
  $('input[name=clippy]').onchange = (e) => { reglages.clippy = e.target.checked; save(); root.classList.toggle('clippy', reglages.clippy); resetIdle(); };
}

// En 2006, Mnémo est en pixels : on réduit l'image à 24 px sur un canvas, le CSS l'agrandit sans lisser.
const pixels = {};
function pixelise(src) {
  return (pixels[src] ??= new Promise((ok) => {
    const img = new Image();
    img.onload = () => {
      const c = Object.assign(document.createElement('canvas'), { width: 24, height: 24 });
      c.getContext('2d').drawImage(img, 0, 0, 24, 24);
      ok(c.toDataURL());
    };
    img.onerror = () => ok(src);
    img.src = src;
  }));
}
let poseActuelle = 'repos';
async function pose(p) {
  poseActuelle = p;
  const src = era === 'e2006' && reglages.epoques ? await pixelise(POSES[p]) : POSES[p];
  if (poseActuelle === p) $('.mnemo-hibou img').src = src;
}
function setEra(e) {
  era = e;
  for (const k of Object.values(ERA)) root.classList.toggle(k, reglages.epoques && k === e);
  pose(poseActuelle);
}

let hideTimer;
function hide() {
  $('.mnemo-bulle').hidden = true;
  $('.mnemo-hibou').setAttribute('aria-expanded', 'false');
  pose('repos');
}
function setReduit(v) {
  reglages.reduit = v; save();
  root.classList.toggle('reduit', v);
  if (v) { hide(); $('.mnemo-reglages').open = false; $('.mnemo-hibou').focus(); }
}

// Niveau : 0 = important (même en « discrète »), 1 = normal, 2 = bavard. force = réponse à une demande du visiteur.
function say(text, p = 'parle', niveau = 1, force = false) {
  const bavard = reglages.clippy ? 2 : reglages.bavard;
  if (!force && (reglages.muet || reglages.reduit || niveau > bavard)) return;
  $('.mnemo-texte').textContent = text;
  $('.mnemo-live').textContent = text; // lu par les lecteurs d'écran, sans voler le focus
  pose(p);
  $('.mnemo-bulle').hidden = false;
  $('.mnemo-hibou').setAttribute('aria-expanded', 'true');
  clearTimeout(hideTimer);
  // En mode Clippy la bulle ne part jamais ; sinon elle se retire, sauf si le visiteur y est ou si le guide parle.
  if (!reglages.clippy) hideTimer = setTimeout(() => !root.contains(document.activeElement) && !guideParle && hide(), 9000);
}

// ---- Inactivité ----
let idleTimer;
function resetIdle() {
  clearTimeout(idleTimer);
  const delai = reglages.clippy ? 12_000 : [0, 90_000, 45_000][reglages.bavard];
  if (delai) idleTimer = setTimeout(() => {
    say(reglages.clippy ? t().clippy : t().inactif, reglages.clippy ? 'montre' : 'reflechit', 2);
    if (reglages.clippy) resetIdle();
  }, delai);
}
for (const ev of ['pointerdown', 'keydown', 'wheel']) window.addEventListener(ev, resetIdle, { passive: true });

window.addEventListener('keydown', (e) => {
  if (e.altKey && e.code === 'KeyM') { e.preventDefault(); setReduit(!reglages.reduit); if (!reglages.reduit) $('.mnemo-hibou').focus(); }
  if (e.key === 'Escape' && root.contains(document.activeElement) && !$('.mnemo-bulle').hidden) { hide(); $('.mnemo-hibou').focus(); }
});

// ---- Le guide vocal (équipe B) prête sa voix, Mnémo prête son corps ----
// window.dispatchEvent(new CustomEvent('guide:etat', { detail: { etat: 'parle'|'ecoute'|'reflechit'|'repos', texte } }))
let guideParle = false;
const guideActif = () => !!window.museeGuide; // le guide présente les salles et pose les questions : Mnémo ne double pas
window.addEventListener('guide:etat', ({ detail: d = {} }) => {
  guideParle = d.etat === 'parle';
  const p = { parle: 'parle', ecoute: 'montre', reflechit: 'reflechit' }[d.etat] || 'repos';
  if (d.texte) say(d.texte, p, 0, true); // sous-titre : le visiteur a lancé la conversation
  else pose(p);
});

// ---- Ce que le musée nous dit ----
window.mascotte = {
  langue({ lang: l }) { if (T[l]) { lang = l; render(); } },
  salle(d) {
    setEra(ERA[d.room] || '');
    if (guideActif()) return;
    if (d.room === 'hall') say(t().hall, 'montre', 1);
    else if (ERA[d.room]) say(t().eras[ERA[d.room]](d), 'montre', 1);
    else say(t().temporaire(d), 'montre', 1);
  },
  oeuvre(d) { if (!guideActif()) say(t().oeuvre(d), 'montre', 2); },
  fiche(d) {
    if (!d.ouverte) return;
    const id = d.oeuvre ?? d.id;
    if (lues.has(id)) return;
    lues.add(id);
    localStorage.setItem('mnemo-memoire', JSON.stringify([...lues]));
    const total = totalOeuvres();
    const bar = $('.mnemo-memoire progress');
    bar.max = total || 1; bar.value = Math.min(lues.size, total || 1); bar.textContent = lues.size;
    if (total && lues.size >= total) say(t().memoirePleine, 'content', 0);
    else say(t().souvenir(lues.size, total), 'content', 1);
  },
  question() { pose('reflechit'); }, // la question est dans une fenêtre du musée : Mnémo écoute, il ne parle pas par-dessus
  reponse(d) {
    if (guideActif()) return pose(d.juste ? 'content' : 'reflechit');
    // Une fenêtre modale cache le reste de la page : Mnémo parle quand elle se ferme.
    const modale = document.querySelector('dialog[open]');
    if (modale) return modale.addEventListener('close', () => window.mascotte.reponse(d), { once: true });
    if (d.passe) say(t().passe, 'repos', 1);
    else if (d.juste) say(t().juste(d), 'content', 1);
    else say(t().faux, 'reflechit', 0); // une erreur aide toujours, même en « discrète »
  },
  dire(d) { say(d.texte, 'reflechit', 0, true); }, // le musée a un message pour le visiteur (salle fermée…)
  fin(d) {
    const modale = document.querySelector('dialog[open]');
    if (modale) return modale.addEventListener('close', () => window.mascotte.fin(d), { once: true });
    say(t().fin(d), 'content', 0);
  },
};

render();
resetIdle();
if (!sessionStorage.getItem('mnemo-salue')) {
  sessionStorage.setItem('mnemo-salue', '1');
  say(t().bonjour, 'parle', 1);
}
