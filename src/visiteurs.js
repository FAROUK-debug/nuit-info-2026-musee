// Visitor exhibits from team B's API (validated by a human in the DocAgent workshop).
// They come from the network: every field is checked here, anything odd is dropped.
const text = (v, max) => (typeof v === 'string' && v.trim() && v.length <= max ? v.trim() : null);

export function cleanVisitor(x, takenIds) {
  const id = text(x?.id, 80);
  if (!id || !/^[a-z0-9-]+$/.test(id) || takenIds.has(id)) return null;
  const title = text(x.title, 120), short = text(x.short, 160), long = text(x.long, 2000), label = text(x.source?.label, 200);
  const year = Number.isInteger(x.year) && x.year >= 2006 && x.year <= 2046 ? x.year : null;
  if (!title || !short || !long || !label || !year) return null;
  const alt = text(x.alt, 300);
  // Only images served by our own API, and only with a description
  const image = alt && typeof x.image === 'string' && /^\/api\/musee\/images\/[\w-]+\.(webp|png|jpe?g)$/.test(x.image) ? x.image : null;
  const url = typeof x.source?.url === 'string' && /^https?:\/\/[^\s"<>]+$/.test(x.source.url) ? x.source.url : null;
  return {
    id, room: 'temporaire', year, title, short, long, image, model: null, alt: image ? alt : '',
    source: { label, url }, fiction: x.fiction === true, origine: 'visiteur', valide_le: text(x.valide_le, 40),
  };
}

export async function loadVisitorExhibits(exhibits) {
  try {
    const r = await fetch('/api/musee/oeuvres', { signal: AbortSignal.timeout(2000) });
    if (!r.ok) return;
    const list = await r.json();
    if (!Array.isArray(list)) return;
    const taken = new Set(exhibits.map((e) => e.id));
    for (const x of list.slice(0, 50)) {
      const e = cleanVisitor(x, taken);
      if (e) { exhibits.push(e); taken.add(e.id); }
    }
  } catch { /* no API (dev, offline): the museum runs on exhibits.json alone */ }
}
