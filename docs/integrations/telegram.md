# Telegram

## Setup
1. Create a bot with @BotFather and set `TELEGRAM_BOT_TOKEN`.
2. Development: `docker compose --profile telegram-polling up`.
3. Production: set `TELEGRAM_WEBHOOK_URL` (public HTTPS, ending `/api/v1/integrations/telegram/webhook`) and a
   random `TELEGRAM_WEBHOOK_SECRET`, then run `python -m scripts.telegram_set_webhook`.

Never run polling and a webhook for the same bot.

## Behaviour
- Only private chats are handled. Messages are stored, and unknown users become a client plus a lead.
- Phone linking uses only the sender's **own** shared contact. Possible duplicates are flagged, not merged.
- Every client message is escalated to the assigned employee, or to managers. AI auto-reply is **not** wired.
- Employees reply with `POST /api/v1/conversations/{id}/messages`.
- Property sharing and media upload exist as service code (`send_property`) without an API endpoint yet.

## Limits to respect
- A bot **cannot start** a private chat. The client must press Start first (share a `t.me/<bot>` link).
- Users can block the bot; sends then fail. `telegram_blocked_at` exists but is not yet set automatically.
- Text is limited to 4096 characters, photo captions to 1024; there are send rate limits.
- To give staff Telegram notifications, their `users.telegram_chat_id` must be set. There is no linking flow yet.
  `TELEGRAM_STAFF_CHAT_ID` is reserved and not used yet.
- Check that your hosting can reach `api.telegram.org`; access from Iran is often restricted.
