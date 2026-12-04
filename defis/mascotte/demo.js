// Page démo : imite le musée (mêmes appels window.mascotte que src/main.js) et le guide vocal de l'équipe B.
import data from '../../content/exhibits.json';
import './mascotte.js';

const $ = (id) => document.getElementById(id);
const m = (action, detail) => window.mascotte[action](detail);
const log = (txt) => { $('journal').textContent = txt; };

let salle = data.rooms.find((r) => r.id === 'hall');
let i = -1;
const oeuvres = (id = salle.id) => data.exhibits.filter((e) => e.room === id);
const pick = (e) => ({ oeuvre: e.id, id: e.id, title: e.title, year: e.year, short: e.short });

// Faux window.musee en lecture seule, comme le demande l'équipe B
window.musee = {
  etat: () => ({ mode: 'texte', salle: salle.id, oeuvre: oeuvres()[i]?.id ?? null, ficheOuverte: false }),
  salles: () => data.rooms.map(({ id, title, period, intro }) => ({ id, title, period, intro })),
  oeuvres: (id) => oeuvres(id),
};

$('salles').replaceChildren(...data.rooms.map((r) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = r.id === 'hall' ? 'Le hall' : r.period;
  b.onclick = () => {
    salle = r; i = -1; log(`Salle : ${r.title}`);
    m('salle', { salle: r.id, room: r.id, title: r.title, period: r.period, mode: 'texte', oeuvres: oeuvres().map((e) => e.title) });
  };
  return b;
}));
$('langue').value = localStorage.getItem('langue') || 'fr';
$('langue').onchange = (e) => { localStorage.setItem('langue', e.target.value); m('langue', { lang: e.target.value }); };
$('oeuvre').onclick = () => {
  const list = oeuvres();
  if (!list.length) return log('Pas d’œuvre dans cette salle : entrez dans une salle.');
  i = (i + 1) % list.length;
  log(`Tab → ${list[i].title}`); m('oeuvre', pick(list[i]));
};
$('fiche').onclick = () => {
  const e = oeuvres()[Math.max(i, 0)];
  if (!e) return log('Entrez d’abord dans une salle.');
  log(`Fiche ouverte : ${e.title}`); m('fiche', { ...pick(e), ouverte: true });
};
$('oubli').onclick = () => { localStorage.removeItem('mnemo-memoire'); sessionStorage.removeItem('mnemo-salue'); location.reload(); };
$('question').onclick = () => m('question', { room: salle.id, question: 'En quelle année ?', choices: ['2012', '2022'] });
$('juste').onclick = () => m('reponse', { room: salle.id, juste: true, passe: false, credits: 5 });
$('faux').onclick = () => m('reponse', { room: salle.id, juste: false, passe: false, credits: 4 });
$('passe').onclick = () => m('reponse', { room: salle.id, juste: false, passe: true, credits: 3 });
$('fin').onclick = () => m('fin', { justes: 3, total: 4, credits: 7 });

// Faux guide vocal (équipe B) : il envoie guide:etat, Mnémo bouge le bec et affiche le sous-titre
const guide = (etat, texte) => window.dispatchEvent(new CustomEvent('guide:etat', { detail: { etat, texte } }));
$('g-ecoute').onclick = () => guide('ecoute', '🎙️ Je vous écoute…');
$('g-parle').onclick = () => guide('parle', 'CRISPR-Cas9, ce sont des ciseaux pour l’ADN, présentés en 2012 par Emmanuelle Charpentier et Jennifer Doudna.');
$('g-repos').onclick = () => guide('repos');
