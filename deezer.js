import { fetch } from 'sdk';

export async function get(path) {
  const res = await fetch('https://api.deezer.com' + path);
  if (!res.ok) throw new Error('Deezer: ' + res.status);
  return res.json();
}

export function slim(t) {
  return {
    id: t.id,
    title: t.title,
    artist: t.artist ? t.artist.name : '',
    dur: t.duration || 0,
    thumb: t.album ? (t.album.cover_medium || '') : '',
    preview: t.preview || '',
  };
}
