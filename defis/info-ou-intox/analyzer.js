// Local "Info ou intox ?" analyzer: the fallback used when POST /api/intox is not reachable.
// Same JSON shape as the server contract (see info-ou-intox-integration.md, section 4).
// Pure function, no DOM: also runs under Node for the preset check (check.mjs).
//
// The score is computed by code, never guessed: each criterion is ok / probleme / non_verifie,
// an ok criterion gives its weight, the others give 0, and criterion 10 adds a bonus or a malus.
// Criteria 7–9 belong to the AI on the server. Here, 8 and 9 use plain word lists (labelled as such)
// and 7 (contradictions of meaning) is honestly left "non_verifie": a word list cannot read meaning.

export const SEUILS = { fiable: 75, aVerifier: 45, maxNonVerifies: 3 };
export const NIVEAUX = { fiable: 'plutôt fiable', aVerifier: 'à vérifier', douteux: 'douteux', insuffisant: "pas assez d'éléments pour juger" };
export const MUSEE = { bonus: 5, malus: -15 };
export const MAX_CARACTERES = 20000;

export const CRITERES = [
  { id: 'source', poids: 20, par: 'règle' },
  { id: 'lien', poids: 5, par: 'règle' },
  { id: 'auteur_date', poids: 10, par: 'règle' },
  { id: 'sensationnel', poids: 15, par: 'règle' },
  { id: 'chiffres', poids: 10, par: 'règle' },
  { id: 'dates', poids: 5, par: 'règle' },
  { id: 'contradictions', poids: 10, par: 'IA' },
  { id: 'precision', poids: 15, par: 'IA' },
  { id: 'emotion', poids: 10, par: 'IA' },
  { id: 'musee', poids: 15, par: 'règle' }, // bonus/malus: +5 if the facts match the museum's fiche, −15 if they contradict it
];

export const LABELS = {
  fr: {
    source: 'Une source est citée', lien: 'Le lien est bien formé', auteur_date: 'Auteur ou date de publication',
    sensationnel: 'Pas de langage sensationnel', chiffres: 'Chiffres cohérents entre eux', dates: 'Dates cohérentes',
    contradictions: 'Pas de contradiction interne', precision: 'Affirmations précises et vérifiables',
    emotion: "Pas d'appel à l'émotion ou à l'urgence", musee: 'Accord avec la fiche du musée',
  },
  en: {
    source: 'A source is cited', lien: 'The link is well formed', auteur_date: 'Author or publication date',
    sensationnel: 'No sensational language', chiffres: 'Numbers agree with each other', dates: 'Dates are consistent',
    contradictions: 'No internal contradiction', precision: 'Claims are precise and checkable',
    emotion: 'No appeal to emotion or urgency', musee: "Agrees with the museum's record",
  },
};

