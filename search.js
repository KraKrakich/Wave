import { get, slim } from '../lib/deezer.js';

export default async function (input) {
  const q = String((input && input.q) || '').trim();
  if (!q) return [];
  const r = await get('/search?limit=20&q=' + encodeURIComponent(q));
  return (r.data || []).filter((t) => t.preview).map(slim);
}
