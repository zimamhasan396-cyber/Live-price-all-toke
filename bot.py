import re
import ast
import operator
import time
import requests
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json
import os
BOT_TOKEN = "9210824415:AAEo7fTjKIDDcSmm8RmaamXm74Cib6l2qYw"
ADMIN_ID = 7963916064

PER_SEARCH_REWARD = 0.0001
REF_MIN_SEARCHES = 500
REF_BONUS_REWARD = 0.01
MIN_WITHDRAW = 0.1
COOLDOWN_SEC = 86400
SETTINGS = {"earn_on": True, "wd_on": True}
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

GROUP_SEARCH_REWARD = 0.00015
EARNING_GROUPS = set()
BANNED_USERS = set()
bot = telebot.TeleBot(BOT_TOKEN)
USERS_DB = {}
DATA_FILE = "/data/bot_data.json"

def load_data():
    global USERS_DB, SETTINGS, BANNED_USERS
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            USERS_DB = {int(k): v for k, v in data.get("users", {}).items()}
            SETTINGS.update(data.get("settings", {}))
            BANNED_USERS = set(data.get("banned", []))

def save_data():
    os.makedirs("/data", exist_ok=True)
    with open(DATA_FILE, "w") as f:
        json.dump({
            "users": USERS_DB,
            "settings": SETTINGS,
            "banned": list(BANNED_USERS)
        }, f)

load_data()
COIN_MAP = {
    "btc": "bitcoin", "bitcoin": "bitcoin", "eth": "ethereum", "ethereum": "ethereum",
    "Gram": "the-open-network", "grm": "gram-2", "sol": "solana", "solana": "solana",
    "bnb": "binancecoin", "xrp": "ripple", "doge": "dogecoin", "not": "notcoin",
    "dogs": "dogs-2", "trx": "tron", "usdt": "tether"
}

FIAT_SYMBOLS = {
    "usd": "$", "bdt": "৳", "idr": "Rp ", "inr": "₹", "pkr": "Rs ",
    "rub": "₽", "eur": "€", "gbp": "£", "aed": "AED ", "sar": "SAR ",
    "try": "₺", "vnd": "₫", "php": "₱", "ngn": "₦"
}

INBOX_BUTTONS = {
    "₿ Bitcoin (BTC)": "bitcoin", "Ξ Ethereum (ETH)": "ethereum",
    "💎 Toncoin (Gram)": "the-open-network", "🪙 Grm (GRM)": "gram-2",
    "◎ Solana (SOL)": "solana", "🔶 BNB (BNB)": "binancecoin",
    "✕ XRP (XRP)": "ripple", " Dogecoin (DOGE)": "dogecoin",
    "Notcoin (NOT)": "notcoin", "🐶 DOGS (DOGS)": "dogs-2",
    " TRON (TRX)": "tron", "💵 Tether (USDT)": "tether"
}

def get_user(uid, ref_id=None):
    if uid not in USERS_DB:
        valid_ref = ref_id if (ref_id and ref_id != uid and ref_id in USERS_DB) else None
        USERS_DB[uid] = {"bal": 0.0, "searches": 0, "ref_by": valid_ref, "ref_paid": False, "refs": 0, "last_wd": 0}
        if valid_ref:
            USERS_DB[valid_ref]["refs"] += 1
    return USERS_DB[uid]

def reward_inbox_search(uid):
    def is_user_admin(chat_id, user_id):
  try:
    member = bot.get_chat_member(chat_id, user_id)
    return member.status in ("administrator", "creator")
  except Exception:
    return False


def is_bot_admin(chat_id):
  try:
    me = bot.get_me().id
    member = bot.get_chat_member(chat_id, me)
    return member.status == "administrator"
  except Exception:
    return False


def get_group_earn_markup(chat_id):
  markup = InlineKeyboardMarkup()
  bot_admin = is_bot_admin(chat_id)
  earn_on = chat_id in EARNING_GROUPS

  if not bot_admin:
    btn = InlineKeyboardButton(
        "Promote Bot to Admin (OFF)", callback_data=f"gearn_toggle:{chat_id}"
    )
  elif earn_on:
    btn = InlineKeyboardButton(
        "Group Earning: ON ($0.00015)", callback_data=f"gearn_toggle:{chat_id}"
    )
  else:
    btn = InlineKeyboardButton(
        "Group Earning: OFF (Tap to ON)", callback_data=f"gearn_toggle:{chat_id}"
    )

  markup.add(btn)
  return markup


