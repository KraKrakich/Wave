import { get, slim } from '../lib/deezer.js';

const SOURCES = ['chart', 'tiktok', 'christmas', 'new year', 'sped up',
  'lo-fi', 'russian pop', 'remix', 'viral', 'hits'];

export default async function () {
  const src = SOURCES[Math.floor(Math.random() * SOURCES.length)];
  const r = src === 'chart'
    ? await get('/chart/0/tracks?limit=100')
    : await get('/search?limit=50&q=' + encodeURIComponent(src));
  const list = (r.data || []).filter((t) => t.preview);
  if (!list.length) throw new Error('empty');
  return slim(list[Math.floor(Math.random() * list.length)]);
}
