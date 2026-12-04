# Contenu du musée — `exhibits.json`

Un seul fichier nourrit **les deux visites** (3D et accessible). Les équipes DocAgent, Info ou intox et Mascotte le lisent aussi : **ne changez pas les noms des champs** sans prévenir Farouk.

## Structure

```json
{
  "museum":   { "title": "...", "subtitle": "...", "story": "..." },
  "rooms":    [ { "id": "2006-2015", "title": "...", "period": "2006–2015", "intro": "..." } ],
  "exhibits": [ { ...une œuvre, voir ci-dessous... } ]
}
```

Salles (`rooms[].id`) : `hall`, `2006-2015`, `2016-2025`, `2026-2035`, `2036-2046`, `temporaire`.

## Une œuvre (`exhibits[]`)

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `id` | texte | oui | Identifiant unique, minuscules et tirets : `crispr-cas9` |
| `room` | texte | oui | `id` d'une salle |
| `year` | nombre | oui | Année de la réussite (2006–2046) |
| `title` | texte | oui | Titre court |
| `short` | texte | oui | 1 phrase (≤ 160 caractères), lue à voix haute en 3D |
| `long` | texte | oui | 3 à 6 phrases, pour la fiche complète |
| `image` | chemin ou `null` | non | Image dans `public/`, ex. `assets/exhibits/crispr.webp` (≤ 1024 px, WebP) |
| `model` | chemin ou `null` | non | Modèle 3D `.glb` dans `public/`, ex. `assets/models/crispr.glb` |
| `alt` | texte | **oui si `image`** | Ce que montre l'image, en une phrase. `""` si pas d'image |
| `source` | `{ "label", "url" }` | oui | D'où vient l'info. `url` peut être `null` pour une fiction |
| `fiction` | booléen | oui | `true` pour les œuvres d'anticipation (2026–2046), `false` pour les faits réels |

Règles : faits réels = une source vérifiable ; anticipation = `fiction: true` et le dire dans le texte. Les œuvres d'une salle s'affichent par année.

## Les questions des salles — `quiz.json`

En quittant une salle pour une autre, le visiteur répond à **une** question sur la salle qu'il vient de visiter (tirée au hasard parmi celles de la salle). Il a **4 crédits** pour passer une question. Une mauvaise réponse ne bloque jamais : on voit la bonne réponse et on continue.

```json
{
  "2006-2015": [
    {
      "question": "Sur quoi le petit robot Philae s'est-il posé en 2014 ?",
      "choices": ["Sur la Lune", "Sur une comète", "Sur Mars"],
      "answer": 1,
      "explanation": "Philae s'est posé sur la comète 67P, après dix ans de voyage."
    }
  ]
}
```

- Clé = `id` d'une salle (pas `hall`). Au moins 2 questions par salle.
- `answer` = le numéro de la bonne réponse **en partant de 0** (0 = la première, 1 = la deuxième…).
- La réponse doit se trouver dans les œuvres de la salle.

## Vérifier avant la PR

```bash
npm run check
```
Affiche « Contenu OK » ou la liste précise des erreurs (id en double, image sans alt, `answer` hors des choix…).
