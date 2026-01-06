import asyncio
import aiohttp
import json
import os
from telegram import Bot

# Load from environment variables
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
BASESCAN_API_KEY = os.environ.get("BASESCAN_API_KEY")

# Minimum USD value to alert
MIN_VALUE_USD = 50000  # $50k+ for ETH transfers
MIN_TOKEN_VALUE_USD = 1000  # $1k+ for token purchases (memecoins are usually smaller)

# Known DEX addresses on Base
DEX_ADDRESSES = {
    "0x940181a94a35a4569e4529a3cdfb74e38fd98631": "Aerodrome",
    "0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24": "Uniswap V3",
    "0x2626664c2603336e57b271c5c0b26f421741e481": "Uniswap V2",
    "0x6bded42c6da8fbf0d2ba55b2fa120c5e0c8d7891": "Uniswap V2",
}

# Load whale wallets
with open("wallets.json", "r") as f:
    data = json.load(f)
    WHALE_WALLETS = {w["address"].lower(): w["label"] for w in data["wallets"]}

bot = Bot(token=TELEGRAM_TOKEN)


async def get_eth_price():
    url = "https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            data = await resp.json()
            return data["ethereum"]["usd"]


async def get_token_price(token_address: str):
    """Get token price from CoinGecko (if available)"""
    try:
        # Try CoinGecko token API
        url = f"https://api.coingecko.com/api/v3/simple/token_price/base?contract_addresses={token_address}&vs_currencies=usd"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if token_address.lower() in data:
                        return data[token_address.lower()]["usd"]
    except:
        pass
    return None


