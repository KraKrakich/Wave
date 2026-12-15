import { api, BotApiError, EndpointError } from 'sdk';
import { get } from '../lib/deezer.js';

export default async function (input, ctx) {
  const id = Number(input && input.id);
  if (!id) throw new EndpointError('Не указан трек');
  // ссылка на превью живёт недолго, поэтому берём свежую
  const t = await get('/track/' + id);
  if (!t.preview) throw new EndpointError('У этого трека нет отрывка');
  try {
    await api.sendAudio({
      chat_id: ctx.initData.user.id,
      audio: t.preview,
      title: t.title,
      performer: t.artist ? t.artist.name : '',
      duration: 30,
    });
  } catch (e) {
    if (e instanceof BotApiError) {
      throw new EndpointError('Открой чат с ботом и нажми Start');
    }
    throw e;
  }
  return { ok: true };
}
