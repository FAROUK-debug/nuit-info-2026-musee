# Démo jury — « Faire revenir une mascotte d'antan » (≈ 4 minutes)

Présentée par Ali. Avant : ouvrir le musée, choisir **Visite accessible** (ou 3D), ouvrir les **Réglages de Mnémo** et vérifier « Normale ». Pour repartir de zéro : bouton « Tout oublier » sur `/defis/mascotte/`.

## 1. Mnémo, une mascotte qui voyage dans le temps (1 min) — l'effet waouh

Entrer en **Salle 1 (2006–2015)** : Mnémo devient un hibou **en pixels**, bulle brillante « Web 2.0 », il parle comme en 2006 (« Salut !! 😀 … lol »).
Puis **Salle 2** : design plat, notification (« Nouvelle salle débloquée 🔥 #science »). **Salle 3** : verre dépoli, calme. **Salle 4** : **hologramme** bleu (« Transmission du futur… »).

Phrase pour le jury : *« Mnémo est une mascotte d'antan qui revient : il porte le costume des interfaces de chaque époque. La mascotte elle-même devient une pièce du musée. »*

## 2. Il aide pour de vrai (1 min)

- Ouvrir une fiche : « Ça me revient ! Mémoire : 1/35 ». Notre histoire : Mnémo perd la mémoire, chaque fiche lue lui en rend un morceau (barre « Mémoire de Mnémo »).
- Changer de salle : le quiz du musée s'ouvre. Répondre **faux** exprès : à la fermeture, Mnémo dit où trouver la réponse (« elle est dans les fiches de cette salle »). Il parle **après** la fenêtre, jamais par-dessus.
- Ne plus toucher à rien : il rappelle les raccourcis (Tab, Entrée, Échap).

## 3. Il sait se taire (1 min)

Dans **Réglages de Mnémo** : curseur **Discrète ↔ Bavarde**, **Faire taire**, **Réduire** (ou Alt+M). Recharger la page : les choix sont gardés.
Puis cocher **Mode « Clippy »** : il sautille, ne lâche plus sa bulle et relance toutes les 12 s (« Il semble que vous visitiez un musée ! »). Décocher : *« Voilà pourquoi on l'a fait discret par défaut. »*

## 4. Ouvert à tous (1 min)

- Tout au **clavier** : Tab jusqu'à Mnémo, Entrée = aide, Échap ferme la bulle, Alt+M.
- **Sans le son** : tout est écrit, et lu par les lecteurs d'écran (`aria-live`).
- `prefers-reduced-motion` : plus d'animation (ni sautillement, ni scintillement de l'hologramme).
- Langue : français, anglais, **arabe** (Mnémo passe à gauche, de droite à gauche).
- Bonus : la voix de l'équipe B passe par Mnémo (sous-titres dans sa bulle, une seule mascotte à l'écran).

## Si ça plante

Plan B : `/defis/mascotte/`, la page démo. Chaque bouton imite le musée (salles, fiches, quiz, voix) : tout se montre sans dépendre du reste.
