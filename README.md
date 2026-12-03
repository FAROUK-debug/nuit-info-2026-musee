# Musée des réussites de l'Humanité (2006 → 2046)

La Nuit de l'Info 2026 — Pristini School of AI, Sousse.
Un musée virtuel en 3D, **ouvert et accessible à tous** : visite 3D (Three.js) et visite accessible (texte, clavier, lecteur d'écran), à partir d'un seul fichier de contenu `content/exhibits.json`.

## Équipes

| Équipe | Membres | Travail | Dossier |
|---|---|---|---|
| A — Musée | Farouk (lead), Linda, Eya | Défi national : le musée | racine (`src/`, `content/`) |
| B | Ahmed (sub-lead), Achref, Dali | Info ou intox ? · DocAgent · Description Produit Caméléon · déploiement | `defis/info-ou-intox`, `defis/docagent`, `defis/cameleon` |
| C | Ali (sub-lead), Chaima, Bochra | IA qu'à demander (serveur MCP) · Cyber Escape Challenge | `defis/mcp`, `defis/cyber-escape` |

## Règles (à lire avant de coder)

1. **Jamais de push sur `main`.** Une branche par tâche : `defi/<nom>-<tache>` ou `musee/<tache>`.
2. **Chaque défi a sa branche** : `defi/mcp`, `defi/cyber-escape`, `defi/info-ou-intox`, `defi/docagent`, `defi/cameleon`.
   Vos PR de défi visent **la branche de votre défi**, pas `main`. Farouk fusionne ensuite la branche du défi dans `main` quand elle est stable.
   Les PR du musée (`musee/*`) visent `main`.
3. **Tout passe par une Pull Request.** Claude relit chaque PR et poste un commentaire en français :
   ✅ OK pour merge · ⚠️ Merge après corrections · ❌ Bloque le merge.
   Corrigez les ❌, puis demandez le merge au sub-leader (Ahmed ou Ali) ou à Farouk.
4. **Restez dans votre dossier.** Toucher au musée (racine) = prévenir Farouk avant.
5. **Chaque défi s'intègre au musée** (un lien, une salle ou un module), pas un site à part.
6. **Accessibilité obligatoire** : tout marche au clavier, chaque image a un `alt`, contrastes OK, `prefers-reduced-motion` respecté.
7. **Aucun secret dans le code** (clés API, mots de passe, `.env`). Les secrets vont dans GitHub → Settings → Secrets.
8. PR petites et souvent (toutes les 1–2 h) plutôt qu'une énorme à 6 h du matin.

## Workflow Git

```bash
git fetch origin
git checkout -b defi/<nom>-page origin/defi/<nom>
# ... travail ...
git add . && git commit -m "<nom>: page de présentation"
git push -u origin defi/<nom>-page
# puis ouvrir la PR sur GitHub avec comme base : defi/<nom>
# (ou : gh pr create --base defi/<nom>)
```

## Skills Claude Code

`.claude/skills/` contient les skills chargés automatiquement par Claude Code et par la relecture des PR :
`web-accessibility` (prioritaire), `frontend-design`, `uxkin-*`, `design-ux-copy`, `design-design-critique`.

## Lancer le musée

```bash
npm install
npm run dev      # http://localhost:5173  (#/3d/hall ou #/texte/hall)
npm run build    # site statique dans dist/
```

- Contenu des œuvres : `content/exhibits.json` (schéma dans `content/README.md`).
- Brancher un défi (porte dans le hall) : `defis/README.md`.
