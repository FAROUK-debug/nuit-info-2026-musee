// Bridge to the mascot (défi « Mascotte d'antan », équipe C). The museum works without it.
//
// The mascot module defines window.mascotte with any of these methods; the museum calls them:
//   langue({ lang })                         'fr' | 'en' | 'ar', chosen on the entry screen (also in localStorage 'langue')
//   salle({ room, title, period, mode, oeuvres })   the visitor enters a room ('hall' included); oeuvres = exhibit titles
//   oeuvre({ id, title, year, short, ouverte })     an exhibit gets focus (ouverte: false) or its card opens (ouverte: true)
//   question({ room, question, choices })    the room quiz opens
//   reponse({ room, juste, passe, credits }) the visitor answered (juste: true/false) or skipped (passe: true)
//   fin({ justes, total, credits })          every room quiz is done
// Methods may be missing or throw: the museum never waits for them and never breaks because of them.
export function mascotte(action, detail) {
  try {
    window.mascotte?.[action]?.(detail);
  } catch (err) {
    console.warn('Mascotte :', err);
  }
}