@bot.message_handler(commands=["groupearn"])
def cmd_group_earn(m):
  if m.chat.type not in ("group", "supergroup"):
    return
  if not is_user_admin(m.chat.id, m.from_user.id):
    bot.reply_to(m, "Admin or owner only.")
    return

  bot.send_message(
      m.chat.id,
      "Group Search Earning: $0.00015 per search.",
      reply_markup=get_group_earn_markup(m.chat.id),
  )


@bot.callback_query_handler(func=lambda c: c.data.startswith("gearn_toggle:"))
def handle_group_earn_toggle(c):
  chat_id = int(c.data.split(":")[1])

  if not is_user_admin(chat_id, c.from_user.id):
    bot.answer_callback_query(c.id, "Admin or owner only.", show_alert=True)
    return

  if not is_bot_admin(chat_id):
    EARNING_GROUPS.discard(chat_id)
    bot.answer_callback_query(
        c.id, "Promote the bot to admin first.", show_alert=True
    )
    try:
      bot.edit_message_reply_markup(
          chat_id,
          c.message.message_id,
          reply_markup=get_group_earn_markup(chat_id),
      )
    except Exception:
      pass
    return

  if chat_id in EARNING_GROUPS:
    EARNING_GROUPS.remove(chat_id)
    bot.answer_callback_query(c.id, "Group earning OFF.")
  else:
    EARNING_GROUPS.add(chat_id)
    bot.answer_callback_query(c.id, "Group earning ON.")

  try:
    bot.edit_message_reply_markup(
        chat_id,
        c.message.message_id,
        reply_markup=get_group_earn_markup(chat_id),
    )
  except Exception:
    pass
    u = get_user(uid)
    if not SETTINGS.get("earn_on", True):
  return
    u["bal"] = round(u["bal"] + PER_SEARCH_REWARD, 6)
    save_data()
    u["searches"] += 1
    if u["ref_by"] and not u["ref_paid"] and u["searches"] >= REF_MIN_SEARCHES:
        u["ref_paid"] = True
        inviter = u["ref_by"]
        if inviter in USERS_DB:
            USERS_DB[inviter]["bal"] = round(USERS_DB[inviter]["bal"] + REF_BONUS_REWARD, 6)
            try:
                bot.send_message(inviter, f"🎉 **Referral Milestone Unlocked!**\nYour invited user completed {REF_MIN_SEARCHES} searches. You earned `+{REF_BONUS_REWARD}$`!", parse_mode="Markdown")
            except Exception:
                pass

def get_inbox_keyboard():
    m = InlineKeyboardMarkup(row_width=2)
    m.add(*[InlineKeyboardButton(n, callback_data=f"coin_{c}") for n, c in INBOX_BUTTONS.items()])
    m.row(
        InlineKeyboardButton("🎁 Refer & Earn", callback_data="menu_refer"),
        InlineKeyboardButton("💳 Wallet / Withdraw", callback_data="menu_wallet")
    )
    m.row(InlineKeyboardButton("⚡ About", callback_data="menu_about"))
    return m

def find_coin_id(query):
    k = query.lower().strip()
    if k in COIN_MAP:
        return COIN_MAP[k]
    url = "https://api." + "coingecko.com" + f"/api/v3/search?query={k}"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code == 200:
            coins = r.json().get("coins", [])
            for c in coins:
                if c.get("symbol", "").lower() == k or c.get("id", "").lower() == k:
                    COIN_MAP[k] = c["id"]
                    return c["id"]
            if coins:
                COIN_MAP[k] = coins[0]["id"]
                return coins[0]["id"]
    except Exception:
        pass
    return None

