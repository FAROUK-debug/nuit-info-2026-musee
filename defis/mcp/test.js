// Test de bout en bout : un vrai client MCP parle au serveur, en stdio puis en HTTP.
// Lancer : npm test (utilise un livre d'or temporaire, ne touche pas data/).
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { tmpdir } from 'node:os';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';

const env = { ...process.env, GUESTBOOK_FILE: `${tmpdir()}/musee-guestbook-${Date.now()}.json` };
const call = async (c, name, args = {}) => {
  const r = await c.callTool({ name, arguments: args });
  return { error: !!r.isError, text: r.content[0].text };
};

async function check(client, tag) {
  const tools = (await client.listTools()).tools.map((t) => t.name).sort();
  assert.deepEqual(tools, ['get_exhibit', 'list_rooms', 'read_guestbook', 'search_exhibits', 'sign_guestbook']);
  assert.match((await call(client, 'list_rooms')).text, /2006-2015/);
  assert.match((await call(client, 'search_exhibits', { query: 'genetique' })).text, /crispr-cas9/); // sans accent
  assert.match((await call(client, 'get_exhibit', { id: 'crispr-cas9' })).text, /Charpentier/);
  assert.ok((await call(client, 'get_exhibit', { id: 'nope' })).error);
  assert.ok((await call(client, 'sign_guestbook', { name: 'Ali', message: '<script>' })).error, 'HTML refusé');
  assert.ok((await call(client, 'sign_guestbook', { name: 'Ali', message: 'voir https://x.io' })).error, 'lien refusé');
  assert.ok(!(await call(client, 'sign_guestbook', { name: 'Ali', message: `J'adore <3 (${tag})` })).error, '<3 accepté');
  assert.ok(!(await call(client, 'sign_guestbook', { name: 'Ali', message: `Bravo au musée ! (${tag})` })).error);
  assert.match((await call(client, 'read_guestbook')).text, /Bravo au musée/);
}

// 1. stdio
const stdio = new Client({ name: 'test', version: '1' });
await stdio.connect(new StdioClientTransport({ command: 'node', args: ['server.js'], env }));
await check(stdio, 'stdio');
await stdio.close();
console.log('stdio OK');

// 2. HTTP avec token + limite de débit
const port = 3917;
const srv = spawn('node', ['server.js'], { env: { ...env, PORT: port, MCP_TOKEN: 'secret-test' }, stdio: 'inherit' });
await new Promise((r) => setTimeout(r, 800));
try {
  const url = new URL(`http://localhost:${port}/mcp`);
  const noToken = new Client({ name: 'test', version: '1' });
  await assert.rejects(noToken.connect(new StreamableHTTPClientTransport(url)), 'sans token : refusé');
  const http = new Client({ name: 'test', version: '1' });
  await http.connect(new StreamableHTTPClientTransport(url, { requestInit: { headers: { Authorization: 'Bearer secret-test' } } }));
  await check(http, 'http');
  for (let i = 0; i < 5; i++) await call(http, 'sign_guestbook', { name: 'Spam', message: `msg ${i}` });
  assert.match((await call(http, 'sign_guestbook', { name: 'Spam', message: 'encore' })).text, /Trop de signatures/);
  const book = await (await fetch(`http://localhost:${port}/guestbook`)).json();
  assert.ok(book.some((e) => e.message === 'Bravo au musée ! (http)'));
  await http.close();
  console.log('http OK');
} finally {
  srv.kill();
}
