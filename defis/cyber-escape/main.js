import { sha256, caesar, HASHES } from './escape.js';

const $ = (id) => document.getElementById(id);
const KEY = 'cyber-escape-solved';
let saved = [];
try { saved = JSON.parse(localStorage.getItem(KEY)) || []; } catch {} // private mode or blocked storage: start fresh
const solved = new Set(saved);
const save = () => { try { localStorage.setItem(KEY, JSON.stringify([...solved])); } catch {} };

// Empty, then refill next tick: screen readers re-announce the same message given twice.
function say(el, msg) {
  el.textContent = '';
  setTimeout(() => (el.textContent = msg), 50);
}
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
      say(feedback, 'Écrivez une réponse avant d\'essayer.');
      return input.focus();
    }
    let hash;
    try { hash = await sha256(input.value); } catch { // crypto.subtle only exists on HTTPS or localhost
      return say(feedback, 'Vérification indisponible sur cette connexion (HTTPS requis).');
    }
    if (hash !== HASHES[id]) {
      input.setAttribute('aria-invalid', 'true');
      say(feedback, `« ${input.value.trim()} » n'ouvre pas la serrure. Relisez l'énigme ou ouvrez un indice.`);
      return input.focus();
    }
    solved.add(id);
    save();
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
  try { localStorage.removeItem(KEY); } catch {}
  location.reload();
});

const integrationFrame = $('integration-frame');
const integrationLauncher = $('launch-integration');
const integrationPlayer = $('integration-player');
const closeIntegration = () => {
  integrationFrame.src = 'about:blank';
  integrationPlayer.hidden = true;
  integrationLauncher.setAttribute('aria-expanded', 'false');
  integrationLauncher.focus();
};

integrationLauncher.addEventListener('click', () => {
  integrationPlayer.hidden = false;
  integrationLauncher.setAttribute('aria-expanded', 'true');
  integrationFrame.src = integrationFrame.dataset.src;
  integrationFrame.focus();
});
$('close-integration').addEventListener('click', closeIntegration);
window.addEventListener('message', (event) => {
  if (
    event.origin === location.origin &&
    event.source === integrationFrame.contentWindow &&
    event.data?.type === 'cyber-escape:exit'
  ) closeIntegration();
});

showLocks();
