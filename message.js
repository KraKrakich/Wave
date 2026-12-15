import { api } from 'sdk';
import { APP_URL } from '../lib/config.js';

export default async function (message) {
  const chat_id = message.chat.id;
  if (!APP_URL) {
    await api.sendMessage({
      chat_id,
      text: 'Приложение ещё не подключено: впиши адрес в tgcloud/lib/config.js и сделай push.',
    });
    return;
  }
  await api.sendMessage({
    chat_id,
    text: '🎅 Найди песню для Тайного Санты',
    reply_markup: { inline_keyboard: [[{ text: 'Открыть wave', web_app: { url: APP_URL } }]] },
  });
}
