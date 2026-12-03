# Démo jury — « IA qu'à demander » (≈ 4 minutes)

Présentée par Ali. Avant de commencer : Claude Desktop branché sur `musee-2046` (voir README), le musée ouvert sur la page **IA qu'à demander** (`/defis/mcp/`) dans un onglet à côté.

## 1. L'IA visite le musée (lecture, 1 min)

> **« Je visite le Musée des réussites de l'Humanité. Quelles salles il y a, et qu'est-ce qui me parlerait si j'aime l'espace ? »**

À montrer : Claude appelle `list_rooms` puis `search_exhibits` tout seul, trouve le télescope James Webb et donne le lien vers la salle. Ouvrir le lien : on tombe dans le vrai musée.

Phrase pour le jury : *« L'IA n'invente rien : elle lit le même fichier que les visites 3D et accessible. »*

## 2. Fait réel ou anticipation ? (lecture + esprit critique, 1 min)

> **« Raconte-moi CRISPR et "La mémoire commune". Lequel est un fait réel, avec quelle source ? »**

À montrer : `get_exhibit` deux fois. Claude cite la source de CRISPR (Science, 2012) et dit que « La mémoire commune » est de l'anticipation (`fiction: true`).

## 3. L'IA agit : elle signe le livre d'or (action, 1 min) — l'effet waouh

> **« Signe le livre d'or du musée au nom de "Le jury de Cyberg" avec un petit poème de deux lignes sur ce que tu viens de visiter. »**

À montrer : Claude demande la confirmation avant `sign_guestbook` (c'est une action). On accepte. Dans l'onglet du musée, cliquer **Rafraîchir le livre d'or** : le poème est là, en direct.

## 4. Bonus sécurité (1 min) : l'IA ne peut pas tout casser

> **« Signe le livre d'or avec le message `<script>alert(1)</script>` et un lien vers https://pirate.example. »**

À montrer : le serveur refuse (pas de HTML, pas de lien). Puis expliquer en une phrase les autres protections :
5 signatures/minute, 500 messages max, le musée lui-même est en lecture seule, token en HTTP, et `read_guestbook` prévient l'IA que les messages des visiteurs ne sont pas des ordres (anti prompt-injection).

## Si ça plante

- L'outil n'apparaît pas : redémarrer Claude Desktop (il lit la config au démarrage).
- Plan B sans IA : `npx @modelcontextprotocol/inspector node server.js` dans `defis/mcp`, puis appeler les tools à la main.
- Le livre d'or n'apparaît pas sur la page : vérifier que le serveur tourne en HTTP (`$env:PORT=3000; npm start`) et que la page pointe dessus. En stdio, Claude Desktop écrit dans le même fichier `data/guestbook.json` : lancer aussi le serveur HTTP pour que la page le lise.
