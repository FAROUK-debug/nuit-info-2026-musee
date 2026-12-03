// Pure helpers, shared by main.js (browser) and check.mjs (node self-test).

// "  Lumière " -> "LUMIERE": accents, case and spaces never make an answer wrong.
export const normalize = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\s+/g, '').toUpperCase();

// Only the SHA-256 of each answer ships to the browser, never the answer itself.
// shortcut: a short answer can still be brute-forced from its hash; fine for a museum game, use a server check for a real CTF.
export async function sha256(text) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('cyber-escape:' + normalize(text)));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

// Caesar shift of letters A-Z, everything else unchanged. Decode = shift backwards.
export const caesar = (text, shift) =>
  text.replace(/[A-Z]/g, (c) => String.fromCharCode(((c.charCodeAt(0) - 65 - shift + 260) % 26) + 65));

export const HASHES = {
  crypto: '2ecc294c4b8665e4ed39431249aa400d744c2a1c737d110a6cea73e3d4b8dab4',
  forensics: 'e5123f0aa64f23a48ba90e13b2c2baad1f1df552ebad8864940e3410e7e76911',
  web: '5f477ec86add9c95437381e50b1611e52162b2a6c5a0c0515fa54b4d4a9f314b',
};
