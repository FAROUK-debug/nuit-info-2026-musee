// Checks content/exhibits.json and content/quiz.json. Run: npm run check
import { readFileSync, existsSync } from 'node:fs';

const errors = [];
const read = (f) => { try { return JSON.parse(readFileSync(new URL(f, import.meta.url), 'utf8')); } catch (e) { errors.push(`${f} : JSON invalide (${e.message})`); return null; } };
const data = read('./exhibits.json'), quiz = read('./quiz.json');

if (data) {
  const rooms = new Set(data.rooms.map((r) => r.id)), ids = new Set();
  for (const e of data.exhibits) {
    const at = `œuvre « ${e.id} »`;
    if (ids.has(e.id)) errors.push(`${at} : id en double`);
    ids.add(e.id);
    if (!rooms.has(e.room)) errors.push(`${at} : salle inconnue « ${e.room} »`);
    for (const k of ['title', 'short', 'long']) if (!e[k]) errors.push(`${at} : champ « ${k} » vide`);
    if (e.short?.length > 160) errors.push(`${at} : « short » fait ${e.short.length} caractères (max 160)`);
    if (!Number.isInteger(e.year) || e.year < 2006 || e.year > 2046) errors.push(`${at} : année ${e.year} hors 2006–2046`);
    if (e.image && !e.alt) errors.push(`${at} : image sans « alt »`);
    if (e.image && !existsSync(new URL(`../public/${e.image}`, import.meta.url))) errors.push(`${at} : image introuvable public/${e.image}`);
    if (!e.source?.label) errors.push(`${at} : source manquante`);
    if (e.credit && !e.credit.text) errors.push(`${at} : « credit » sans texte`);
    if (e.credit?.url && !/^https:\/\//.test(e.credit.url)) errors.push(`${at} : lien de crédit invalide`);
    if (typeof e.fiction !== 'boolean') errors.push(`${at} : « fiction » doit être true ou false`);
  }
  if (quiz) for (const [room, qs] of Object.entries(quiz)) {
    if (!rooms.has(room)) errors.push(`quiz : salle inconnue « ${room} »`);
    qs.forEach((q, i) => {
      const at = `quiz ${room} n° ${i + 1}`;
      if (!q.question || !q.explanation) errors.push(`${at} : question ou explication vide`);
      if (!Array.isArray(q.choices) || q.choices.length < 2) errors.push(`${at} : il faut au moins 2 choix`);
      if (!Number.isInteger(q.answer) || !q.choices?.[q.answer]) errors.push(`${at} : « answer » doit être le numéro d'un choix (0 = le premier)`);
    });
  }
}
console.log(errors.length ? errors.join('\n') : 'Contenu OK');
process.exit(errors.length ? 1 : 0);
