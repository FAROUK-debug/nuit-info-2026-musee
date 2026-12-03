// Self-check, run with: node defis/cyber-escape/check.mjs
// Not imported by the page, so the plain answers below never reach the browser.
import assert from 'node:assert/strict';
import { sha256, caesar, normalize, HASHES } from './escape.js';

assert.equal(normalize('  Lumière '), 'LUMIERE');
assert.equal(caesar('OH PRW GH SDVVH HVW FLVHDXA', 3), 'LE MOT DE PASSE EST CISEAUX');
assert.equal(Buffer.from('TFVNSUVSRQ==', 'base64').toString(), 'LUMIERE');
assert.equal(await sha256('ciseaux'), HASHES.crypto);
assert.equal(await sha256('203.0.113.42'), HASHES.forensics);
assert.equal(await sha256('lumière'), HASHES.web);
assert.notEqual(await sha256('198.51.100.23'), HASHES.forensics);
console.log('cyber-escape: OK');