const MSG = {
  fr: {
    sourceOk: 'Une source identifiable est nommée.', sourceNon: 'Aucun lien, aucune revue, aucune institution nommée.',
    lienOk: (h) => `Lien bien formé vers ${h}.`, lienKo: (u) => `Lien mal formé ou raccourci : ${u}`, lienAucun: 'Aucun lien dans le texte : rien à contrôler.',
    dateOk: 'Une date de publication ou un auteur est indiqué.', dateNon: 'Ni auteur ni date de publication.',
    sensOk: 'Ton neutre : pas de majuscules criées, de « !!! » ni de formules absolues.', sensKo: (l) => `Signaux de sensationnel : ${l}.`,
    chiffresOk: (n) => `${n} chiffre(s) relevé(s), sans contradiction.`, chiffresKo: (a, b) => `La même grandeur change : « ${a} » puis « ${b} ».`, chiffresAucun: 'Aucun chiffre avec une unité à comparer.',
    datesOk: 'Les dates et années sont possibles et dans un ordre logique.', datesAucune: 'Aucune date ni année à contrôler.',
    dateImpossible: (d) => `Date impossible : « ${d} ».`, dateFuture: (y) => `Année ${y} présentée comme passée alors qu'elle est dans le futur.`, datePubAvant: 'La date de publication est antérieure à un événement raconté.',
    contraLocal: "Demande de comprendre le sens du texte (rôle de l'IA). En mode démo local, l'IA n'est pas appelée : ce critère n'est pas vérifié. Les contradictions chiffrées sont couvertes par le critère « chiffres ».",
    precOk: 'Les affirmations s\'appuient sur des chiffres, des dates ou des noms précis.', precVague: (c) => `Attribution vague : « ${c} ».`,
    precInverif: (c) => `Affirmation impossible à vérifier avec le texte : « ${c} ».`, precRien: 'Pas assez d\'éléments précis pour juger.',
    emoOk: 'Aucune pression à partager ni appel à l\'indignation.', emoKo: (c) => `Pression émotionnelle ou urgence : « ${c} ».`,
    museeOk: (t) => `Les faits comparés correspondent à la fiche « ${t} ».`, museeKo: (a, b) => `« ${a} » ne correspond pas à la fiche du musée (${b}).`,
    museeSansFait: (t) => `Le texte parle de « ${t} », mais n'a aucun chiffre ni date comparable à la fiche.`, museeAucune: 'Le texte ne parle d\'aucune œuvre du musée reconnue.',
    museeFiction: (t) => `« ${t} » est une œuvre d'anticipation : pas de faits réels à comparer.`,
    incNonVerifie: (l, r) => `${l} : ${r}`, incSansDate: "Pas de date de publication : impossible de savoir si l'information est récente.",
    incInverif: (c) => `« ${c} » : rien dans le texte ne permet de le vérifier.`, incPerimetre: (t) => `Seuls les chiffres et dates de la fiche « ${t} » ont été comparés ; le reste du texte n'est pas confronté au musée.`,
    sensCaps: (w) => `majuscules « ${w} »`, sensExcl: 'points d\'exclamation multiples',
  },
  en: {
    sourceOk: 'An identifiable source is named.', sourceNon: 'No link, no journal, no institution named.',
    lienOk: (h) => `Well-formed link to ${h}.`, lienKo: (u) => `Malformed or shortened link: ${u}`, lienAucun: 'No link in the text: nothing to check.',
    dateOk: 'A publication date or an author is given.', dateNon: 'Neither an author nor a publication date.',
    sensOk: 'Neutral tone: no shouting capitals, no "!!!", no absolute wording.', sensKo: (l) => `Sensational signals: ${l}.`,
    chiffresOk: (n) => `${n} number(s) found, none contradicting another.`, chiffresKo: (a, b) => `The same quantity changes: "${a}" then "${b}".`, chiffresAucun: 'No number with a unit to compare.',
    datesOk: 'Dates and years are possible and in a logical order.', datesAucune: 'No date or year to check.',
    dateImpossible: (d) => `Impossible date: "${d}".`, dateFuture: (y) => `The year ${y} is told as past but lies in the future.`, datePubAvant: 'The publication date is earlier than an event it reports.',
    contraLocal: 'Needs to understand the meaning of the text (the AI\'s job). In local demo mode the AI is not called, so this criterion is not checked. Contradicting numbers are covered by the "numbers" criterion.',
    precOk: 'Claims rest on precise numbers, dates or names.', precVague: (c) => `Vague attribution: "${c}".`,
    precInverif: (c) => `Claim that the text gives no way to check: "${c}".`, precRien: 'Not enough precise elements to judge.',
    emoOk: 'No pressure to share, no call to outrage.', emoKo: (c) => `Emotional pressure or urgency: "${c}".`,
    museeOk: (t) => `The facts compared match the museum record "${t}".`, museeKo: (a, b) => `"${a}" does not match the museum record (${b}).`,
    museeSansFait: (t) => `The text is about "${t}" but has no number or date to compare with the record.`, museeAucune: 'The text is not about any exhibit the museum recognises.',
    museeFiction: (t) => `"${t}" is a speculative exhibit: there are no real facts to compare.`,
    incNonVerifie: (l, r) => `${l}: ${r}`, incSansDate: 'No publication date: no way to know whether the information is recent.',
    incInverif: (c) => `"${c}": nothing in the text allows it to be checked.`, incPerimetre: (t) => `Only the numbers and dates of the record "${t}" were compared; the rest of the text is not checked against the museum.`,
    sensCaps: (w) => `capitals "${w}"`, sensExcl: 'multiple exclamation marks',
  },
};

// ---------- text helpers ----------

const fold = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

