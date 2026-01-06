# 🔵 Base Whale Tracker

A free Telegram bot that alerts you when whales move ETH and buy memecoins on Base chain (EVM compatible). Track whale wallets and get notified of their token purchases!

## Setup Instructions

### Step 1: Get Your API Keys

**Telegram Bot Token:**
1. Open Telegram, search for `@BotFather`
2. Send `/newbot`
3. Enter name: `Base Whale Tracker`
4. Enter username: `yourname_base_whale_bot`
5. Copy the token

**Get Your Chat ID:**
1. Search for `@userinfobot` on Telegram
2. Send `/start`
3. Copy your ID number

**Basescan API Key:**
1. Go to https://basescan.org/register
2. Create account
3. Go to https://basescan.org/myapikey
4. Create new key

### Step 2: Create GitHub Repository

1. Go to https://github.com/new
2. Name: `base-whale-tracker`
3. Keep it **Public**
4. Don't initialize with anything
5. Click "Create repository"

### Step 3: Push Code to GitHub

Open terminal in this folder and run:

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/base-whale-tracker.git
git push -u origin main
```

### Step 4: Create GitHub Token

1. Go to https://github.com/settings/tokens
2. Generate new token (classic)
3. Check `repo` scope
4. Copy the token

### Step 5: Add Secrets to GitHub

Go to your repo → Settings → Secrets and variables → Actions

Add these 4 secrets:
- `TELEGRAM_TOKEN` - Your bot token
- `CHAT_ID` - Your chat ID
- `BASESCAN_API_KEY` - Your Basescan key
- `GH_TOKEN` - Your GitHub token

### Step 6: Create Data Branch

```bash
git checkout -b data
echo "[]" > seen_txns.json
git add seen_txns.json
git commit -m "Init seen txns"
git push origin data
git checkout main
```

### Step 7: Test It

1. Go to GitHub → Actions tab
2. Click "Base Whale Tracker"
3. Click "Run workflow"
4. Check your Telegram!

## Features

✅ **ETH Transfer Tracking** - Alerts for large ETH movements ($50k+)
✅ **Memecoin Purchase Tracking** - Detects when whales buy tokens ($1k+)
✅ **Token Information** - Shows token name, symbol, and USD value
✅ **DEX Detection** - Identifies swaps on Aerodrome, Uniswap, etc.
✅ **EVM Compatible** - Works on Base chain (EVM-based)

## Customize

- Edit `wallets.json` to add/remove whale addresses
- Change `MIN_VALUE_USD` in `tracker.py` to adjust ETH alert threshold (default: $50k)
- Change `MIN_TOKEN_VALUE_USD` in `tracker.py` to adjust memecoin alert threshold (default: $1k)
- Edit cron in `.github/workflows/whale.yml` to change frequency

## Free Forever

✅ Basescan API - Free
✅ Telegram Bot - Free
✅ GitHub Actions - Free (public repo)
✅ CoinGecko - Free
