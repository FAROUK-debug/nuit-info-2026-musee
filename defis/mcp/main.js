// Affiche le livre d'or écrit par les IA via le serveur MCP (GET /guestbook).
const base = (import.meta.env.VITE_MCP_URL || 'http://localhost:3000').replace(/\/$/, '');
document.getElementById('mcp-url').textContent = `${base}/mcp`;
const list = document.getElementById('gb');
const status = document.getElementById('gb-status');

async function load() {
  try {
    const r = await fetch(`${base}/guestbook`);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const book = await r.json();
    list.replaceChildren(...book.map((e) => {
      const li = document.createElement('li');
      const who = document.createElement('strong');
      who.textContent = e.name; // textContent : jamais de HTML injecté
      const date = new Date(e.date).toLocaleString('fr-FR', { dateStyle: 'medium', timeStyle: 'short' });
      li.append(who, ` — ${date} : ${e.message}`);
      return li;
    }));
    status.textContent = book.length ? `${book.length} message(s).` : "Le livre d'or est encore vide : demandez à votre IA de le signer !";
  } catch {
    status.textContent = 'Serveur MCP injoignable pour le moment.';
  }
}
document.getElementById('gb-reload').addEventListener('click', load);
load();
