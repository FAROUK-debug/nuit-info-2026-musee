# Brancher un défi sur le musée

Chaque défi a **une porte dans le hall** du musée (visite 3D et visite accessible). Vous ne touchez qu'à votre dossier `defis/<votre-défi>/`.

## 1. La porte : `module.json` (déjà créé)

```json
{ "title": "Info ou intox ?", "team": "B", "description": "Une phrase pour le visiteur." }
```

Tant qu'il n'y a pas d'`index.html`, la porte s'affiche « bientôt ouvert ».
Option : `"href": "https://..."` pour envoyer la porte vers une adresse externe (ex. la doc du serveur MCP).

## 2. La page : `index.html`

```bash
cp defis/_modele/index.html defis/<votre-défi>/index.html
```

Le modèle charge déjà les polices et couleurs du musée (`/src/defi.js`), le lien d'évitement et le retour au hall.
Ajoutez votre JS à côté (`defis/<votre-défi>/main.js`) et chargez-le avec `<script type="module" src="./main.js"></script>`.
Le contenu du musée est lisible depuis votre JS : `import data from '../../content/exhibits.json'` (voir `content/README.md`).

## 3. Tester

```bash
npm install
npm run dev          # relancer après avoir créé index.html : la porte s'ouvre
# http://localhost:5173/defis/<votre-défi>/
npm run build        # doit passer avant la PR
```

Puis branche `defi/<nom>-<tache>` → PR. Règles d'accessibilité : README racine.
