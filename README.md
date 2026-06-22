# Fuel Telegram Bot v1

Простой Telegram-бот для сбора заявок на бензин АИ-92 и АИ-95.

## Что умеет версия 1

- Показывает цену на АИ-92 и АИ-95
- Принимает заявку: тип топлива, литры, город/район, телефон
- Сохраняет заявки в SQLite
- Отправляет новую заявку админу в Telegram
- Показывает пользователю его последние заказы

## Установка

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Mac/Linux:

```bash
source venv/bin/activate
```

Установить зависимости:

```bash
pip install -r requirements.txt
```

Создать файл `.env` рядом с `bot.py` по примеру `.env.example`:

```env
BOT_TOKEN=токен_из_BotFather
ADMIN_CHAT_ID=ваш_telegram_id
PRICE_92=58
PRICE_95=62
SHOP_NAME=Fuel Bot
```

Запуск:

```bash
python bot.py
```

## Как создать бота

1. Откройте Telegram
2. Найдите `@BotFather`
3. Отправьте `/newbot`
4. Укажите имя бота
5. Укажите username, который заканчивается на `bot`
6. Скопируйте токен в `.env`

## Как узнать ADMIN_CHAT_ID

Самый простой способ — написать боту `@userinfobot`, он покажет ваш Telegram ID.

## Важно

Это версия без онлайн-оплаты. Бот только собирает заявки.
Перед реальной продажей топлива нужно настроить документы, чеки, поставщика, качество топлива и юридическую схему.
