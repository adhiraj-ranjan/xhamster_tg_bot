# xHamster Telegram Bot

A Telegram bot that extracts direct video links from xHamster URLs, with a channel membership gate.

## Project Structure

```
.
├── bot.py           # Main bot logic
├── config.json      # All configuration (tokens, messages, channel info)
├── requirements.txt # Python dependencies
└── README.md
```

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure `config.json`

| Key | Description |
|-----|-------------|
| `BOT_TOKEN` | Your bot token from [@BotFather](https://t.me/BotFather) |
| `REQUIRED_CHANNEL` | Channel username with `@`, e.g. `@mychannel` |
| `REQUIRED_CHANNEL_ID` | Numeric channel ID (negative number), e.g. `-1001234567890` |
| `MESSAGES.channel_link` | Full `https://t.me/...` invite link for the Join button |

#### How to get your channel ID
1. Forward any message from the channel to [@userinfobot](https://t.me/userinfobot)  
2. It will show the numeric ID (starts with `-100…`)

#### Make the bot an admin of the required channel
The bot **must be an administrator** of `REQUIRED_CHANNEL` so it can call
`getChatMember` to verify user subscriptions.

### 3. Run the bot
```bash
python bot.py
```

## Flow

```
User sends link
      │
      ▼
Is it a valid xHamster URL?
   No  → "Invalid URL" message
   Yes ↓
Is user a channel member?
   No  → "Join channel" button
   Yes ↓
yt-dlp extracts direct link
      │
      ▼
Bot replies with direct URL
```

## Notes
- The bot uses `yt-dlp` in **no-download** mode (`skip_download=True`) — it only
  extracts the direct streaming URL; nothing is saved to disk.
- Direct links are typically temporary/signed URLs. Users should open them
  immediately after receiving.
- Keep `config.json` out of version control (add it to `.gitignore`).
