// Room quiz: leaving a room for another one asks one question about the room just visited.
// Never blocks: a wrong answer still lets you continue, "Passer" costs 1 credit, and with 0 credits
// it becomes "Voir la réponse". Escape cancels and keeps you where you were.
import quiz from '../content/quiz.json';
import { mascotte } from './mascotte.js';
import { dire, pause } from './voix.js';

const $ = (id) => document.getElementById(id);
const KEY = 'quiz';
const START_CREDITS = 4;
const fresh = () => ({ credits: START_CREDITS, done: {}, last: null });
let state = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || fresh(); } catch { return fresh(); } })();
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* progress just isn't kept */ } };

// The visit is complete once the 4 era rooms are answered: the temporary exhibition is shown inside
// the hall in the 360° visit, so its question is a bonus there, never a condition to finish.
const rooms = Object.keys(quiz).filter((r) => r !== 'temporaire');
export const score = () => ({
  credits: state.credits,
  faites: rooms.filter((r) => state.done[r]).length,
  justes: rooms.filter((r) => state.done[r] === 'juste').length,
  total: rooms.length,
});

export function visited(room) {
  if (room === 'hall' || !quiz[room]) return;
  state.last = room;
  save();
}

// The room the visitor owes a question about before entering `room`, or null.
export function owed(room) {
  const l = state.last;
  return room !== 'hall' && l && l !== room && !state.done[l] ? l : null;
}

// Opens the question; resolves true to go on, false if the visitor cancelled (Escape).
export function ask(roomId, roomTitle) {
  const qi = Math.floor(Math.random() * quiz[roomId].length);
  const q = quiz[roomId][qi];
  const owl = (pose) => ($('quiz-owl').src = `${import.meta.env.BASE_URL}assets/mascotte/${pose}.webp`);
  // Mnémo reads the question (recorded: tools/voix.py), then says how it went
  const lire = () => { owl('parle'); dire(`q-${roomId}-${qi}`).then(() => owl('reflechit')); };
  $('quiz-replay').onclick = lire;
  const dlg = $('quiz'), form = $('quiz-form'), fb = $('quiz-feedback');
  $('quiz-kicker').textContent = `Pour quitter : ${roomTitle}`;
  $('quiz-title').textContent = 'La question de Mnémo';
  $('quiz-q').textContent = q.question;
  $('quiz-choices').innerHTML = q.choices.map((c, i) =>
    `<label><input type="radio" name="choix" value="${i}"> <span></span></label>`).join('');
  $('quiz-choices').querySelectorAll('span').forEach((s, i) => (s.textContent = q.choices[i]));
  fb.textContent = '';
  let go = false;
  const ui = (answered) => {
    form.querySelectorAll('input').forEach((i) => (i.disabled = answered));
    $('quiz-ok').hidden = $('quiz-skip').hidden = answered;
    $('quiz-next').hidden = !answered;
    $('quiz-skip').textContent = state.credits > 0 ? `Passer (1 crédit sur ${state.credits})` : 'Voir la réponse';
    $('quiz-credits').textContent = `Crédits pour passer : ${state.credits}`;
  };
  const say = (msg) => { fb.textContent = ''; setTimeout(() => (fb.textContent = msg), 50); };
  const finish = (result, juste) => {
    const wasDone = score().faites === score().total;
    state.done[roomId] = result;
    save();
    mascotte('reponse', { room: roomId, juste, passe: result === 'passe', credits: state.credits });
    const s = score();
    if (s.faites === s.total && !wasDone) mascotte('fin', { justes: s.justes, total: s.total, credits: s.credits });
  };
  const reveal = (prefix) => {
    ui(true);
    say(`${prefix} ${q.explanation}`);
    $('quiz-next').focus();
  };
  ui(false);

  return new Promise((resolve) => {
    form.onsubmit = (e) => {
      e.preventDefault();
      const pick = form.elements.choix.value;
      if (pick === '') { say('Choisissez une réponse, ou passez la question.'); return form.querySelector('input').focus(); }
      const juste = +pick === q.answer;
      if (juste) state.credits++; // a right answer earns a credit (the voice says so)
      finish(juste ? 'juste' : 'faux', juste);
      owl(juste ? 'content' : 'montre');
      dire(juste ? 'bonne-reponse' : 'mauvaise-reponse').then((ok) => { if (ok && !juste && dlg.open) dire(`r-${roomId}-${qi}`); });
      reveal(juste ? 'Bonne réponse !' : `Pas tout à fait : la bonne réponse était « ${q.choices[q.answer]} ».`);
    };
    $('quiz-skip').onclick = () => {
      if (state.credits > 0) {
        state.credits--;
        dire('credit');
        finish('passe', false);
        go = true;
        return dlg.close();
      }
      finish('passe', false);
      reveal(`La bonne réponse était « ${q.choices[q.answer]} ».`);
    };
    $('quiz-next').onclick = () => { go = true; dlg.close(); };
    dlg.onclose = () => { pause(); resolve(go); };
    dlg.showModal();
    form.querySelector('input').focus();
    lire();
    mascotte('question', { room: roomId, question: q.question, choices: q.choices });
  });
}