async def get_token_info(token_address: str):
    """Get token name, symbol, and decimals from Basescan"""
    url = "https://api.basescan.org/api"
    params = {
        "module": "token",
        "action": "tokeninfo",
        "contractaddress": token_address,
        "apikey": BASESCAN_API_KEY,
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            data = await resp.json()
            if data.get("status") == "1" and data.get("result"):
                return data["result"][0]
    return None


async def get_latest_transactions(wallet: str):
    """Get latest ETH transactions"""
    url = "https://api.basescan.org/api"
    params = {
        "module": "account",
        "action": "txlist",
        "address": wallet,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 10,
        "sort": "desc",
        "apikey": BASESCAN_API_KEY,
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            data = await resp.json()
            return data.get("result", [])


async def get_latest_token_transfers(wallet: str):
    """Get latest ERC-20 token transfers"""
    url = "https://api.basescan.org/api"
    params = {
        "module": "account",
        "action": "tokentx",
        "address": wallet,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 20,
        "sort": "desc",
        "apikey": BASESCAN_API_KEY,
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            data = await resp.json()
            return data.get("result", [])


def get_wallet_label(address: str) -> str:
    return WHALE_WALLETS.get(address.lower(), f"{address[:8]}...{address[-6:]}")


async def format_eth_alert(tx: dict, eth_price: float):
    value_eth = int(tx["value"]) / 10**18
    value_usd = value_eth * eth_price

    from_label = get_wallet_label(tx["from"])
    to_label = get_wallet_label(tx["to"])

    if tx["from"].lower() in WHALE_WALLETS:
        direction = "🔴 OUTFLOW"
    else:
        direction = "🟢 INFLOW"

    return f"""
🔵 *BASE WHALE ALERT* {direction}

💰 *{value_eth:,.2f} ETH* (${value_usd:,.0f})

📤 From: *{from_label}*
📥 To: *{to_label}*

🔗 [View on Basescan](https://basescan.org/tx/{tx['hash']})
"""


async def format_token_alert(tx: dict, token_info: dict = None, token_price: float = None):
    """Format alert for token transfers (memecoin purchases)"""
    token_address = tx.get("contractAddress", "").lower()
    decimals = int(tx.get("tokenDecimal", "18"))
    value_raw = int(tx.get("value", "0"))
    value_token = value_raw / (10 ** decimals)
    
    from_label = get_wallet_label(tx["from"])
    to_label = get_wallet_label(tx["to"])
    
    # Determine if this is a purchase (inflow to whale wallet)
    is_purchase = tx["to"].lower() in WHALE_WALLETS
    
    # Get token symbol and name
    token_symbol = tx.get("tokenSymbol", "UNKNOWN")
    token_name = tx.get("tokenName", "Unknown Token")
    
    if token_info:
        token_symbol = token_info.get("symbol", token_symbol)
        token_name = token_info.get("name", token_name)
    
    # Calculate USD value
    value_usd_str = "?"
    if token_price:
        value_usd = value_token * token_price
        value_usd_str = f"${value_usd:,.0f}"
    elif token_address == "0x4200000000000000000000000000000000000006":  # WETH
        eth_price = await get_eth_price()
        value_usd = value_token * eth_price
        value_usd_str = f"${value_usd:,.0f}"
    
    # Check if from/to is a DEX
    dex_from = DEX_ADDRESSES.get(tx["from"], None)
    dex_to = DEX_ADDRESSES.get(tx["to"], None)
    
    direction_emoji = "🟢" if is_purchase else "🔴"
    direction_text = "BUYING" if is_purchase else "SELLING"
    
    alert = f"""
{direction_emoji} *MEMECOIN ALERT* {direction_text}

🪙 *{value_token:,.2f} {token_symbol}* ({value_usd_str})
📛 *{token_name}*

📤 From: *{from_label}*"""
    
    if dex_from:
        alert += f" ({dex_from})"
    
    alert += f"\n📥 To: *{to_label}*"
    
    if dex_to:
        alert += f" ({dex_to})"
    
    alert += f"\n\n🔗 [View on Basescan](https://basescan.org/tx/{tx['hash']})"
    alert += f"\n🪙 [Token](https://basescan.org/token/{tx.get('contractAddress', '')})"
    
    return alert


async def load_seen_txns():
    try:
        with open("seen_txns.json", "r") as f:
            return set(json.load(f))
    except FileNotFoundError:
        return set()


async def save_seen_txns(seen: set):
    with open("seen_txns.json", "w") as f:
        json.dump(list(seen), f)


async def main():
    print("🔵 Base Whale Tracker Starting...")
    print("📊 Tracking ETH transfers + Memecoin purchases...")

    seen_txns = await load_seen_txns()
    eth_price = await get_eth_price()
    print(f"ETH Price: ${eth_price:,.2f}")

    alerts_sent = 0
    token_cache = {}  # Cache token info to avoid repeated API calls

    for wallet_address in WHALE_WALLETS.keys():
        label = WHALE_WALLETS[wallet_address]
        print(f"Checking {label}...")

        try:
            # Check ETH transactions
            txns = await get_latest_transactions(wallet_address)

            for tx in txns:
                if tx["hash"] in seen_txns:
                    continue

                value_eth = int(tx["value"]) / 10**18
                value_usd = value_eth * eth_price

                if value_usd >= MIN_VALUE_USD:
                    alert = await format_eth_alert(tx, eth_price)
                    await bot.send_message(
                        chat_id=CHAT_ID, text=alert, parse_mode="Markdown"
                    )
                    print(f"ETH Alert sent: {value_eth:.2f} ETH (${value_usd:,.0f})")
                    alerts_sent += 1

                seen_txns.add(tx["hash"])

            await asyncio.sleep(0.5)

            # Check token transfers (memecoins)
            token_txns = await get_latest_token_transfers(wallet_address)

            for tx in token_txns:
                tx_hash = tx.get("hash", "")
                if tx_hash in seen_txns:
                    continue

                token_address = tx.get("contractAddress", "").lower()
                
                # Skip WETH and stablecoins (focus on memecoins)
                if token_address in [
                    "0x4200000000000000000000000000000000000006",  # WETH
                    "0xd9aaec86b65d86f6a7b5b1b0c42ffa531710b6ca",  # USDbC
                    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",  # USDC
                ]:
                    seen_txns.add(tx_hash)
                    continue

                # Get token info (with caching)
                if token_address not in token_cache:
                    token_info = await get_token_info(token_address)
                    token_cache[token_address] = token_info
                    await asyncio.sleep(0.2)  # Rate limiting
                else:
                    token_info = token_cache[token_address]

                # Calculate token value
                decimals = int(tx.get("tokenDecimal", "18"))
                value_raw = int(tx.get("value", "0"))
                value_token = value_raw / (10 ** decimals)

                # Get token price
                token_price = None
                if token_info:
                    token_price = await get_token_price(token_address)
                    await asyncio.sleep(0.2)  # Rate limiting

                # Calculate USD value
                value_usd = None
                if token_price:
                    value_usd = value_token * token_price
                elif token_address == "0x4200000000000000000000000000000000000006":  # WETH
                    value_usd = value_token * eth_price

                # Alert on purchases (inflow) or large sales
                is_purchase = tx["to"].lower() in WHALE_WALLETS
                should_alert = False

                if is_purchase:
                    # Alert on any purchase above threshold
                    if value_usd and value_usd >= MIN_TOKEN_VALUE_USD:
                        should_alert = True
                    elif not value_usd and value_token > 0:  # Unknown price, alert anyway
                        should_alert = True
                else:
                    # Alert on large sales
                    if value_usd and value_usd >= MIN_TOKEN_VALUE_USD * 5:
                        should_alert = True

                if should_alert:
                    alert = await format_token_alert(tx, token_info, token_price)
                    await bot.send_message(
                        chat_id=CHAT_ID, text=alert, parse_mode="Markdown"
                    )
                    token_symbol = tx.get("tokenSymbol", "TOKEN")
                    print(f"Token Alert sent: {value_token:,.2f} {token_symbol} (${value_usd:,.0f if value_usd else '?'})")
                    alerts_sent += 1

                seen_txns.add(tx_hash)

            await asyncio.sleep(0.5)

        except Exception as e:
            print(f"Error checking {label}: {e}")
            import traceback
            traceback.print_exc()

    await save_seen_txns(seen_txns)
    print(f"Done! Sent {alerts_sent} alerts.")


if __name__ == "__main__":
    asyncio.run(main())
