# Faire revenir une mascotte d'antan (CESI Arras)

Équipe : C (Ali, Chaima, Bochra) · branche `defi/mascotte`

Une mascotte d'interface **originale** (pas de Clippy, Navi ni autre personnage sous droits) intégrée au musée, qui connaît le contexte, aide pour de vrai et sait se taire. L'IA est facultative : une mécanique contextuelle côté interface suffit.

## Les 5 exigences du socle

1. **Intégration cohérente et originale** : visuel, ton et micro-interactions propres à l'équipe, liés au musée 2006 → 2046.
2. **Réactivité au contexte, 3 situations minimum** : par ex. arrivée dans une salle, erreur ou blocage, réussite d'une action, inactivité prolongée.
3. **Aide réellement utile** : au moins une intervention avec un gain concret (raccourci clavier, explication ciblée, prévention d'erreur, guidage).
4. **Contrôle laissé à l'utilisateur** : réduire, faire taire, régler la fréquence (curseur « discrète ↔ bavarde »), choix mémorisé dans `localStorage`. Bonus : un « mode Clippy » insistant activable pour comparer.
5. **Accessibilité** : utilisable au clavier, compréhensible sans le son, `prefers-reduced-motion` respecté.

## Intégration

La mascotte vit sur **tout le musée** (pas seulement derrière une porte) : le code reste dans `defis/mascotte/`, et le musée l'importe avec une seule ligne. Cette ligne touche la racine : prévenir Farouk avant de l'ajouter.

Lot : carte cadeau de 150 € pour l'équipe lauréate. Voir le README racine pour les règles.

## Mnémo (fait)

- `mascotte.js`, `mascotte.css` : Mnémo, chargé sur tout le musée par une ligne de `src/main.js`. Démo seule : `/defis/mascotte/`.
- **Costumes d'époque** : pixels + bulle « Web 2.0 » (salle 1), design plat (salle 2), verre dépoli (salle 3), hologramme (salle 4). Désactivable (« Costumes d'époque »).
- **Mémoire** : chaque fiche ouverte lui rend un souvenir (barre « Mémoire de Mnémo », `localStorage` `mnemo-memoire`).
- **Réagit à** : arrivée en salle, fiche ouverte, quiz (question, juste, faux, passé, fin), inactivité.
- **Aide utile** : raccourcis clavier au bon moment, où trouver la réponse après une erreur. **Il ne déplace jamais la visite.**
- **Contrôle** : réduire (Alt+M), faire taire, curseur discrète ↔ bavarde, mode Clippy ; tout dans `localStorage` `mascotte`.
- **Accessible** : clavier, `aria-live`, tout est écrit (rien ne dépend du son), `prefers-reduced-motion` respecté, fr / en / ar.

## Contrat avec le guide vocal (équipe B)

Une seule mascotte à l'écran : **Mnémo prête son corps, le guide prête sa voix.**

- **La place du guide** : Mnémo déplace `#guide-root` dans sa bulle. Le guide y monte son panneau (micro, champ texte) comme prévu.
- **Le guide → Mnémo** : `window.dispatchEvent(new CustomEvent('guide:etat', { detail: { etat, texte } }))`
  avec `etat` = `'parle' | 'ecoute' | 'reflechit' | 'repos'` et `texte` = le sous-titre (facultatif). Mnémo change de pose et affiche le sous-titre.
- **Mnémo → le guide** : réglages dans `localStorage.mascotte` = `{ bavard: 0|1|2, muet, clippy, reduit, epoques }`, et l'événement `mascotte:reglages` à chaque changement. Le guide respecte `muet` et `bavard` pour ses présentations spontanées.
- **Quand `window.museeGuide` existe**, Mnémo ne dit plus lui-même l'intro des salles ni le quiz (le guide le fait) : il garde les poses, les costumes et la mémoire.
