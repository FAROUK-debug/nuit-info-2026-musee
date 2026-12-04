# Info ou intox ? (A2TS Sousse)

Équipe : B (Ahmed, Achref, Dali) · Page : `defis/info-ou-intox/` · Porte dans le hall du musée

> Collez un texte : le musée relève les signaux de fiabilité, critère par critère, et dit ce qui reste incertain.

---

## 1. Fonctionnalités

- **Coller un texte** (20 000 caractères au plus), ou charger un des 3 exemples du musée.
- **Indices cités** : chaque critère montre la phrase du texte qui le justifie, surlignée dans « Le texte annoté » avec le numéro du critère.
- **Score expliqué** : un chiffre sur 100, un verdict en mots, le nombre de critères vérifiés / non vérifiés, et le détail de chaque point gagné ou perdu.
- **FR / EN** : bouton de langue ; les exemples, les critères et les raisons suivent la langue.
- **Mode serveur + repli local** : la page appelle `POST /api/intox` (IA côté serveur, aucune clé dans la page). Si le serveur ne répond pas, la même formule tourne dans le navigateur, et un badge le dit (« Mode démo local »).
- **Accessible** : clavier seul, lien d'évitement, focus placé sur « Résultat » après l'analyse, phrase complète annoncée aux lecteurs d'écran (`role="status"`), états lisibles sans la couleur (icône + mot + style de ligne), contrastes ≥ 7:1, `prefers-reduced-motion` et `forced-colors` respectés.

---

## 2. Méthode (maths & IA)

Le score **n'est pas deviné par l'IA** : il est calculé par du code, avec des poids écrits dans le code.

| # | Critère | Décidé par | Poids |
|---|---|---|---|
| 1 | Une source est citée | règle | 20 |
| 2 | Lien bien formé, site identifiable | règle | 5 |
| 3 | Auteur ou date de publication | règle | 10 |
| 4 | Pas de langage sensationnel | règle | 15 |
| 5 | Chiffres cohérents entre eux | règle | 10 |
| 6 | Dates cohérentes | règle | 5 |
| 7 | Pas de contradiction interne | IA | 10 |
| 8 | Affirmations précises, pas « des experts disent » | IA | 15 |
| 9 | Pas d'appel à l'émotion ou à l'urgence | IA | 10 |
| 10 | Accord avec la fiche d'une œuvre du musée | règle | +5 / −15 |

- **Règles déterministes** pour 1 à 6 et 10 : le même texte donne toujours le même résultat.
- **1 seul appel IA structuré** (côté serveur) remplit 7 à 9 ; chaque citation rendue par l'IA est **retrouvée dans le texte par le code**, sinon le critère passe en « non vérifié ».
- **3 états, jamais 2** : `ok` → le poids ; `probleme` → 0 ; `non_verifie` → 0, compté à part, **jamais compté comme ok**.
- **Formule** : `score = Σ poids des critères ok + bonus/malus musée`, borné entre 0 et 100, sans renormalisation.
- **Seuils** : ≥ 75 « plutôt fiable » · 45–74 « à vérifier » · < 45 « douteux » · plus de 3 non vérifiés → « pas assez d'éléments pour juger ».
- La formule de référence est dans `score_reference.py` : `intox.py` la reprend telle quelle, et un test vérifie que JS et Python donnent le même score.

---

## 3. Limites & honnêteté

- **Ce que le score mesure** : des signaux de fiabilité dans le texte (source, cohérence, ton, précision).
- **Ce qu'il ne mesure pas** : la vérité. Un texte bien écrit peut être faux ; un lien bien formé peut ne pas dire ce qu'on lui fait dire.
- **« Ce qui reste incertain »** : un encadré liste ce que l'outil n'a pas pu trancher (pas de date, archives « non publiées », critère non vérifié…).
- **Disclaimer obligatoire** sous chaque score :
  « Ce score mesure des signaux de fiabilité dans le texte. Il ne dit pas si c'est vrai : nous ne vérifions pas le monde entier. »
- Une section « Méthode & limites » dépliable sur la page redit tout cela, avec la table des poids.

---

## 4. Les 3 exemples de démo

Écrits par l'équipe à partir des fiches du musée (`content/exhibits.json`).

| Exemple | Œuvre du musée | Score (repli local) | Pourquoi |
|---|---|---|---|
| **Fiable** | Première image d'un trou noir (2019) | **95** · plutôt fiable | Date + rédaction, chiffres de la fiche (55 millions d'années-lumière, 6,5 milliards de masses solaires), revue + DOI. |
| **Trompeur** | même œuvre | **0** · douteux | « INCROYABLE !!! », « qu'ils vous cachent », « des experts disent », 55 puis 500 millions d'années-lumière, « Partagez vite avant suppression ». |
| **Difficile à vérifier** | Quartet du dialogue national tunisien | **70** · à vérifier | Faits exacts et lien officiel, mais aucune date de publication et des « archives privées non publiées » invérifiables. |

---

## 5. Intégration & déploiement

- **Dans le musée** : page Vite multi-pages (`module.json` → porte du hall), styles du musée via `/src/defi.js`, aucun fichier modifié hors de ce dossier.
- **Endpoint attendu** : `POST /api/intox`, **même domaine que le musée** (chemin absolu depuis la racine du site).
  - Corps envoyé : `{ "texte": "…", "lang": "fr" | "en" }` (si le serveur refuse `lang` par un 422 de validation, la page renvoie `{ "texte": "…" }` seul).
  - Réponse : `{ score, niveau, criteres_verifies, criteres_non_verifies, criteres[], incertain[], trace }` ; `niveau` reste en français (un des 4 libellés ci-dessus).
  - Serveur sur une autre origine (ex. FastAPI local) : `VITE_INTOX_API_URL=http://localhost:8000/api/intox npm run dev`, et le serveur doit autoriser l'origine du musée en CORS (`POST`, en-tête `Content-Type`).
  - 404/405, réponse non JSON ou hors contrat → repli local, raison écrite dans la console (`[intox] mode démo local : …`).
- **Tests** :

```bash
npm install
npm run dev                                   # http://localhost:5173/defis/info-ou-intox/
node defis/info-ou-intox/check.mjs            # 3 exemples × FR/EN restent dans leur niveau
node defis/info-ou-intox/check.mjs --json | py defis/info-ou-intox/score_reference.py   # JS = Python
py defis/info-ou-intox/score_reference.py --serveur reponse.json                        # réponse réelle de /api/intox conforme
npm run build
```

(`py` sous Windows, `python3` ailleurs.)
