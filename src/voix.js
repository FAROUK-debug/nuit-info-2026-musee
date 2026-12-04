// Mnémo's recorded voice: one mp3 per line (tools/voix.py), its exact words in content/voix.json.
// One voice at a time; the visitor can mute it (kept in localStorage). The words are always shown,
// so nothing depends on hearing.
import lignes from '../content/voix.json';

const audio = new Audio();
audio.preload = 'auto';
let muted = (() => { try { return localStorage.getItem('voix') === 'off'; } catch { return false; } })();
let listeners = [];
let current = null;

export const texte = (key) => lignes[key] || '';
export const existe = (key) => key in lignes;
export const estMuet = () => muted;

export function setMuet(m) {
  muted = m;
  try { localStorage.setItem('voix', m ? 'off' : 'on'); } catch { /* not kept */ }
  if (m) audio.pause();
  emit();
}

// Plays a line; resolves when it ends (or at once if muted, missing, or blocked by the browser)
export function dire(key) {
  current = key;
  emit();
  if (muted || !existe(key)) return Promise.resolve(false);
  audio.src = `${import.meta.env.BASE_URL}assets/voix/${key}.mp3`;
  return new Promise((done) => {
    const end = () => { audio.onended = audio.onerror = null; done(true); emit(); };
    audio.onended = end;
    audio.onerror = () => end();
    audio.play().catch(() => done(false)); // autoplay refused before the first tap: the words stay on screen
  });
}

export function pause() { audio.pause(); emit(); }
export function reprendre() { if (!muted) audio.play().catch(() => {}); emit(); }
export function etat() {
  return { key: current, playing: !audio.paused && !audio.ended, t: audio.currentTime || 0, d: audio.duration || 0 };
}
export function ecouter(fn) { listeners.push(fn); return () => (listeners = listeners.filter((f) => f !== fn)); }
function emit() { listeners.forEach((f) => f(etat())); }
audio.addEventListener('timeupdate', emit);
audio.addEventListener('play', emit);
audio.addEventListener('pause', emit);