def get_crypto_data(coin_id, amount=1.0, short_mode=False, target_curr="usd"):
    tc = target_curr.lower()
    url = "https://api." + "coingecko.com" + f"/api/v3/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200:
            data = r.json()
            mk = data["market_data"]
            name, sym = data["name"], data["symbol"].upper()
            if short_mode:
                if tc in mk["current_price"]:
                    tot = (mk["current_price"][tc] or 0) * amount
                    cs = FIAT_SYMBOLS.get(tc, "")
                    if tc == "usd":
                        return f"💵 **{amount:g} {sym}** = `${tot:,.6f}`" if tot < 1 else f"💵 **{amount:g} {sym}** = `${tot:,.4f}`"
                    return f"💱 **{amount:g} {sym}** = `{cs}{tot:,.2f} {tc.upper()}`"
                return None

            usd = mk["current_price"].get("usd") or 0
            h24 = mk["high_24h"].get("usd") or 0
            l24 = mk["low_24h"].get("usd") or 0
            vol = mk["total_volume"].get("usd") or 0
            ath = mk["ath"].get("usd") or 0
            atl = mk["atl"].get("usd") or 0
            chg = mk.get("price_change_percentage_24h") or 0.0
            tr = "🟢" if chg >= 0 else "🔴"

            return (
                f"📊 **{name} ({sym}) Live Stats**\n━━━━━━━━━━━━━━━━━━━━\n"
                f"💵 **Current Price:** `${usd:,}`\n{tr} **24h Change:** `{chg:.2f}%`\n"
                f"📊 **24h Total Volume:** `${vol:,.0f}`\n\n"
                f"📈 **24h High:** `${h24:,}`\n📉 **24h Low:** `${l24:,}`\n\n"
                f"🏆 **All-Time High (ATH):** `${ath:,}`\n🔻 **All-Time Low (ATL):** `${atl:,}`\n━━━━━━━━━━━━━━━━━━━━"
            )
    except Exception:
        pass
    return None
@bot.message_handler(commands=['start'], chat_types=['private'])
def private_start(m):
    parts = m.text.split()
    ref = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
    get_user(m.from_user.id, ref)
    bot.send_message(
        m.chat.id,
        f"👋 **Welcome to Indra Live!**\n\n"
        f"🔍 Earn `${PER_SEARCH_REWARD}` per valid coin search in inbox!\n"
        f"Tap any main coin below to check full stats:\n\n"
        f"💡 *You can also send your favourite token (exp: 1 bnb, 100 pepe, 500 usdt to bdt)*",
        reply_markup=get_inbox_keyboard(),
        parse_mode="Markdown"
    )

@bot.callback_query_handler(func=lambda c: c.data in ["menu_refer", "menu_wallet", "menu_about"])
def handle_menus(c):
    uid = c.from_user.id
    u = get_user(uid)
    if c.data == "menu_refer":
        uname = bot.get_me().username
        link = "https://" + f"t.me/{uname}?start={uid}"
        txt = (
            f"🎁 **Indra Live — Referral Program**\n━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 **Commission:** `+{REF_BONUS_REWARD}$` per active user\n"
            f"📌 **Condition:** Invited user must complete `{REF_MIN_SEARCHES}` inbox searches\n"
            f"👥 **Total Invited:** `{u['refs']}`\n"
            f"💵 **Your Balance:** `${u['bal']:.4f}`\n\n"
            f"🔗 **Your Invite Link:**\n`{link}`"
        )
    elif c.data == "menu_wallet":
        txt = (
            f"💳 **Your Wallet & GRAM Withdraw**\n━━━━━━━━━━━━━━━━━━━━\n"
            f"💵 **Balance:** `${u['bal']:.4f}`\n"
            f"🔍 **Inbox Searches:** `{u['searches']}`\n"
            f"📤 **Min Withdraw:** `${MIN_WITHDRAW:.2f}` (Paid in GRAM)\n"
            f"⏳ **Limit:** 1 Withdraw per 24 Hours\n\n"
            f"Send command to withdraw:\n`/withdraw YOUR_GRAM_WALLET`"
        )
    else:
        txt = (
            f"⚡ **Indra Live — Real-Time Market Engine**\n━━━━━━━━━━━━━━━━━━━━\n"
            f"Built for speed, accuracy, and daily utility across Telegram.\n\n"
            f"▪️ **1-Tap Market Stats:** Instant live price, 24h volume, high/low, & ATH/ATL for major assets.\n"
            f"▪️ **Universal Token Search:** Check live USD rates for 10,000+ tokens (e.g. `1 bnb`, `100 pepe`).\n"
            f"▪️ **Global Fiat Converter:** Convert crypto directly to `BDT`, `IDR`, `INR`, `EUR`, & 10+ currencies.\n"
            f"▪️ **Group Price Utility:** Fast, zero-spam price lookups inside any Telegram group.\n"
            f"▪️ **Search-to-Earn:** Earn `${PER_SEARCH_REWARD}` per valid inbox search and withdraw directly in **$GRAM (TON)**."
        )
    try:
        bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, reply_markup=get_inbox_keyboard(), parse_mode="Markdown")
    except Exception:
        pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("coin_"))
