# Cyber Escape Challenge (Aman Technologies / SupNum)

Équipe : C (Ali, Chaima, Bochra)

**La chambre forte de 2046.** Cette nuit, un intrus a effacé une œuvre de l'archive du musée. La chambre forte qui garde la mémoire commune est verrouillée par trois serrures : le visiteur résout trois énigmes cyber pour l'ouvrir. On y entre par la porte « Cyber Escape Challenge » du hall (visite 3D et visite accessible).

| Énigme | Catégorie cyber | Lien avec le musée | Ce qu'on apprend |
|---|---|---|---|
| 1. Le message de la fiche CRISPR | Cryptographie (chiffre de César) | œuvre « CRISPR-Cas9 », salle 1 | un César se casse en 26 essais |
| 2. Le journal de la nuit de l'attaque | Forensics (analyse de journal) | œuvre « James Webb » effacée, salle 2 | repérer une force brute dans des logs |
| 3. Le vieux formulaire de l'archive | Sécurité web (champ caché + base64) | l'archive de « La mémoire commune », salle 4 | un champ caché n'est pas secret, le base64 n'est pas du chiffrement |

## Ce que demande le défi, et où c'est

- Section « Cyber Escape Challenge » dans l'application : porte du hall → `defis/cyber-escape/` (pas une appli à part).
- Mission courte, 3 énigmes : `index.html` (textes et énigmes, en HTML simple).
- Le joueur soumet ses réponses et sait s'il a réussi : message sous chaque champ, serrures qui s'ouvrent, chambre forte ouverte à 3/3.
- Lien avec le musée : les énigmes parlent des œuvres de `content/exhibits.json`.
- Bonus 3D : porte de coffre en Three.js (`vault3d.js`), un voyant s'allume par serrure, la porte s'ouvre à la fin.
- Variante intégrée : le bouton « Lancer le mode infiltration » ouvre le jeu v2 dans une iframe isolée (`integration/`). Le parcours d'origine reste disponible.

## Fichiers

| Fichier | Rôle | Qui peut le modifier |
|---|---|---|
| `index.html` | histoire, énigmes, indices | Bochra (textes), Chaima |
| `escape.css` | style de la page | Chaima |
| `main.js` | vérifie les réponses, serrures, roue de César, décodeur | Ali |
| `escape.js` | normalisation, SHA-256, César, empreintes des réponses | Ali |
| `vault3d.js` | porte 3D (décorative) | Ali, Chaima |
| `check.mjs` | auto-test : `node defis/cyber-escape/check.mjs` | — |
| `integration/` | bundle v2, iframe et démo autonome | — |

**Sécurité** : les réponses ne sont jamais dans le code du navigateur. Le JS compare l'empreinte SHA-256 de ce que tape le joueur avec l'empreinte stockée (`escape.js`). Accents, majuscules et espaces ne comptent pas. Limite connue : une réponse courte peut être retrouvée par force brute depuis son empreinte, c'est acceptable pour un jeu de musée (un vrai CTF vérifierait côté serveur).

**Changer une réponse** : calculer la nouvelle empreinte avec `sha256()` de `escape.js`, la mettre dans `HASHES`, mettre à jour `check.mjs`, lancer `node defis/cyber-escape/check.mjs`.

## Accessibilité

- Tout au clavier, chaque champ a un `label`, les messages de réussite/erreur sont lus par le lecteur d'écran (`role="status"`), le champ faux est marqué `aria-invalid`.
- Pas de chrono, deux indices par énigme (`<details>`), progression gardée dans le navigateur (`localStorage`), bouton pour recommencer.
- Le journal est un vrai tableau (en-têtes de colonnes) ; le code source du formulaire s'affiche avec un bouton, pas besoin des outils de développement.
- La porte 3D est décorative (`aria-hidden`) : la liste des serrures dit la même chose en texte. Sans WebGL, la page marche sans la 3D. `prefers-reduced-motion` : la porte s'ouvre sans animation.
- Audit axe (skill `web-accessibility`) : 0 problème critique ou sérieux.

## Démo jury (3 minutes) — solutions

1. Hall du musée → porte **Cyber Escape Challenge**. Lire l'histoire en une phrase : un intrus a effacé une œuvre, il faut rouvrir la chambre forte.
2. **Énigme 1** : faire glisser la roue jusqu'à **3** → « LE MOT DE PASSE EST CISEAUX ». Taper d'abord une mauvaise réponse pour montrer le message d'erreur, puis **`ciseaux`**. Le premier voyant de la porte s'allume.
3. **Énigme 2** : dans le journal, 4 refus puis une connexion réussie à une seconde d'écart (force brute), puis l'effacement de l'œuvre James Webb. Piège : `198.51.100.23` a seulement *lu* l'œuvre. Réponse : **`203.0.113.42`**.
4. **Énigme 3** : clic sur « Afficher le code source du formulaire » (ou Ctrl+U) → champ caché `cle_secours = TFVNSUVSRQ==` et commentaire « encodée en base64 ». Coller dans le décodeur (indice 2) → **`LUMIERE`** (« lumière » marche aussi).
5. La porte 3D s'ouvre, le message final s'affiche et le focus va dessus. Montrer « Refermer la chambre forte et recommencer ».
6. Accessibilité en 20 secondes : refaire une énigme au clavier seul (Tab, flèches sur la roue, Entrée), montrer que les réponses ne sont pas dans le JS (`escape.js` ne contient que des empreintes).

## Tester (Ali, Chaima, Bochra)

```bash
npm install
npm run dev     # http://localhost:5173/defis/cyber-escape/
node defis/cyber-escape/check.mjs
npm run build   # doit passer avant la PR
```

La vérification SHA-256 utilise `crypto.subtle` : servez le défi en HTTPS (localhost convient en développement).
La prévisualisation du v2 reste dans `defis/cyber-escape/integration/demo/` et renvoie au défi principal ; lancez-la via un serveur local.

À vérifier : tout le parcours au clavier seul, avec NVDA si possible, zoom 200 %, largeur téléphone, et l'option « réduire les animations » de Windows.
