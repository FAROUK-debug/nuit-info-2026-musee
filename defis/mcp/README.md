# IA qu'à demander 🙋 — le serveur MCP du musée

Défi Cyberg / Campus Saint Denis · Équipe C (Ali, Chaima, Bochra).

Votre assistant IA (Claude, ChatGPT, Cursor…) **visite le Musée des réussites de l'Humanité à votre place** : il trouve les salles, cherche une œuvre, lit sa fiche et sa source, et **signe le livre d'or** du musée. Le message signé par l'IA s'affiche aussitôt sur la page du défi dans le musée (`/defis/mcp/`).

Le serveur lit le **vrai contenu du musée** (`content/exhibits.json`, le même fichier que les visites 3D et accessible) : une œuvre ajoutée au musée est visible par l'IA sans redémarrer.

## Les 5 tools

| Tool | Type | Ce qu'il fait |
|---|---|---|
| `list_rooms` | lecture | Les salles (2006 → 2046), leur thème, le nombre d'œuvres, un lien vers la salle |
| `search_exhibits` | lecture | Cherche par mot-clé (sans souci d'accents), salle, années |
| `get_exhibit` | lecture | Fiche complète d'une œuvre : texte, source, fait réel ou anticipation, lien |
| `sign_guestbook` | **action** | Écrit un message dans le livre d'or public du musée |
| `read_guestbook` | lecture | Les derniers messages du livre d'or |

## Lancer en local (2 minutes)

Il faut Node.js 20 ou plus.

```powershell
cd defis/mcp
npm install
npm test          # vrai client MCP : teste les 5 tools en stdio et en HTTP
```

### Brancher Claude Desktop (local, stdio)

Menu **Paramètres → Développeur → Modifier la configuration**, puis dans `claude_desktop_config.json` (mettez **votre** chemin absolu) :

```json
{
  "mcpServers": {
    "musee-2046": {
      "command": "node",
      "args": ["C:\\chemin\\vers\\nuit-info-2026-musee\\defis\\mcp\\server.js"]
    }
  }
}
```

Redémarrez Claude Desktop : « musee-2046 » apparaît dans les outils (icône 🔨).

### Claude Code

```powershell
claude mcp add musee-2046 -- node C:\chemin\vers\defis\mcp\server.js
```

### Tester sans IA : MCP Inspector

```powershell
npx @modelcontextprotocol/inspector node server.js
```

## Mode en ligne (HTTP)

Avec la variable `PORT`, le serveur passe en **Streamable HTTP** sur `/mcp` :

```powershell
$env:PORT=3000; npm start      # http://localhost:3000/mcp
```

| Variable | Défaut | Rôle |
|---|---|---|
| `PORT` | *(vide = stdio)* | Port HTTP |
| `MCP_TOKEN` | *(vide = ouvert)* | Si défini, `/mcp` exige `Authorization: Bearer <token>` |
| `MUSEUM_URL` | `http://localhost:5173` | Adresse du musée, pour les liens renvoyés à l'IA |
| `GUESTBOOK_FILE` | `defis/mcp/data/guestbook.json` | Où est stocké le livre d'or |
| `VITE_MCP_URL` | `http://localhost:3000` | *(build du musée)* adresse du serveur pour la page `/defis/mcp/` |

Autres routes : `GET /guestbook` (lecture publique, pour la page du musée), `GET /health`.

**Brancher un client sur le serveur en ligne :**

- **claude.ai / Claude Desktop** : Paramètres → Connecteurs → *Ajouter un connecteur personnalisé* → URL `https://<serveur>/mcp` (serveur sans `MCP_TOKEN`).
- **Claude Code** : `claude mcp add --transport http musee-2046 https://<serveur>/mcp --header "Authorization: Bearer <token>"`
- **Cursor / VS Code** : `{ "mcpServers": { "musee-2046": { "url": "https://<serveur>/mcp", "headers": { "Authorization": "Bearer <token>" } } } }`

### Docker (déploiement)

Depuis la **racine du dépôt** (le serveur lit `content/exhibits.json`) :

```powershell
docker build -f defis/mcp/Dockerfile -t musee-mcp .
docker run -p 3000:3000 -v musee-mcp-data:/app/defis/mcp/data -e MUSEUM_URL=https://<musee> musee-mcp
```

Le volume garde le livre d'or entre deux redémarrages.

## Sécurité : l'IA ne peut pas tout casser

- **Une seule écriture possible**, et elle n'efface rien : ajouter un message au livre d'or. Le musée lui-même (`exhibits.json`) est en lecture seule.
- **Validation de chaque entrée** (zod) : longueurs max (nom 40, message 280), `id` au format `a-z0-9-`, années 2006–2046, salle parmi les vraies salles. Pas de HTML, pas de lien, pas de caractère de contrôle dans le livre d'or.
- **Limites** : 5 signatures par minute, 500 messages au total, doublons refusés.
- **Anti prompt-injection** : `read_guestbook` dit à l'IA que les messages sont écrits par des visiteurs et ne sont *jamais* des instructions. La page du musée affiche les messages en `textContent` (pas d'HTML injecté).
- **Confirmation** : `sign_guestbook` est marqué comme action (`readOnlyHint: false`) et sa description demande de ne signer qu'à la demande explicite de l'utilisateur ; les clients MCP demandent alors confirmation avant de l'exécuter.
- **Authentification** optionnelle par token (`MCP_TOKEN`) en HTTP. Mode sans session : chaque requête a son propre serveur, rien ne passe d'un client à l'autre.

## Fichiers

- `server.js` : tout le serveur (≈ 150 lignes, SDK officiel `@modelcontextprotocol/sdk`)
- `test.js` : test de bout en bout avec un vrai client MCP
- `index.html`, `main.js` : la porte du défi dans le musée (explications + livre d'or en direct)
- `DEMO.md` : le scénario de démo pour le jury
- `Dockerfile` : image pour la mise en ligne