def handle_coin_btn(c):
    cid = c.data.replace("coin_", "")
    bot.answer_callback_query(c.id, "Fetching live data...")
    stats = get_crypto_data(cid, short_mode=False)
    if stats:
        reward_inbox_search(c.from_user.id)
        bal = get_user(c.from_user.id)["bal"]
        try:
            bot.edit_message_text(f"{stats}\n🎁 *+${PER_SEARCH_REWARD} | Bal: ${bal:.4f}*", c.message.chat.id, c.message.message_id, reply_markup=get_inbox_keyboard(), parse_mode="Markdown")
        except Exception:
            pass
    else:
        bot.answer_callback_query(c.id, "Server busy, try again in 5s!", show_alert=True)

@bot.message_handler(commands=['withdraw'], chat_types=['private'])
def handle_withdraw(m):
    uid = m.from_user.id
    u = get_user(uid)
    parts = m.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(m, "⚠️ Format: `/withdraw YOUR_GRAM_WALLET`", parse_mode="Markdown")
        return

    now = time.time()
    if now - u["last_wd"] < COOLDOWN_SEC:
        save_data()
        rem = int(COOLDOWN_SEC - (now - u["last_wd"]))
        bot.reply_to(m, f"⏳ **24h Limit Active!** Try again in `{rem//3600}h {(rem%3600)//60}m`.", parse_mode="Markdown")
        return

    if u["bal"] < MIN_WITHDRAW:
        bot.reply_to(m, f"❌ Min withdraw is `${MIN_WITHDRAW:.2f}`. Your balance: `${u['bal']:.4f}`", parse_mode="Markdown")
        return

    wallet = parts[1].strip()
    amt = u["bal"]
    u["bal"] = 0.0
    u["last_wd"] = now
    bot.reply_to(m, f"✅ **GRAM Withdraw Submitted!**\n💵 **Amount:** `${amt:.4f}`\n👛 **GRAM Wallet:** `{wallet}`\n⏳ Next withdraw in 24h.", parse_mode="Markdown")
    try:
        bot.send_message(ADMIN_ID, f"🔔 **New GRAM Withdraw (Indra Live)**\n👤 User: `{uid}`\n💵 Amount: `${amt:.4f}`\n👛 Wallet: `{wallet}`", parse_mode="Markdown")
    except Exception:
        pass
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def safe_calc(expr):
    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](_eval(node.left), _eval(node.right))
        raise ValueError
    return _eval(ast.parse(expr, mode='eval').body)

@bot.message_handler(func=lambda m: m.text and re.match(r"^[\d\s\+\-\*\/\.\(\)]+$", m.text.strip()) and any(op in m.text for op in "+-*/"))
def handle_calculator(m):
    try:
        ans = safe_calc(m.text.strip())
        res = f"{ans:g}" if isinstance(ans, int) or ans.is_integer() else f"{ans:,.4f}"
        bot.reply_to(m, f"🧮 **Result:** `{res}`", parse_mode="Markdown")
    except Exception:
        pass
@bot.message_handler(func=lambda m: m.text and not m.text.startswith('/'))
def handle_queries(m):
    if not m.text or m.text.startswith("/"):
        return
    txt = m.text.strip()
    is_pm = (m.chat.type == "private")

    cm = re.match(r"^\s*(\d+(?:\.\d+)?)\s+([a-zA-Z0-9-]+)\s+(?:to|in)\s+([a-zA-Z]+)\s*$", txt, re.IGNORECASE)
    if cm:
        cid = find_coin_id(cm.group(2))
        if cid:
            rep = get_crypto_data(cid, float(cm.group(1)), True, cm.group(3))
            if rep:
if SETTINGS.get("earn_on", True):
                      if is_pm:
                        reward_inbox_search(m.from_user.id)
                        rep += f"\n+${PER_SEARCH_REWARD} | Bal: ${get_user(m.from_user.id)['bal']:.4f}"
                      elif m.chat.id in EARNING_GROUPS and is_bot_admin(
                          m.chat.id
                      ):
                        u = get_user(m.from_user.id)
                        u["bal"] = round(u["bal"] + GROUP_SEARCH_REWARD, 6)
                        u["searches"] += 1
                        save_data()                
                try:
                    bot.reply_to(m, rep, parse_mode="Markdown")
                except Exception:
                    pass
        return

    pm = re.match(r"^\s*(?:(\d+(?:\.\d+)?)\s+)?([a-zA-Z0-9-]+)\s*$", txt)
    if pm:
        amt = float(pm.group(1)) if pm.group(1) else 1.0
        cid = find_coin_id(pm.group(2))
        if cid:
            rep = get_crypto_data(cid, amt, True, "usd")
            if rep:
