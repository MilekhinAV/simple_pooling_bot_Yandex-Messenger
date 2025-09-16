from time import sleep
from requests import post
import os
import sys
import json

UPDATES_URL = "https://botapi.messenger.yandex.net/bot/v1/messages/getUpdates"  # URL для получения обновлений
SEND_TEXT_URL = "https://botapi.messenger.yandex.net/bot/v1/messages/sendText/"  # URL для отправки текста

# Токен берем из переменной окружения YABOT_TOKEN
TOKEN = os.getenv("YABOT_TOKEN", "УКАЖИТЕ ТОКЕН БОТА")

# В заголовке указываем токен бота
HEADERS = {
    # Для Яндекс.Мессенджера требуется префикс "OAuth "
    "Authorization": f"OAuth {TOKEN}",
    "Content-Type": "application/json",
}

def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return None

def _debug_log_response(resp):
    body = _safe_json(resp)
    if body is None:
        print(f"[DEBUG] HTTP {resp.status_code}, non-JSON body:")
        print(resp.text)
    else:
        print(f"[DEBUG] HTTP {resp.status_code}, JSON body:")
        print(json.dumps(body, ensure_ascii=False, indent=2))

# Функция которая периодически запрашивает наличие новых сообщений для бота. В качестве аргумента передаем функцию
# которая будет вызвана при получении новых сообщений
def start_pooling(bot_fn):
    #  Запускаем цикл постоянных запросов на новые сообщения
    last_update_id = -1

    while True:
        # Запрашиваем новые сообщения. Будут получены сообщения только с ID на 1 больше последнего полученного сообщения
        request_body = {'limit': 100, 'offset': last_update_id + 1}

        try:
            response = post(UPDATES_URL, json=request_body, headers=HEADERS, timeout=15)
        except Exception as e:
            print(f"[ERROR] Network error while calling getUpdates: {e}")
            sleep(2)
            continue

        if not response.ok:
            print("[ERROR] getUpdates returned non-OK status")
            _debug_log_response(response)
            sleep(2)
            continue

        payload = _safe_json(response)
        if payload is None:
            print("[ERROR] getUpdates responded with non-JSON body")
            _debug_log_response(response)
            sleep(2)
            continue

        # Безопасно достаем updates
        updates = payload.get('updates')
        if updates is None:
            print("[ERROR] 'updates' key not found in response")
            _debug_log_response(response)
            sleep(2)
            continue

        if len(updates) > 0:
            # Для последующих запросов цикла сохраняем ID последнего сообщения
            try:
                last_update_id = int(updates[-1]['update_id'])
            except Exception as e:
                print(f"[ERROR] Can't parse update_id: {e}")
                _debug_log_response(response)
                sleep(2)
                continue

            # Для каждого сообщения вызываем функцию которая будет обрабатывать это сообщение
            for update in updates:
                print(update)  # Выводим в командную строку полученное обновление
                try:
                    bot_fn(update)
                except Exception as e:
                    print(f"[ERROR] Bot function failed: {e}")
        sleep(1)  # Ждем 1 секунду прежде чем повторить цикл

# Функция которая будет отправлять сообщения от имени бота
def send_text(update):
    # В тело запроса для отправки сообщения добавляем исходный текст сообщения
    request_body = {'text': 'Вы написали: ' + update.get('text', '')}

    chat = update.get('chat') or {}
    chat_type = chat.get('type')
    if chat_type == 'group':  # Если исходное сообщение отправлено в групповой чат, то отвечаем в него
        request_body.update({'chat_id': chat.get('id')})
    elif chat_type == 'private':  # Если сообщение отправлено персонально боту, то отвечаем лично
        from_user = update.get('from') or {}
        if 'login' in from_user:
            request_body.update({'login': from_user['login']})

    try:
        resp = post(SEND_TEXT_URL, json=request_body, headers=HEADERS, timeout=15)
        if not resp.ok:
            print("[ERROR] sendText returned non-OK status")
            _debug_log_response(resp)
    except Exception as e:
        print(f"[ERROR] Network error while calling sendText: {e}")

# Функция бота, которая вызывается каждый раз при получении новых обновлений
def bot(update):
    send_text(update)  # В нашем примере мы отправляем текст при новых обновлениях

if __name__ == '__main__':
    if not TOKEN:
        print("[FATAL] Переменная окружения YABOT_TOKEN не установлена.")
        print("Экспортируйте токен и запустите снова, например:\nexport YABOT_TOKEN='y0_...' && python simple_pooling_bot/bot.py")
        sys.exit(1)
    start_pooling(bot)  # Запускаем функцию получения новых обновлений
