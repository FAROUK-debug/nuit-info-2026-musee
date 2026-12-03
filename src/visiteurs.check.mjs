// Self-check for cleanVisitor (run by npm run check).
import assert from 'node:assert/strict';
import { cleanVisitor } from './visiteurs.js';

const ok = {
  id: 'visiteur-filet-3f2a', room: '2006-2015', year: 2031, title: 'Le filet à brume', short: 'Court.', long: 'Long texte.',
  image: '/api/musee/images/3f2a.webp', alt: 'Un filet tendu.', source: { label: 'Atelier', url: 'https://exemple.org/a' }, fiction: true,
};
const e = cleanVisitor(ok, new Set());
assert.equal(e.room, 'temporaire', 'always the temporary room');
assert.equal(e.origine, 'visiteur');
assert.equal(e.image, ok.image);
assert.equal(cleanVisitor(ok, new Set([ok.id])), null, 'duplicate id dropped');
assert.equal(cleanVisitor({ ...ok, id: 'x"><img' }, new Set()), null, 'bad id dropped');
assert.equal(cleanVisitor({ ...ok, year: 1990 }, new Set()), null, 'year out of range dropped');
assert.equal(cleanVisitor({ ...ok, image: 'https://evil.example/a.webp' }, new Set()).image, null, 'foreign image dropped');
assert.equal(cleanVisitor({ ...ok, alt: '' }, new Set()).image, null, 'image without alt dropped');
assert.equal(cleanVisitor({ ...ok, source: { label: 'x', url: 'javascript:alert(1)' } }, new Set()).source.url, null, 'javascript: link dropped');
assert.equal(cleanVisitor(null, new Set()), null);
console.log('Cartels visiteurs OK');
