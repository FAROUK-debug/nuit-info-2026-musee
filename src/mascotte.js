// Bridge to the mascot and the voice guide (équipes B et C). The museum works without them.
//
// Every action is sent two ways: window.mascotte.<action>(detail) if the mascot module defines it,
// and a window event 'musee:<action>' with the same detail (window.addEventListener('musee:salle', …)).
//   langue({ lang })                                 'fr' | 'en' | 'ar', chosen on the entry screen (also in localStorage 'langue')
//   salle({ salle, room, title, period, mode, oeuvres })   the visitor enters a room ('hall' included); oeuvres = exhibit titles
//   oeuvre({ oeuvre, id, title, year, short })       an exhibit gets focus (by a visitor or by window.musee)
//   fiche({ oeuvre, id, title, year, short, ouverte })    an exhibit card opens (ouverte: true) or closes (false)
//   question({ room, question, choices })            the room quiz opens
//   reponse({ room, juste, passe, credits })         the visitor answered (juste: true/false) or skipped (passe: true)
//   fin({ justes, total, credits })                  every room quiz is done
//   dire({ texte })                                  the museum has a message for the visitor (a locked room…)
// Methods may be missing or throw: the museum never waits for them and never breaks because of them.
export function mascotte(action, detail) {
  try {
    window.mascotte?.[action]?.(detail);
  } catch (err) {
    console.warn('Mascotte :', err);
  }
  window.dispatchEvent(new CustomEvent(`musee:${action}`, { detail }));
}
