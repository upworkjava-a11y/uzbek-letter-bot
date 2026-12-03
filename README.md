# Uzbek Letter Converter Bot

Telegram bot that converts Uzbek Latin letters:

| From | To |
|------|----|
| Sh / SH / sh | Ş / Ş / ş |
| Ch / CH / ch | Ç / Ç / ç |
| Oʻ / O' / o‘ | Ö / ö |
| Gʻ / G' / g‘ | Ğ / ğ |

Supports: **text**, **photo/image (OCR → text)**, **PDF**, **DOCX**, **HTML**, **JSON**.

Photos: extract text with OCR → convert letters → reply with **text** (image is not redrawn).

## Examples

```
Oʻzbekistonning yangi shaharlari va chiroyli gʻoyalar
→ Özbekistonning yangi şaharlari va çiroyli ğoyalar

o‘qituvchi shahar chiroy g‘oya
→ öqituvçi şahar çiroy ğoya
```


## Setup (local)

1. Open Telegram → [@BotFather](https://t.me/BotFather) → `/newbot` → copy token  
2. In this folder:

```bash
cd uzbek_letter_bot
pip install -r requirements.txt
copy .env.example .env
# edit .env → set BOT_TOKEN=...
python -m bot.main
```

3. Open your bot in Telegram → `/start` → send text or a file.

## Deploy (Render free)

Uses a **free Web Service** (workers are paid). On Render the bot runs in **webhook** mode automatically when `RENDER_EXTERNAL_URL` is set.

1. Push this repo to GitHub  
2. [Render Dashboard](https://dashboard.render.com) → **New** → **Blueprint** → select this repo (`render.yaml`)  
   Or **New** → **Web Service** → connect the repo  
3. Plan: **Free**  
4. Set secret env var **`BOT_TOKEN`** (from BotFather)  
5. Health check path: `/healthcheck`  
6. Deploy  

Notes: free instances sleep after ~15 minutes idle (first message after sleep can take ~1 minute). SQLite `data/` is ephemeral on free (no persistent disk). OCR may be tight on 512 MB RAM.

## Commands

- `/start` — welcome (saves user)  
- `/help` — how it works  
- `/map` — letter map  
- `/stop` — opt out of future broadcasts  
- `/stats` — **admin only**: total / active (N days) / opted-out counts  

Set in `.env`:
```
ADMIN_IDS=your_telegram_numeric_id
ACTIVE_DAYS=30
```
Get your id from [@userinfobot](https://t.me/userinfobot).

## Tests

```bash
cd uzbek_letter_bot
pytest -q
```
