import { sha256, caesar, HASHES } from './escape.js';

const $ = (id) => document.getElementById(id);
const KEY = 'cyber-escape-solved';
const solved = new Set(JSON.parse(localStorage.getItem(KEY) || '[]'));
let drawVault = null; // 3D door, if WebGL works

function showLocks() {
  for (const li of document.querySelectorAll('[data-lock]')) {
    const open = solved.has(li.dataset.lock);
    li.classList.toggle('open', open);
    li.querySelector('strong').textContent = open ? 'ouverte' : 'fermée';
  }
  $('vault-open').hidden = solved.size < 3;
  drawVault?.(['crypto', 'forensics', 'web'], solved);
}

// Bonus 3D door, loaded apart: if three.js or WebGL fails, the puzzles still work.
import('./vault3d.js')
  .then(({ createVault }) => {
    drawVault = createVault($('vault-3d'));
    $('vault-3d').hidden = false;
    showLocks();
  })
  .catch((err) => console.warn('Porte 3D indisponible :', err));

// Puzzle 1: the Caesar wheel decodes live
$('shift').addEventListener('input', (e) => {
  $('shift-value').textContent = e.target.value;
  $('decoded').textContent = caesar($('cipher').textContent, +e.target.value);
});

// Puzzle 3: show the real HTML of the old form, comment and hidden field included
$('show-source').addEventListener('click', (e) => {
  const open = e.target.getAttribute('aria-expanded') !== 'true';
  e.target.setAttribute('aria-expanded', open);
  e.target.textContent = open ? 'Masquer le code source du formulaire' : 'Afficher le code source du formulaire';
  $('source').textContent = $('old-form').outerHTML.replace(/\n {6}/g, '\n');
  $('source').hidden = !open;
});
$('b64-in').addEventListener('input', (e) => {
  try { $('b64-out').textContent = atob(e.target.value.trim()); } catch { $('b64-out').textContent = 'Ce texte n\'est pas du base64 valide.'; }
});

// Answer forms: compare hashes, never plain answers
for (const form of document.querySelectorAll('form[data-puzzle]')) {
  const id = form.dataset.puzzle;
  const input = form.elements.answer;
  const feedback = form.querySelector('.feedback');
  if (solved.has(id)) markSolved(form);
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!input.value.trim()) {
      input.setAttribute('aria-invalid', 'true');
      feedback.textContent = 'Écrivez une réponse avant d\'essayer.';
      return input.focus();
    }
    if ((await sha256(input.value)) !== HASHES[id]) {
      input.setAttribute('aria-invalid', 'true');
      feedback.textContent = `« ${input.value.trim()} » n'ouvre pas la serrure. Relisez l'énigme ou ouvrez un indice.`;
      return input.focus();
    }
    solved.add(id);
    localStorage.setItem(KEY, JSON.stringify([...solved]));
    markSolved(form);
    feedback.textContent = `Bravo, la serrure s'ouvre ! ${solved.size} sur 3.`;
    showLocks();
    // the button just got disabled: keep focus somewhere useful
    solved.size === 3 ? $('open-title').focus() : input.focus();
  });
}

function markSolved(form) {
  const input = form.elements.answer;
  input.removeAttribute('aria-invalid');
  input.readOnly = true;
  form.querySelector('button').disabled = true;
  form.classList.add('solved');
  form.querySelector('.feedback').textContent ||= 'Serrure ouverte.';
}

$('reset').addEventListener('click', () => {
  localStorage.removeItem(KEY);
  location.reload();
});

showLocks();