function sentenceAt(text, index) {
  let start = index, end = index;
  while (start > 0 && !/[.!?…\n]/.test(text[start - 1])) start--;
  while (end < text.length && !/[.!?…\n]/.test(text[end])) end++;
  while (end < text.length && /[.!?…]/.test(text[end])) end++;
  let s = text.slice(start, end);
  const lead = s.length - s.trimStart().length;
  s = s.trim();
  if (s.length <= 220) return s;
  const from = Math.max(start + lead, index - 80);
  return text.slice(from, Math.min(text.length, from + 200)).trim();
}

function findAll(re, text) {
  const out = [];
  for (const m of text.matchAll(re)) out.push({ index: m.index, text: m[0], m });
  return out;
}

// ---------- URLs ----------

const SHORTENERS = ['bit.ly', 'tinyurl.com', 't.co', 'goo.gl', 'ow.ly', 'is.gd', 'cutt.ly', 'shorturl.at'];

function findUrls(text) {
  return findAll(/\b(?:https?:\/\/|www\.)[^\s<>"«»]+/gi, text).map((u) => {
    const raw = u.text.replace(/[.,;:!?)\]»]+$/, '');
    return { index: u.index, end: u.index + raw.length, raw };
  });
}

function checkUrl(raw) {
  try {
    const url = new URL(raw.startsWith('www.') ? `https://${raw}` : raw);
    const host = url.hostname.replace(/^www\./, '');
    const ok = /^[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$/i.test(host) && !SHORTENERS.includes(host);
    return { ok, host };
  } catch {
    return { ok: false, host: null };
  }
}

// ---------- dates ----------

const MOIS = { janvier: 1, fevrier: 2, mars: 3, avril: 4, mai: 5, juin: 6, juillet: 7, aout: 8, septembre: 9, octobre: 10, novembre: 11, decembre: 12,
  january: 1, february: 2, march: 3, april: 4, may: 5, june: 6, july: 7, august: 8, september: 9, october: 10, november: 11, december: 12 };
const MOIS_RE = 'janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|January|February|March|April|May|June|July|August|September|October|November|December';
const MOIS_FOLD = new Set(Object.keys(MOIS));

function findDates(text) {
  const dates = [];
  const push = (index, raw, d, m, y) => {
    const days = new Date(Date.UTC(y, m, 0)).getUTCDate();
    const before = fold(text.slice(Math.max(0, index - 30), index));
    dates.push({ index, raw, d, m, y, valid: d >= 1 && d <= days, pub: /(publi|mis a jour|mise a jour|published|updated|posted)/.test(before) });
  };
  for (const x of findAll(new RegExp(`\\b(1er|\\d{1,2})\\s+(${MOIS_RE})\\s+(\\d{4})\\b`, 'giu'), text))
    push(x.index, x.text, x.m[1] === '1er' ? 1 : +x.m[1], MOIS[fold(x.m[2])], +x.m[3]);
  for (const x of findAll(new RegExp(`\\b(${MOIS_RE})\\s+(\\d{1,2})(?:st|nd|rd|th)?,?\\s+(\\d{4})\\b`, 'giu'), text))
    push(x.index, x.text, +x.m[2], MOIS[fold(x.m[1])], +x.m[3]);
  for (const x of findAll(/\b(\d{4})-(\d{2})-(\d{2})\b/g, text)) push(x.index, x.text, +x.m[3], +x.m[2], +x.m[1]);
  return dates.sort((a, b) => a.index - b.index);
}

const insideAny = (i, ranges) => ranges.some((r) => i >= r.index && i < r.end);

function findYears(text, urls) {
  return findAll(/(?<![\w\-/.,])(19\d{2}|20\d{2})(?![\w\-/])/g, text).filter((y) => !insideAny(y.index, urls)).map((y) => ({ index: y.index, y: +y.text }));
}

// ---------- quantities ("55 millions d'années-lumière", "eight observatories") ----------

const MOTS_NOMBRES = { deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10, douze: 12, vingt: 20, cent: 100,
  two: 2, three: 3, four: 4, five: 5, seven: 7, eight: 8, nine: 9, ten: 10, twelve: 12, twenty: 20, hundred: 100 };
const MULT = { million: 1e6, millions: 1e6, milliard: 1e9, milliards: 1e9, billion: 1e9, billions: 1e9, mille: 1e3, thousand: 1e3 };
const UNITES = [
  [/^(?:d'|de |of )?(?:annees?-lumiere|light[- ]years?)/, 'annee-lumiere'],
  [/^(?:de |d')?(?:fois la masse du soleil|masses? solaires?|masses? du soleil)|^(?:times the (?:sun's )?mass(?: of the sun)?|solar masses?)/, 'masse-solaire'],
];
const ALIAS_UNITES = { observatorie: 'observatoire', observatory: 'observatoire', organization: 'organisation', countrie: 'pays', country: 'pays', telescope: 'telescope' };
const MOTS_VIDES = new Set(['de', 'des', 'du', 'la', 'le', 'les', 'et', 'ou', 'a', 'au', 'aux', 'en', 'the', 'of', 'and', 'or', 'to', 'in', 'on', 'fois', 'times', 'plus', 'more', 'than', 'que', 'pour', 'for']);

function findQuantities(text, urls) {
  const words = Object.keys(MOTS_NOMBRES).join('|');
  const re = new RegExp(`(?<![\\p{L}\\p{N}.,])(\\d+(?:[.,]\\d+)?|${words})(?![\\p{L}\\p{N}])\\s*(%|(?:millions?|milliards?|billions?|mille|thousand)(?![\\p{L}]))?\\s*`, 'giu');
  const out = [];
  for (const m of text.matchAll(re)) {
    if (insideAny(m.index, urls)) continue;
    const num = m[1];
    const isDigits = /\d/.test(num);
    let value = isDigits ? parseFloat(num.replace(',', '.')) : MOTS_NOMBRES[num.toLowerCase()];
    const mult = m[2] && m[2] !== '%' ? MULT[m[2].toLowerCase()] : 1;
    value *= mult;
    const after = m.index + m[0].length;
    const rest = fold(text.slice(after, after + 50).replace(/[’]/g, "'"));
    let unit = null, unitLen = 0;
    if (m[2] === '%') unit = '%';
    else {
      for (const [ure, key] of UNITES) {
        const u = rest.match(ure);
        if (u) { unit = key; unitLen = u[0].length; break; }
      }
      if (!unit) {
        const g = rest.match(/^(?:d'|de |des |of )?([a-z][a-z-]{2,})/);
        if (g && !MOIS_FOLD.has(g[1]) && !MOTS_VIDES.has(g[1])) {
          const w = g[1].replace(/s$/, '');
          unit = ALIAS_UNITES[w] || w;
          unitLen = g[0].length;
        }
      }
    }
    if (!unit) continue;
    if (isDigits && !m[2] && /^(19|20)\d{2}$/.test(num)) continue; // a year, not a quantity
    const end = unit === '%' ? m.index + m[0].trimEnd().length : after + unitLen;
    out.push({ index: m.index, raw: text.slice(m.index, end).trim(), value, unit });
  }
  return out;
}

const sameValue = (a, b) => Math.abs(a - b) <= Math.max(Math.abs(a), Math.abs(b)) * 0.01;

// ---------- word lists for criteria 4, 8, 9 ----------

const FORT = [/(?:ils|on) vous (?:cachent|cache)/giu, /(?:they(?:'re| are)? hid(?:e|ing)(?: it)?(?: from you)?)/gi, /\b100\s?%/g];
const FAIBLE = [/\bjamais\b/giu, /\btous\b|\btoutes\b/giu, /\btoujours\b/giu, /\bpersonne ne\b/giu, /\bincroyable\b/giu, /la vérité/giu, /\bchoc\b/giu,
  /\bnever\b/gi, /\beveryone\b|\beverybody\b/gi, /\balways\b/gi, /\bnobody\b/gi, /\bincredible\b/gi, /the truth/gi, /\bshocking\b/gi];
const VAGUE = [/\b(?:des|certains|de nombreux|plusieurs) (?:experts|scientifiques|spécialistes|chercheurs|médecins)(?: (?:disent|affirment|pensent|assurent|expliquent))?/giu,
  /\b(?:on (?:dit|raconte)|il paraît|selon certains|beaucoup de gens (?:disent|pensent))\b/giu,
  /\b(?:(?:some|many) )?(?:experts|scientists|doctors|researchers) (?:say|claim|believe|agree)\b/gi, /\b(?:people|they) say\b|\bit is said\b|\bsome say\b/gi];
const INVERIFIABLE = [/\b(?:archives?|documents?|sources?) (?:privées?|secrètes?|anonymes?|confidentielles?)(?: non publiées?)?/giu, /\bnon publiée?s?\b/giu,
  /\b(?:aurai(?:en)?t|serai(?:en)?t|se serai(?:en)?t)\b/giu, /\b(?:unpublished|anonymous|confidential|secret) (?:private )?(?:archives?|documents?|sources?)\b/gi,
  /\bprivate archives?\b/gi, /\bwould have (?:been|met|said)\b/gi, /\b(?:reportedly|allegedly|rumou?red)\b/gi];
const URGENCE = [/\bpartage[zr]\b[^.!?\n]*/giu, /\bfaites tourner\b/giu, /avant (?:qu'il ne soit trop tard|(?:sa |la )?suppression|qu'ils)/giu, /\burgent\b/giu, /réveillez-vous/giu,
  /\bscandale\b/giu, /\bhonte\b/giu, /\bshare (?:this|it|fast|now|quickly)\b[^.!?\n]*/gi, /before (?:it(?:'s| is| gets) (?:deleted|removed|taken down)|it's too late)/gi, /\bwake up\b/gi, /\bscandal\b/gi];
const SOURCE = [/\bsource\s*:/giu, /\b(?:revue|journal|letters)\b/giu, /\bpubliée?s? dans\b|\bpublished in\b/giu,
  /\b(?:selon|d'après|according to)\s+(?:le |la |les |l'|the )?\p{Lu}/gu, /\b(?:comité|institut|université|ministère|committee|institute|university|ministry)\b/giu,
  /\b(?:NASA|ESA|CNRS|OMS|WHO|ONU|UN|UNESCO|INSERM|Inserm|CERN)\b/gu];
const AUTEUR = [/^\s*(?:par|by)\s+\p{Lu}/gimu, /\b(?:auteur|autrice|author|rédaction|written by)\s*:/giu];

function firstHit(patterns, text) {
  let best = null;
  for (const re of patterns) for (const x of findAll(re, text)) if (!best || x.index < best.index) best = x;
  return best;
}
const allHits = (patterns, text) => patterns.flatMap((re) => findAll(re, text)).sort((a, b) => a.index - b.index);

// ---------- museum matching (criterion 10) ----------

const VIDES_MUSEE = new Set(['pour', 'dans', 'avec', 'sans', 'plus', 'les', 'des', 'une', 'leur', 'elle', 'elles', 'ils', 'this', 'that', 'with', 'from', 'what', 'have', 'premier', 'premiere']);

function exhibitKeys(ex) {
  const keys = new Map();
  const add = (k, w) => { if (k.length >= 3 && !VIDES_MUSEE.has(k)) keys.set(k, Math.max(keys.get(k) || 0, w)); };
  for (const w of fold(ex.title).match(/[a-z0-9]+/g) || []) if (w.length >= 4) add(w.replace(/s$/, ''), 1);
  for (const m of ex.long.matchAll(/[\p{L}\p{N}-]+/gu)) {
    const w = m[0];
    const prev = ex.long.slice(0, m.index).trimEnd();
    const sentenceStart = prev === '' || /[.!?:]$/.test(prev);
    const proper = (/^\p{Lu}/u.test(w) && !sentenceStart) || (/\d/.test(w) && /\p{L}/u.test(w)) || (/^\p{Lu}{2,}$/u.test(w));
    if (proper) add(fold(w), 2);
  }
  return keys;
}

function matchExhibit(text, exhibits) {
  const tokens = new Set((fold(text).match(/[a-z0-9-]+/g) || []).flatMap((w) => [w, w.replace(/s$/, ''), ...w.split('-')]));
  let best = null;
  for (const ex of exhibits) {
    let score = 0;
    for (const [k, w] of exhibitKeys(ex)) if (tokens.has(k)) score += w;
    if (score >= 3 && (!best || score > best.score)) best = { ex, score };
  }
  return best && best.ex;
}

// ---------- the analyzer ----------

export function analyserLocal(texteBrut, { lang = 'fr', exhibits = [], anneeCourante = new Date().getFullYear() } = {}) {
  const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
  const L = MSG[lang] ? lang : 'fr';
  const M = MSG[L];
  const texte = String(texteBrut).slice(0, MAX_CARACTERES);
  const t = texte.replace(/[’‘]/g, "'"); // same length as texte: indices stay valid for citations
  const cite = (i) => sentenceAt(texte, i);

  const urls = findUrls(t);
  const dates = findDates(t);
  const years = findYears(t, urls);
  const quantities = findQuantities(t, urls);
  const res = {};
  const set = (id, etat, raison, citation = null, points) => {
    const c = CRITERES.find((x) => x.id === id);
    // locally, 8 and 9 are decided by word lists, not by the AI: say so in `par`
    const par = id === 'precision' || id === 'emotion' ? 'règle' : c.par;
    res[id] = { id, label: LABELS[L][id], poids: c.poids, etat, points: points ?? (etat === 'ok' ? c.poids : 0), par, raison, citation };
  };

  // 1. source
  const src = urls[0] || firstHit(SOURCE, t);
  if (src) set('source', 'ok', M.sourceOk, cite(src.index));
  else set('source', 'probleme', M.sourceNon);

  // 2. link
  if (!urls.length) set('lien', 'non_verifie', M.lienAucun);
  else {
    const bad = urls.find((u) => !checkUrl(u.raw).ok);
    if (bad) set('lien', 'probleme', M.lienKo(bad.raw), bad.raw);
    else set('lien', 'ok', M.lienOk(checkUrl(urls[0].raw).host), urls[0].raw);
  }

  // 3. author or publication date
  const pub = dates.find((d) => d.pub);
  const auteur = firstHit(AUTEUR, t);
  if (pub || auteur) set('auteur_date', 'ok', M.dateOk, cite((pub || auteur).index));
  else set('auteur_date', 'probleme', M.dateNon);

  // 4. sensational language
  const signaux = [];
  const caps = findAll(/(?<![\p{L}])\p{Lu}{7,}(?![\p{L}])/gu, texte).filter((w) => !/\d/.test(w.text));
  const capsPairs = findAll(/(?<![\p{L}])\p{Lu}{3,}(?:\s+\p{Lu}{3,})+(?![\p{L}])/gu, texte);
  const excl = findAll(/!{2,}/g, texte);
  const forts = allHits(FORT, t);
  const faibles = allHits(FAIBLE, t);
  const q = (s) => (L === 'en' ? `"${s}"` : `« ${s} »`);
  const add = (index, len, label) => { if (!signaux.some((s) => index < s.index + s.len && s.index < index + len)) signaux.push({ index, len, label }); };
  for (const c of [...caps, ...capsPairs].slice(0, 2)) add(c.index, c.text.length, M.sensCaps(c.text));
  if (excl.length) add(excl[0].index, excl[0].text.length, M.sensExcl);
  for (const f of forts) add(f.index, f.text.length, q(texte.slice(f.index, f.index + f.text.length)));
  const strong = signaux.length > 0;
  if (strong || faibles.length >= 3) {
    for (const f of faibles.slice(0, 3)) add(f.index, f.text.length, q(texte.slice(f.index, f.index + f.text.length)));
    signaux.sort((a, b) => a.index - b.index);
    set('sensationnel', 'probleme', M.sensKo(signaux.slice(0, 5).map((s) => s.label).join(', ')), cite(signaux[0].index));
  } else set('sensationnel', 'ok', M.sensOk);

  // 5. numbers agree with each other
  let conflit = null;
  for (let i = 0; i < quantities.length && !conflit; i++)
    for (let j = i + 1; j < quantities.length; j++)
      if (quantities[i].unit === quantities[j].unit && !sameValue(quantities[i].value, quantities[j].value)) { conflit = [quantities[i], quantities[j]]; break; }
  if (conflit) set('chiffres', 'probleme', M.chiffresKo(conflit[0].raw, conflit[1].raw), cite(conflit[1].index));
  else if (quantities.length) set('chiffres', 'ok', M.chiffresOk(quantities.length));
  else set('chiffres', 'non_verifie', M.chiffresAucun);

  // 6. dates are possible and in order
  const impossible = dates.find((d) => !d.valid);
  const future = [...years, ...dates].find((d) => d.y > anneeCourante);
  const pubDate = pub && Date.UTC(pub.y, pub.m - 1, pub.d);
  const apres = pub && dates.find((d) => !d.pub && d.valid && Date.UTC(d.y, d.m - 1, d.d) > pubDate);
  if (impossible) set('dates', 'probleme', M.dateImpossible(impossible.raw), cite(impossible.index));
  else if (future) set('dates', 'probleme', M.dateFuture(future.y), cite(future.index));
  else if (apres) set('dates', 'probleme', M.datePubAvant, cite(apres.index));
  else if (dates.length || years.length) set('dates', 'ok', M.datesOk);
  else set('dates', 'non_verifie', M.datesAucune);

  // 7. contradictions of meaning: needs the AI, never "ok" without it
  set('contradictions', 'non_verifie', M.contraLocal);

  // 8. precise vs vague / uncheckable claims
  const vague = firstHit(VAGUE, t);
  const inverifiables = allHits(INVERIFIABLE, t);
  if (vague) set('precision', 'probleme', M.precVague(texte.slice(vague.index, vague.index + vague.text.length)), cite(vague.index));
  else if (inverifiables.length) set('precision', 'probleme', M.precInverif(texte.slice(inverifiables[0].index, inverifiables[0].index + inverifiables[0].text.length)), cite(inverifiables[0].index));
  else if (quantities.length || dates.length || src) set('precision', 'ok', M.precOk);
  else set('precision', 'non_verifie', M.precRien);

  // 9. emotion / urgency
  const urg = firstHit(URGENCE, t);
  if (urg) set('emotion', 'probleme', M.emoKo(texte.slice(urg.index, urg.index + urg.text.length).trim()), cite(urg.index));
  else set('emotion', 'ok', M.emoOk);

  // 10. agreement with the museum's record
  const ex = matchExhibit(texte, exhibits);
  if (!ex) set('musee', 'non_verifie', M.museeAucune);
  else if (ex.fiction) set('musee', 'non_verifie', M.museeFiction(ex.title));
  else {
    const exUrls = findUrls(ex.long);
    const exQ = findQuantities(ex.long.replace(/[’‘]/g, "'"), exUrls);
    const exD = findDates(ex.long);
    const accords = [], desaccords = [];
    for (const q of quantities) {
      const same = exQ.filter((e) => e.unit === q.unit);
      if (!same.length) continue;
      if (same.some((e) => sameValue(e.value, q.value))) accords.push(q);
      else desaccords.push({ q, fiche: same.map((e) => e.raw).join(', ') });
    }
    for (const d of dates.filter((x) => !x.pub)) {
      const same = exD.filter((e) => e.y === d.y);
      if (!same.length) continue;
      if (same.some((e) => e.m === d.m && e.d === d.d)) accords.push(d);
      else desaccords.push({ q: d, fiche: same.map((e) => e.raw).join(', ') });
    }
    if (desaccords.length) set('musee', 'probleme', M.museeKo(desaccords[0].q.raw, desaccords[0].fiche), cite(desaccords[0].q.index), MUSEE.malus);
    else if (accords.length) set('musee', 'ok', M.museeOk(ex.title), cite(accords[0].index), MUSEE.bonus);
    else set('musee', 'non_verifie', M.museeSansFait(ex.title));
  }

  const criteres = CRITERES.map((c) => res[c.id]);
  const score = Math.max(0, Math.min(100, criteres.reduce((s, c) => s + c.points, 0)));
  const nonVerifies = criteres.filter((c) => c.etat === 'non_verifie').length;

  const incertain = [];
  if (!pub) incertain.push(M.incSansDate);
  for (const s of new Set(inverifiables.map((i) => cite(i.index)))) incertain.push(M.incInverif(s));
  for (const c of criteres) if (c.etat === 'non_verifie' && c.id !== 'lien') incertain.push(M.incNonVerifie(c.label, c.raison));
  if (ex && !ex.fiction) incertain.push(M.incPerimetre(ex.title));

  const t1 = typeof performance !== 'undefined' ? performance.now() : Date.now();
  return {
    score,
    niveau: niveauPour(score, nonVerifies),
    criteres_verifies: criteres.length - nonVerifies,
    criteres_non_verifies: nonVerifies,
    criteres,
    incertain: [...new Set(incertain)],
    trace: { appels_ia: 0, duree_ms: Math.max(1, Math.round(t1 - t0)), cout_usd: 0, mode: 'local', oeuvre: ex ? ex.id : null },
  };
}

export function niveauPour(score, nonVerifies) {
  if (nonVerifies > SEUILS.maxNonVerifies) return NIVEAUX.insuffisant;
  if (score >= SEUILS.fiable) return NIVEAUX.fiable;
  if (score >= SEUILS.aVerifier) return NIVEAUX.aVerifier;
  return NIVEAUX.douteux;
}