if SETTINGS.get("earn_on", True):
                      if is_pm:
                        reward_inbox_search(m.from_user.id)
                        rep += f"\n+${PER_SEARCH_REWARD} | Bal: ${get_user(m.from_user.id)['bal']:.4f}"
                      elif m.chat.id in EARNING_GROUPS and is_bot_admin(
                          m.chat.id
                      ):
                        u = get_user(m.from_user.id)
                        u["bal"] = round(u["bal"] + GROUP_SEARCH_REWARD, 6)
                        u["searches"] += 1
                        save_data()
                try:
                    bot.reply_to(m, rep, parse_mode="Markdown")
                except Exception:
                    pass

@bot.message_handler(commands=['admin'], chat_types=['private'])
def admin_panel(m):
    if m.from_user.id != ADMIN_ID:
        return
    e_txt = "🟢 Earning: ON" if SETTINGS["earn_on"] else "🔴 Earning: OFF"
    save_data()
    w_txt = "🟢 Withdraw: ON" if SETTINGS["wd_on"] else "🔴 Withdraw: OFF"
    save_data()
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📊 Live Stats", callback_data="adm_stats"),
        InlineKeyboardButton("🛠 Commands", callback_data="adm_cmds"),
        InlineKeyboardButton(e_txt, callback_data="adm_toggle_earn"),
        InlineKeyboardButton(w_txt, callback_data="adm_toggle_wd")
    )
    bot.send_message(m.chat.id, "👑 **Indra Live — Master Admin Control**", reply_markup=kb, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_"))
def handle_admin_cb(c):
    if c.from_user.id != ADMIN_ID:
        return
    if c.data == "adm_toggle_earn":
        SETTINGS["earn_on"] = not SETTINGS["earn_on"]
        bot.answer_callback_query(c.id, f"Earning: {'ON' if SETTINGS['earn_on'] else 'OFF'}")
    elif c.data == "adm_toggle_wd":
        SETTINGS["wd_on"] = not SETTINGS["wd_on"]
        bot.answer_callback_query(c.id, f"Withdraw: {'ON' if SETTINGS['wd_on'] else 'OFF'}")
    elif c.data == "adm_stats":
        tu, ts = len(USERS_DB), sum(u["searches"] for u in USERS_DB.values())
        tb = sum(u["bal"] for u in USERS_DB.values())
        bot.send_message(c.message.chat.id, f"📊 **Stats**\n👥 Users: `{tu}`\n🔍 Searches: `{ts}`\n💰 Total Bal: `${tb:.4f}`", parse_mode="Markdown")
    elif c.data == "adm_cmds":
        bot.send_message(c.message.chat.id, "🛠 `/broadcast msg`\n➕ `/addbal ID 0.05`\n➖ `/cutbal ID 0.05`\n🚫 `/ban ID` | ✅ `/unban ID`", parse_mode="Markdown")

@bot.message_handler(commands=['broadcast', 'addbal', 'cutbal', 'ban', 'unban'], chat_types=['private'])
def handle_admin_cmds(m):
    if m.from_user.id != ADMIN_ID:
        return
    parts = m.text.split()
    cmd = parts[0].lower()
    if cmd == "/broadcast" and len(parts) >= 2:
        msg = m.text.split(maxsplit=1)[1]
        for uid in list(USERS_DB.keys()):
            try:
                bot.send_message(uid, f"📢 **Announcement:**\n{msg}", parse_mode="Markdown")
            except Exception:
                pass
        bot.reply_to(m, "✅ Broadcast Sent!")
    elif cmd in ["/addbal", "/cutbal"] and len(parts) == 3 and parts[1].isdigit():
        uid, amt = int(parts[1]), float(parts[2])
        u = get_user(uid)
        u["bal"] = round(u["bal"] + amt, 6) if cmd == "/addbal" else max(0.0, round(u["bal"] - amt, 6))
        save_data()
        bot.reply_to(m, f"✅ New Bal: `${u['bal']:.4f}`", parse_mode="Markdown")
    elif cmd in ["/ban", "/unban"] and len(parts) == 2 and parts[1].isdigit():
        uid = int(parts[1])
        BANNED_USERS.add(uid) if cmd == "/ban" else BANNED_USERS.discard(uid)
        save_data()
        bot.reply_to(m, f"✅ Updated ban status for `{uid}`", parse_mode="Markdown")
print("Indra Live Bot Running...")
bot.infinity_polling()
