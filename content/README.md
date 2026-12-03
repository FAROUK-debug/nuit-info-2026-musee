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
