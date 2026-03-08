# Perplexity Sonar Telegram Bot

Talk to Perplexity AI through Telegram — with real-time web search, conversation memory, and a customizable system prompt.

## Features

- **Real-time web search** — answers are grounded in live internet data via Perplexity Sonar
- **Conversation memory** — remembers context within a chat session (configurable depth)
- **Auto-cleanup** — old conversations expire after 24 hours
- **Multiple models** — switch between `sonar` (fast), `sonar-pro` (better), or `sonar-reasoning-pro` (deep reasoning)
- **Access control** — optionally restrict to specific Telegram user IDs
- **Custom system prompt** — make it an ops assistant, research bot, or anything else
- **Source citations** — includes URLs when Perplexity returns sources
- **Docker ready** — one command to deploy

## Quick Setup (5 minutes)

### 1. Get your API keys

**Telegram Bot Token:**
1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot`
3. Follow the prompts (give it a name like "KMJZ Assistant")
4. Copy the token BotFather gives you

**Perplexity API Key:**
1. Go to [perplexity.ai/settings/api](https://www.perplexity.ai/settings/api)
2. Generate a new API key
3. Add credits to your API account (separate from Pro subscription)

### 2. Clone and configure

```bash
git clone https://github.com/joshuamedina-cmd/perplexity-telegram-bot.git
cd perplexity-telegram-bot
cp .env.example .env
```

Edit `.env` with your keys:
```
TELEGRAM_BOT_TOKEN=your_token_here
PERPLEXITY_API_KEY=your_key_here
```

### 3. Run it

**Option A: Docker (recommended for always-on)**
```bash
docker compose up -d
```

**Option B: Python directly**
```bash
pip install -r requirements.txt
python bot.py
```

### 4. Open Telegram and message your bot

That's it. Send any message and get AI-powered answers with web search.

## Configuration

All settings are environment variables (set in `.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | (required) | From @BotFather |
| `PERPLEXITY_API_KEY` | (required) | From perplexity.ai/settings/api |
| `SONAR_MODEL` | `sonar-pro` | `sonar`, `sonar-pro`, or `sonar-reasoning-pro` |
| `MAX_HISTORY` | `20` | Number of message exchanges to remember |
| `ALLOWED_USERS` | (empty) | Comma-separated Telegram user IDs (empty = anyone) |
| `SYSTEM_PROMPT` | General assistant | Customize the bot's personality and expertise |

## Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/clear` | Reset conversation history |
| `/model` | Show current model and memory stats |
| `/help`  | Usage tips |

## Deployment Options

### Railway (easiest cloud hosting)
1. Push this repo to GitHub
2. Go to [railway.app](https://railway.app), create new project from GitHub
3. Add your env vars in the Railway dashboard
4. Deploy — it runs 24/7

### Any VPS (DigitalOcean, Linode, etc.)
```bash
ssh your-server
git clone https://github.com/joshuamedina-cmd/perplexity-telegram-bot.git
cd perplexity-telegram-bot
cp .env.example .env
# edit .env with your keys
docker compose up -d
```

### Render.com (free tier available)
1. Connect GitHub repo at [render.com](https://render.com)
2. Create a new "Background Worker"
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `python bot.py`
5. Add env vars in dashboard

## Security

- **Lock it down:** Set `ALLOWED_USERS` to your Telegram user ID so only you can use it. Find your ID by messaging [@userinfobot](https://t.me/userinfobot) on Telegram.
- **API costs:** Each message costs Perplexity API credits. Restricting users prevents unexpected bills.
- **Never commit `.env`** — it's in `.gitignore` by default.

## License

MIT
