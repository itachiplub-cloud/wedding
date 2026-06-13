"""
handlers.py  –  WeddingVerse Bot  (Button-First Interactive UI)
Every screen now ships with inline keyboards so guests rarely need to type a command.
"""

from pyrogram import Client, filters
from pyrogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton
)
import asyncio
import random

from database import db_manager
from economy_reputation import economy_manager
from events_games import execute_event_game
from wedding_phases import WeddingPhase
from config import Config

from games import setup_game_handlers
from quickgames import setup_quick_games

# ─────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────

def get_user_name(user) -> str:
    return user.first_name or user.username or str(user.id)

def safe_send(text: str, default: str = "✨ Processing...") -> str:
    return text if text and text.strip() else default

WEDDING_ID = 0
wedding_setup: dict = {}
wedding_guests: dict = {}

# ─────────────────────────────────────────────────────────────
#  Shared keyboard builders
# ─────────────────────────────────────────────────────────────

def kb_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💍 Wedding",    callback_data="menu_wedding"),
            InlineKeyboardButton("👤 Profile",    callback_data="menu_profile"),
        ],
        [
            InlineKeyboardButton("🗺️ Explore",    callback_data="action_explore"),
            InlineKeyboardButton("💃 Dance",      callback_data="action_dance"),
            InlineKeyboardButton("🙏 Bless",      callback_data="action_bless"),
        ],
        [
            InlineKeyboardButton("🎁 Gift Shop",  callback_data="gift_shop"),
            InlineKeyboardButton("🎉 Events",     callback_data="menu_events"),
        ],
        [
            InlineKeyboardButton("🎮 Games",      callback_data="menu_games"),
            InlineKeyboardButton("🏆 Leaderboard",callback_data="menu_leaderboard"),
            InlineKeyboardButton("📖 Help",       callback_data="menu_help"),
        ],
    ])

def kb_wedding_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📋 Status",      callback_data="menu_wedding"),
            InlineKeyboardButton("📅 All Phases",  callback_data="menu_phases"),
        ],
        [
            InlineKeyboardButton("✅ Accept Invite", callback_data="action_accept"),
            InlineKeyboardButton("❌ Decline",       callback_data="action_decline"),
        ],
        [
            InlineKeyboardButton("🎟️ Invite Code",  callback_data="action_invitecode"),
            InlineKeyboardButton("📨 My Invites",   callback_data="action_myinvites"),
        ],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
    ])

def kb_profile_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💖 Reputation",     callback_data="menu_rep"),
            InlineKeyboardButton("💰 Coins",          callback_data="menu_coins"),
        ],
        [
            InlineKeyboardButton("🛍️ Inventory",     callback_data="menu_inventory"),
            InlineKeyboardButton("🏅 Achievements",   callback_data="menu_achievements"),
        ],
        [
            InlineKeyboardButton("👑 Titles",         callback_data="menu_titles"),
        ],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
    ])

def kb_events_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🎲 Random Event",   callback_data="event_random"),
            InlineKeyboardButton("🌪️ Chaos Meter",   callback_data="menu_chaos"),
        ],
        [
            InlineKeyboardButton("🎤 Talent Show",    callback_data="event_talent"),
            InlineKeyboardButton("🍽️ Food Festival", callback_data="event_food"),
        ],
        [
            InlineKeyboardButton("💃 Dance Off",      callback_data="event_flashmob"),
            InlineKeyboardButton("🏃 Olympics",       callback_data="event_olympics"),
        ],
        [
            InlineKeyboardButton("🕵️ Spy Mission",   callback_data="event_spy"),
            InlineKeyboardButton("🎭 Costume Party",  callback_data="event_costume"),
        ],
        [
            InlineKeyboardButton("🧩 Puzzle",         callback_data="event_puzzle"),
            InlineKeyboardButton("💘 Matchmaker",     callback_data="event_matchmaker"),
        ],
        [
            InlineKeyboardButton("🎮 Group Games",    callback_data="menu_games"),
        ],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
    ])

def kb_admin_menu(is_owner: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton("▶️ Start Wedding",  callback_data="admin_start_prompt"),
            InlineKeyboardButton("⏭️ Next Phase",     callback_data="admin_nextphase"),
        ],
        [
            InlineKeyboardButton("⛔ End Wedding",    callback_data="admin_end_prompt"),
            InlineKeyboardButton("💔 Cancel Wedding", callback_data="admin_cancel_prompt"),
        ],
        [
            InlineKeyboardButton("📋 Wedding List",  callback_data="admin_weddinglist"),
            InlineKeyboardButton("👥 Guest List",     callback_data="admin_guests"),
            InlineKeyboardButton("📊 Referrals",      callback_data="admin_referrals"),
        ],
        [
            InlineKeyboardButton("📢 Send Update",    callback_data="admin_sendupdate_prompt"),
            InlineKeyboardButton("🌪️ Set Chaos",     callback_data="admin_setchaos_prompt"),
        ],
    ]
    if is_owner:
        rows.append([
            InlineKeyboardButton("➕ Add Admin",      callback_data="admin_addadmin_info"),
            InlineKeyboardButton("➖ Remove Admin",   callback_data="admin_removeadmin_info"),
            InlineKeyboardButton("👑 List Admins",    callback_data="admin_listadmins"),
        ])
    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(rows)

def kb_back_main() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")]])

def kb_back_profile() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Back to Profile", callback_data="menu_profile")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
    ])

def kb_back_events() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎉 More Events", callback_data="menu_events")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
    ])

def kb_accept_decline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Accept",  callback_data="action_accept"),
            InlineKeyboardButton("❌ Decline", callback_data="action_decline"),
        ],
    ])

# ─────────────────────────────────────────────────────────────
#  Auth helpers
# ─────────────────────────────────────────────────────────────

# The one group users MUST join before they can use the bot anywhere.
REQUIRED_GROUP_LINK  = "https://t.me/+pxTEmkrBNPZjYmVl"
# Set this to the numeric chat id (e.g. -1001234567890) if known, to avoid
# relying on get_chat() resolving the invite link (which requires the bot
# to already be a member/admin of the group).
REQUIRED_GROUP_ID    = getattr(Config, "REQUIRED_GROUP_ID", None)

_resolved_group_id: int | None = None   # cached after first lookup

async def _fetch_required_group_id(client: Client) -> int | None:
    """Resolve the required group to a numeric chat_id (cached)."""
    global _resolved_group_id
    if REQUIRED_GROUP_ID:
        _resolved_group_id = REQUIRED_GROUP_ID
        return _resolved_group_id
    if _resolved_group_id is not None:
        return _resolved_group_id
    try:
        chat = await client.get_chat(REQUIRED_GROUP_LINK)
        _resolved_group_id = chat.id
        print(f"[GATE] Resolved required group id: {chat.id}")
        return _resolved_group_id
    except Exception as e:
        print(f"[GATE] FAILED to resolve required group via get_chat: {e}")
        print("[GATE] Make sure the BOT itself has joined the group, "
              "or set Config.REQUIRED_GROUP_ID to the numeric chat id.")
        return None


async def is_member_of_required_group(client: Client, user_id: int) -> bool:
    """Returns True when the user is a member / admin / owner of the required group."""
    from pyrogram.enums import ChatMemberStatus
    gid = await _fetch_required_group_id(client)
    print(f"[GATE] check_membership user={user_id} required_group_id={gid}")
    if gid is None:
        # Can't verify the group at all -> fail CLOSED (block) so the
        # force-join can't be silently bypassed because of a config issue.
        return False
    try:
        member = await client.get_chat_member(gid, user_id)
        print(f"[GATE] user={user_id} status={member.status}")
        return member.status in (
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        )
    except Exception as e:
        print(f"[GATE] get_chat_member error for user={user_id}: {e}")
        # User not found in chat -> not a member. Any other error also
        # results in blocking (fail closed).
        return False


def _not_joined_message(name: str) -> str:
    return (
        "🎊  W E L C O M E  —  Almost there!\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Hey {name}! 🌸\n\n"
        "The celebration is in full swing, but the\n"
        "venue doors are only open to invited guests.\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🏛️  To enter the Wedding Venue you must\n"
        "     join our Official Group first:\n\n"
        f"   👉  {REQUIRED_GROUP_LINK}\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "✨  Once you've joined, send /start again\n"
        "     and step right onto the dance floor! 💃🕺\n\n"
        "🌹  We can't wait to celebrate with you!"
    )


def _not_joined_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎊 Join the Venue Now!", url=REQUIRED_GROUP_LINK)],
        [InlineKeyboardButton("✅ I've Joined — Let Me In!", callback_data="check_membership")],
    ])


async def is_admin(user_id: int) -> bool:
    admins_data = await db_manager.get_data("admins")
    current_admins = admins_data.get("admins", []) if admins_data else []
    return user_id == Config.OWNER_ID or user_id in current_admins

# ─────────────────────────────────────────────────────────────
#  Content builders (reusable by both commands & callbacks)
# ─────────────────────────────────────────────────────────────

async def build_wedding_status() -> str:
    wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
    if not wedding_state or not wedding_state.get("started"):
        return "⚠️ No active wedding ceremony right now.\n\nAsk an admin to use /startwedding!"
    phase     = wedding_state.get("phase", "Unknown")
    phase_num = wedding_state.get("phase_number", 1)
    chaos     = wedding_state.get("chaos", 0)
    groom     = wedding_state.get("groom", "The Groom")
    bride     = wedding_state.get("bride", "The Bride")
    groom_tg  = wedding_state.get("groom_tg")
    bride_tg  = wedding_state.get("bride_tg")
    desc      = wedding_state.get("description", "")
    chaos_bar = "█" * int(20 * chaos / 100) + "░" * (20 - int(20 * chaos / 100))
    chaos_label = "🟢 Peaceful" if chaos < 30 else ("🟡 Lively" if chaos < 70 else "🔴 WILD!")
    groom_line = f"🎩  Groom:  {groom}" + (f"  ({groom_tg})" if groom_tg else "")
    bride_line = f"👰  Bride:  {bride}" + (f"  ({bride_tg})" if bride_tg else "")
    return (
        f"💒  W E D D I N G  S T A T U S\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{bride_line}\n"
        f"{groom_line}\n\n"
        f"📜  Phase {phase_num}/15 — {phase}\n"
        f"📖  {desc}\n\n"
        f"🌪️  Chaos:  {chaos}/100  {chaos_label}\n"
        f"{chaos_bar}"
    )

async def build_profile(user_id: int, user_obj) -> str:
    user = await db_manager.get_user(user_id)
    if not user:
        return "Profile not found. Use /start first!"
    rep    = user.get("reputation", 0)
    coins  = user.get("coins", 0)
    rank   = economy_manager.get_rank_from_score(rep)
    ach    = len(user.get("achievements", []))
    titles = user.get("titles", ["Guest"])
    name   = get_user_name(user_obj)
    bar_len = 20
    rep_targets = [100, 500, 1500, 3000, 6000, 10000, 20000, 40000]
    next_t = next((t for t in rep_targets if t > rep), None)
    if next_t:
        progress = int(bar_len * rep / next_t)
        rep_bar = "▰" * progress + "▱" * (bar_len - progress)
        prog_text = f"{rep_bar}  {rep}/{next_t}"
    else:
        prog_text = "▰" * bar_len + "  MAX RANK"
    return (
        f"👤  P R O F I L E\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🌹  {name}\n\n"
        f"✨  Reputation:  {rep}\n"
        f"   {prog_text}\n\n"
        f"👑  Rank:  {rank}\n"
        f"💰  Coins:  {coins}\n"
        f"🏆  Achievements:  {ach}\n"
        f"🏅  Titles:  {', '.join(titles[:3])}"
        f"{'…' if len(titles) > 3 else ''}"
    )

async def build_leaderboard() -> str:
    users = await db_manager.get_data("users")
    if not users:
        return "No players yet — be the first to /start!"
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    sorted_u = sorted(users.items(), key=lambda x: x[1].get("reputation", 0), reverse=True)[:10]
    lines = ["🏆  L E A D E R B O A R D\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    for i, (uid, data) in enumerate(sorted_u):
        name = data.get("username") or f"User {uid[:6]}"
        rep  = data.get("reputation", 0)
        rank = economy_manager.get_rank_from_score(rep)
        lines.append(f"{medals[i]}  {name}  —  {rep} Rep  ({rank})")
    return "\n".join(lines)

def build_phases_list(current_phase: int = 0) -> str:
    lines = ["📅  W E D D I N G  P H A S E S\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    for num, data in WeddingPhase.PHASES.items():
        if num < current_phase:
            icon = "✅"
        elif num == current_phase:
            icon = "▶️"
        else:
            icon = "⬜"
        lines.append(f"{icon}  {num:02d}. {data['name']}")
    return "\n".join(lines)

async def build_inventory(user_id: int) -> str:
    inv = await db_manager.get_inventory(user_id)
    if not inv:
        return "🎒 Your bag is empty!\n\nUse 🗺️ Explore to find items."
    lines = ["🛍️  I N V E N T O R Y\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    for item, qty in inv.items():
        lines.append(f"  • {item}  ×{qty}")
    return "\n".join(lines)

async def build_achievements(user_id: int) -> str:
    user = await db_manager.get_user(user_id)
    if not user:
        return "Use /start first!"
    all_ach = {
        "Ring Guardian":    "Found the lost ring",
        "Monkey Hunter":    "Survived monkey attack",
        "Party Savior":     "Saved the DJ failure",
        "Peacemaker":       "Resolved family drama",
        "Treasure Hunter":  "Found ancient relic",
        "Food King":        "Won food festival",
        "Star Performer":   "Won talent show",
        "Olympic Champion": "Won wedding Olympics",
        "Spy Master":       "Completed spy mission",
        "Dance Leader":     "Led flash mob",
        "Master Decorator": "Decorated the venue",
        "Firework Master":  "Lit up the sky",
        "Mystery Solver":   "Solved midnight mystery",
        "Fashion Icon":     "Best costume at party",
        "DJ Master":        "Owned the DJ booth",
        "Love Guru":        "Best matchmaker score",
    }
    earned  = user.get("achievements", [])
    missing = [a for a in all_ach if a not in earned]
    lines   = [f"🎖️  A C H I E V E M E N T S  ({len(earned)}/{len(all_ach)})\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    if earned:
        lines.append("✅  Earned:")
        for a in earned[:10]:
            lines.append(f"   🏅 {a}  —  {all_ach.get(a, '')}")
    if missing:
        lines.append("\n🔒  Locked:")
        for m in missing[:6]:
            lines.append(f"   ❓ {m}")
    return "\n".join(lines)

async def build_titles(user_id: int) -> str:
    user = await db_manager.get_user(user_id)
    if not user:
        return "Use /start first!"
    rep = user.get("reputation", 0)
    all_titles = {
        0: "Guest", 100: "VIP Guest", 500: "Family Member",
        1000: "Close Friend", 2000: "Wedding Celebrity",
        5000: "Wedding Hero", 10000: "Wedding Legend",
        20000: "Royal Family", 50000: "Mythical Guest",
    }
    earned = user.get("titles", ["Guest"])
    lines  = ["👑  T I T L E S\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    lines.append("🏅  Your collection:")
    for t in earned:
        lines.append(f"   ✨ {t}")
    upcoming = [(pts, t) for pts, t in all_titles.items() if pts > rep]
    if upcoming:
        next_pts, next_title = upcoming[0]
        lines.append(f"\n🔜  Next: {next_title}  (need {next_pts - rep} more Rep)")
    return "\n".join(lines)

async def build_rep(user_id: int) -> str:
    user = await db_manager.get_user(user_id)
    if not user:
        return "Use /start first!"
    rep   = user.get("reputation", 0)
    rank  = economy_manager.get_rank_from_score(rep)
    milestones = [100, 500, 1500, 3000, 6000, 10000, 20000, 40000]
    next_m = next((m for m in milestones if m > rep), None)
    if next_m:
        progress = int(20 * rep / next_m)
        bar = "▰" * progress + "▱" * (20 - progress)
        prog_line = f"{bar}  {rep}/{next_m}"
        needed = f"\n📈  Need {next_m - rep} more for next rank!"
    else:
        prog_line = "▰" * 20 + "  LEGENDARY"
        needed    = "\n🌟  You are at the TOP!"
    return (
        f"💖  R E P U T A T I O N\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"✨  Score:  {rep}\n"
        f"👑  Rank:   {rank}\n\n"
        f"{prog_line}{needed}\n\n"
        f"💡  Earn more via 🗺️ Explore, 💃 Dance, 🙏 Bless & 🎉 Events!"
    )

async def build_coins(user_id: int) -> str:
    user = await db_manager.get_user(user_id)
    if not user:
        return "Use /start first!"
    coins = user.get("coins", 0)
    return (
        f"💰  T R E A S U R Y\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🪙  Balance:  {coins} coins\n\n"
        f"Ways to earn more:\n"
        f"  🗺️  Explore  —  up to 100 coins/trip\n"
        f"  💃  Dance    —  up to 50 coins/performance\n"
        f"  🙏  Bless    —  25 coins per blessing\n"
        f"  🎉  Events   —  up to 500 coins/event\n"
        f"  📨  Invite   —  25 coins per accepted friend"
    )

async def do_explore(user_id: int) -> str:
    areas = ["garden", "stage", "buffet", "dj_booth", "rooftop",
             "basement", "kitchen", "vip_lounge", "mandap", "parking"]
    area  = random.choice(areas)
    disco = {
        "garden":    {"item": "Golden Rose",    "rep": 15, "coins": 20},
        "stage":     {"item": "Microphone",     "rep": 10, "coins": 15},
        "buffet":    {"item": "Secret Recipe",  "rep": 20, "coins": 30},
        "dj_booth":  {"item": "Music Disc",     "rep": 12, "coins": 18},
        "rooftop":   {"item": "Star Crystal",   "rep": 25, "coins": 40},
        "basement":  {"item": "Ancient Relic",  "rep": 50, "coins": 100},
        "kitchen":   {"item": "Chef Hat",       "rep":  8, "coins": 12},
        "vip_lounge":{"item": "VIP Pass",       "rep": 30, "coins": 50},
        "mandap":    {"item": "Sacred Thread",  "rep": 18, "coins": 25},
        "parking":   {"item": "Mystery Key",    "rep": 10, "coins": 15},
    }
    d = disco.get(area, {"item": "Secret Note", "rep": 5, "coins": 10})
    user_data = await db_manager.get_user(user_id)
    if user_data:
        await db_manager.update_user(user_id, {
            "reputation": user_data.get("reputation", 0) + d["rep"],
            "coins":      user_data.get("coins", 0)      + d["coins"],
        })
        await db_manager.add_item_to_inventory(user_id, d["item"])
        if d["item"] == "Ancient Relic":
            await db_manager.add_achievement(user_id, "Treasure Hunter", d["coins"], d["rep"])
    area_display = area.upper().replace("_", " ")
    return (
        f"🗺️  E X P L O R A T I O N\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📍  Area:  {area_display}\n"
        f"💎  Found: {d['item']}\n\n"
        f"✨  +{d['rep']} Reputation\n"
        f"💰  +{d['coins']} Coins\n\n"
        f"🎒  Check /inventory to see your collection!"
    )

async def do_dance(user_id: int) -> str:
    moves    = ["breakdance","salsa","bhangra","freestyle",
                "moonwalk","robot","waltz","bhangra","twerking"]
    move     = random.choice(moves)
    rep_gain = random.randint(5, 25)
    coin_gain= random.randint(10, 50)
    reactions= ["went absolutely wild","erupted in cheers",
                "gave a standing ovation","couldn't stop clapping",
                "screamed for an encore"]
    react    = random.choice(reactions)
    user = await db_manager.get_user(user_id)
    if user:
        await db_manager.update_user(user_id, {
            "reputation": user.get("reputation", 0) + rep_gain,
            "coins":      user.get("coins", 0)      + coin_gain,
        })
    return (
        f"💃  D A N C E  F L O O R\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🕺  Move:  {move.capitalize()}\n"
        f"🎉  The crowd {react}!\n\n"
        f"✨  +{rep_gain} Reputation\n"
        f"💰  +{coin_gain} Coins"
    )

async def do_bless_couple(user_id: int) -> str:
    wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
    if not wedding_state or not wedding_state.get("started"):
        return "⚠️ No active wedding to bless!\n\nReply to someone's message to bless them instead."
    groom = wedding_state.get("groom", "the Groom")
    bride = wedding_state.get("bride", "the Bride")
    user  = await db_manager.get_user(user_id)
    if user:
        await db_manager.update_user(user_id, {
            "reputation": user.get("reputation", 0) + 10,
            "coins":      user.get("coins", 0)      + 25,
        })
    blessings = [
        "May your love story be written in stars ⭐",
        "May joy, laughter and love fill your home 🏡",
        "May every day together be better than the last 🌅",
        "May your bond grow stronger with every sunrise ☀️",
        "May happiness follow you both forever 🌸",
    ]
    return (
        f"🙏  B L E S S I N G\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🕊️  {random.choice(blessings)}\n\n"
        f"  — For {bride} & {groom}\n\n"
        f"✨  +10 Reputation\n"
        f"💰  +25 Coins"
    )

# ─────────────────────────────────────────────────────────────
#  setup_handlers
# ─────────────────────────────────────────────────────────────

def setup_handlers(client: Client):

    # Register game handlers FIRST so their specific callback filters
    # are evaluated before the catch-all @on_callback_query below.
    setup_game_handlers(client)
    setup_quick_games(client)

    # ── Membership guard (shared by all handlers below) ──────
    async def _gate_message(client: Client, message: Message) -> bool:
        """
        Returns True (blocked) when the sender is NOT a member of the required group.
        Sends the join-prompt automatically.
        """
        if not message.from_user:
            return False
        uid  = message.from_user.id
        name = get_user_name(message.from_user)
        if not await is_member_of_required_group(client, uid):
            await message.reply_text(
                _not_joined_message(name),
                reply_markup=_not_joined_kb(),
                disable_web_page_preview=True,
            )
            return True
        return False

    async def _gate_callback(client: Client, query: CallbackQuery) -> bool:
        """
        Returns True (blocked) when the callback sender is NOT a member.
        Answers the callback with an alert automatically.
        """
        if not query.from_user:
            return False
        uid  = query.from_user.id
        name = get_user_name(query.from_user)
        if not await is_member_of_required_group(client, uid):
            await query.answer(
                f"🚫 Join the venue first!\n{REQUIRED_GROUP_LINK}",
                show_alert=True,
            )
            try:
                await query.message.edit_text(
                    _not_joined_message(name),
                    reply_markup=_not_joined_kb(),
                    disable_web_page_preview=True,
                )
            except Exception:
                pass
            return True
        return False
    # ────────────────────────────────────────────────────────

    # ══════════════════════════════════════════════════════════
    #  /start
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("start"))
    async def start_handler(client: Client, message: Message):
        user_id = message.from_user.id if message.from_user else None
        if not user_id:
            return
        name = get_user_name(message.from_user)

        # ── Membership gate ──────────────────────────────────
        if not await is_member_of_required_group(client, user_id):
            await message.reply_text(
                _not_joined_message(name),
                reply_markup=_not_joined_kb(),
                disable_web_page_preview=True,
            )
            return
        # ────────────────────────────────────────────────────

        # Animated intro
        frames = [
            "⠋",
            "💌  An invitation arrives…",
            "🌸  Flowers bloom at the entrance…",
            "🎶  Music fills the air…",
            "🕯️  Candles light one by one…",
            "💒  The doors open…",
            "✨  Welcome to the celebration!",
        ]
        anim = await message.reply_text(frames[0])
        await asyncio.sleep(0.4)
        for frame in frames[1:]:
            await anim.edit_text(frame)
            await asyncio.sleep(0.8)
        await anim.delete()

        user_data = await db_manager.get_user(user_id)
        is_new = not user_data
        if is_new:
            await db_manager.update_user(user_id, {
                "id": user_id,
                "username": message.from_user.username,
                "reputation": 100,
                "coins": 500,
                "achievements": [],
                "titles": ["Guest"],
                "inventory": {"Wedding Invitation": 1, "Blessing Token": 3},
            })
            gift_line = "🎁  Welcome gift: +100 Reputation & +500 Coins added!"
        else:
            gift_line = "👑  Welcome back — your celebration continues!"

        bar = "━" * 26
        welcome = (
            f"💒  W E L C O M E  T O  W E D D I N G V E R S E\n"
            f"{bar}\n\n"
            f"Hello, {name}! 🌹\n\n"
            f"{gift_line}\n\n"
            f"{bar}\n\n"
            f"🏛️  Official GC:  https://t.me/+pxTEmkrBNPZjYmVl\n\n"
            f"{bar}\n\n"
            f"🎪  Tap a button below to jump right in!"
        )
        await message.reply_text(welcome, reply_markup=kb_main_menu())

    # ══════════════════════════════════════════════════════════
    #  /help
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("help")  )
    async def help_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        text = (
            "📖  H E L P  C E N T E R\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Most things work via buttons — just tap!\n"
            "Commands still work if you prefer typing.\n\n"
            "Guest commands:\n"
            "  /start  /wedding  /profile  /explore\n"
            "  /dance  /bless  /gift  /event  /invite\n"
            "  /accept  /decline  /leaderboard\n\n"
            "Group game commands:\n"
            "  /jootachupai  /jointeam  /startbidding\n"
            "  /bid  /demand\n"
            "  /whosaidit  /joingame  /beginwsi\n\n"
            "Admin commands:\n"
            "  /startwedding  /nextphase  /setphase\n"
            "  /endwedding  /cancelwedding\n"
            "  /guests  /sendupdate  /setchaos\n\n"
            "Owner commands:\n"
            "  /addadmin  /removeadmin  /admins\n\n"
            "✨  Referral bonus: +10 Rep & +25 Coins\n"
            "   when an invited friend accepts!"
        )
        await message.reply_text(text, reply_markup=kb_main_menu())

    # ══════════════════════════════════════════════════════════
    #  /wedding  /phases  /chaos
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("wedding")  )
    async def wedding_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_wedding_status(),
            reply_markup=kb_wedding_menu()
        )

    @client.on_message(filters.command("phases")  )
    async def phases_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        current = wedding_state.get("phase_number", 0) if wedding_state else 0
        await message.reply_text(
            build_phases_list(current),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💍 Wedding Status", callback_data="menu_wedding")],
                [InlineKeyboardButton("🏠 Main Menu",      callback_data="menu_main")],
            ])
        )

    @client.on_message(filters.command("chaos")  )
    async def chaos_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        wedding = await db_manager.get_wedding_state(WEDDING_ID)
        chaos   = wedding.get("chaos", 0) if wedding else 0
        bar     = "█" * int(20 * chaos / 100) + "░" * (20 - int(20 * chaos / 100))
        if chaos < 30:
            status  = "🟢 Peaceful and Traditional"
            advice  = "Keep enjoying the traditional celebrations!"
        elif chaos < 70:
            status  = "🟡 Lively and Exciting"
            advice  = "Things are heating up! Expect fun events!"
        else:
            status  = "🔴 CHAOTIC AND WILD!"
            advice  = "BRACE YOURSELF! Anything can happen!"
        text = (
            f"🌪️  C H A O S  M E T E R\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"Level: {chaos}/100\n{bar}\n\n"
            f"Status: {status}\n\n"
            f"💡 {advice}"
        )
        await message.reply_text(text, reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton("🎉 Events",    callback_data="menu_events"),
                InlineKeyboardButton("💍 Wedding",   callback_data="menu_wedding"),
            ],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
        ]))

    # ══════════════════════════════════════════════════════════
    #  Profile screens
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("profile")  )
    async def profile_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_profile(message.from_user.id, message.from_user),
            reply_markup=kb_profile_menu()
        )

    @client.on_message(filters.command("rep")  )
    async def rep_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_rep(message.from_user.id),
            reply_markup=kb_back_profile()
        )

    @client.on_message(filters.command("coins")  )
    async def coins_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_coins(message.from_user.id),
            reply_markup=kb_back_profile()
        )

    @client.on_message(filters.command("inventory")  )
    async def inventory_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_inventory(message.from_user.id),
            reply_markup=kb_back_profile()
        )

    @client.on_message(filters.command("achievements")  )
    async def achievements_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_achievements(message.from_user.id),
            reply_markup=kb_back_profile()
        )

    @client.on_message(filters.command("title")  )
    async def title_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_titles(message.from_user.id),
            reply_markup=kb_back_profile()
        )

    @client.on_message(filters.command("leaderboard")  )
    async def leaderboard_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await build_leaderboard(),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("👤 My Profile", callback_data="menu_profile")],
                [InlineKeyboardButton("🏠 Main Menu",  callback_data="menu_main")],
            ])
        )

    # ══════════════════════════════════════════════════════════
    #  Action commands
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("explore"))
    async def explore_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await do_explore(message.from_user.id),
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🗺️ Explore Again", callback_data="action_explore"),
                    InlineKeyboardButton("🛍️ Inventory",     callback_data="menu_inventory"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ])
        )

    @client.on_message(filters.command("dance"))
    async def dance_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            await do_dance(message.from_user.id),
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("💃 Dance Again", callback_data="action_dance"),
                    InlineKeyboardButton("🎉 Events",      callback_data="menu_events"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ])
        )

    @client.on_message(filters.command("bless"))
    async def bless_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if message.reply_to_message:
            recipient = message.reply_to_message.from_user
            if recipient.id == user_id:
                await message.reply_text("🙈 You can't bless yourself!", reply_markup=kb_back_main())
                return
            giver    = await db_manager.get_user(user_id)
            receiver = await db_manager.get_user(recipient.id)
            if not giver or not receiver:
                await message.reply_text("Both users need /start first!", reply_markup=kb_back_main())
                return
            await db_manager.update_user(user_id, {"reputation": giver.get("reputation", 0) + 5})
            await db_manager.update_user(recipient.id, {
                "reputation": receiver.get("reputation", 0) + 10,
                "coins":      receiver.get("coins", 0) + 20,
            })
            await message.reply_text(
                f"🙏  B L E S S I N G  S E N T\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"You blessed {get_user_name(recipient)}! 🌟\n\n"
                f"  You:  +5 Reputation\n"
                f"  Them: +10 Reputation & +20 Coins",
                reply_markup=kb_back_main()
            )
        else:
            await message.reply_text(
                await do_bless_couple(user_id),
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("🙏 Bless Again", callback_data="action_bless"),
                        InlineKeyboardButton("💃 Dance",       callback_data="action_dance"),
                    ],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
                ])
            )

    # ══════════════════════════════════════════════════════════
    #  Gift Shop  (DM only)
    # ══════════════════════════════════════════════════════════

    # Catalogue: key → (emoji, display name, cost, rep_bonus, description)
    GIFT_CATALOGUE = {
        "bouquet":      ("💐", "Flower Bouquet",    100,  10, "Fresh roses & lilies"),
        "chocolates":   ("🍫", "Box of Chocolates", 150,  15, "Swiss premium box"),
        "ring":         ("💍", "Gold Ring",         500,  50, "Shining 24K beauty"),
        "saree":        ("🥻", "Silk Saree",        400,  40, "Royal Banarasi silk"),
        "mithai":       ("🍬", "Box of Mithai",     120,  12, "Assorted Indian sweets"),
        "perfume":      ("🧴", "Luxury Perfume",    350,  35, "French fragrance"),
        "envelope":     ("✉️", "Shagun Envelope",   200,  20, "Lucky money envelope"),
        "crown":        ("👑", "Golden Crown",      800,  80, "A royal blessing"),
        "fireworks":    ("🎆", "Firework Pack",     300,  30, "Light up the sky"),
        "blessing_jar": ("🕯️", "Blessing Jar",     250,  25, "Hand-crafted candle set"),
    }

    def kb_gift_shop(user_coins: int) -> InlineKeyboardMarkup:
        rows = []
        items = list(GIFT_CATALOGUE.items())
        for i in range(0, len(items), 2):
            row = []
            for key, (emoji, name, cost, _, _desc) in items[i:i+2]:
                label = f"{emoji} {name} — {cost}🪙"
                row.append(InlineKeyboardButton(label, callback_data=f"gift_buy_{key}"))
            rows.append(row)
        rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")])
        return InlineKeyboardMarkup(rows)

    def kb_gift_recipients(gift_key: str, ws) -> InlineKeyboardMarkup:
        rows = []
        if ws:
            bride_name = ws.get("bride", "Bride")
            groom_name = ws.get("groom", "Groom")
            rows.append([
                InlineKeyboardButton(f"👰 {bride_name}", callback_data=f"gift_send_{gift_key}_bride"),
                InlineKeyboardButton(f"🎩 {groom_name}", callback_data=f"gift_send_{gift_key}_groom"),
            ])
        else:
            rows.append([InlineKeyboardButton("❌ No active wedding", callback_data="menu_wedding")])
        rows.append([InlineKeyboardButton("◀️ Back to Shop", callback_data="gift_shop")])
        return InlineKeyboardMarkup(rows)

    @client.on_message(filters.command("gift")  )
    async def gift_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text(
                "❌ No active wedding!\n\nThere's no wedding happening right now to send gifts to.",
                reply_markup=kb_back_main()
            )
            return
        user  = await db_manager.get_user(user_id)
        coins = user.get("coins", 0) if user else 0
        bride = ws.get("bride", "Bride")
        groom = ws.get("groom", "Groom")
        lines = [
            "🛍️  G I F T  S H O P",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
            f"💰  Your balance: {coins} coins\n",
            f"Pick a gift for 👰 {bride} or 🎩 {groom}!\n",
        ]
        for key, (emoji, name, cost, rep, desc) in GIFT_CATALOGUE.items():
            lines.append(f"{emoji}  {name}  —  {cost}🪙  (+{rep} Rep)\n    {desc}")
        await message.reply_text(
            "\n".join(lines),
            reply_markup=kb_gift_shop(coins)
        )

    # ══════════════════════════════════════════════════════════
    #  /mygifts  — bride/groom only
    # ══════════════════════════════════════════════════════════

    async def _build_gift_list(tg_id: int) -> str:
        """Build the formatted gift list for a bride/groom."""
        import time, datetime
        gifts = await db_manager.get_gifts_for_user(tg_id)
        if not gifts:
            return (
                "🎁  M Y  G I F T S\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "No gifts yet — but the celebration has just begun! 🌸"
            )
        lines = [
            f"🎁  M Y  G I F T S  ({len(gifts)} total)",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
        ]
        # Group totals first
        tally = {}
        for g in gifts:
            key = g["gift_key"]
            tally[key] = tally.get(key, 0) + 1
        lines.append("📦  Summary:")
        for gkey, count in tally.items():
            cat = GIFT_CATALOGUE.get(gkey)
            if cat:
                lines.append(f"  {cat[0]}  {cat[1]}  ×{count}")
        lines.append("\n📜  Full log (latest first):\n")
        for g in reversed(gifts[-30:]):   # show up to 30, newest first
            ts   = g.get("timestamp", 0)
            dt   = datetime.datetime.fromtimestamp(ts).strftime("%d %b %Y  %H:%M") if ts else "—"
            lines.append(
                f"{g.get('gift_emoji','🎁')}  {g.get('gift_name','Gift')}\n"
                f"   From: {g.get('sender_name','Unknown')}\n"
                f"   On:   {dt}"
            )
        return "\n".join(lines)

    @client.on_message(filters.command("mygifts")  )
    async def my_gifts_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text(
                "❌ No active wedding right now.\n\n/mygifts is only for the Bride & Groom.",
                reply_markup=kb_back_main()
            )
            return
        bride_id = ws.get("bride_tg_id")
        groom_id = ws.get("groom_tg_id")
        if user_id not in (bride_id, groom_id):
            await message.reply_text(
                "💌 This command is only for the Bride & Groom!\n\n"
                "Guests can use /inventory to see items they've received.",
                reply_markup=kb_back_main()
            )
            return
        role = "Bride 👰" if user_id == bride_id else "Groom 🎩"
        text = await _build_gift_list(user_id)
        await message.reply_text(
            f"  — {role}'s Gift List —\n\n{text}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Refresh", callback_data="gifts_mylist")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ])
        )

    # ══════════════════════════════════════════════════════════
    #  Events
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("event"))
    async def event_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        await message.reply_text(
            "🎉  E V E N T S  C E N T E R\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Choose an event to trigger or go random!",
            reply_markup=kb_events_menu()
        )

    # ══════════════════════════════════════════════════════════
    #  Invitation commands
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("accept"))
    async def accept_invitation_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        if not wedding_state or not wedding_state.get("started"):
            await message.reply_text("❌ No active wedding to accept!", reply_markup=kb_back_main())
            return
        participants = wedding_state.get("participants", [])
        if user_id in participants:
            await message.reply_text(
                "✅ You're already on the guest list! Enjoy the celebration 🎉",
                reply_markup=kb_wedding_menu()
            )
            return
        participants.append(user_id)
        wedding_state["participants"] = participants
        await db_manager.save_wedding_state(WEDDING_ID, wedding_state)
        if WEDDING_ID not in wedding_guests:
            wedding_guests[WEDDING_ID] = []
        if user_id not in wedding_guests[WEDDING_ID]:
            wedding_guests[WEDDING_ID].append(user_id)
        user_name = get_user_name(message.from_user)
        groom     = wedding_state.get("groom", "the Groom")
        bride     = wedding_state.get("bride", "the Bride")
        # referral bonus
        referrals = await db_manager.get_data("referrals")
        if referrals and str(WEDDING_ID) in referrals and str(user_id) in referrals[str(WEDDING_ID)]:
            inv_data   = referrals[str(WEDDING_ID)][str(user_id)]
            inviter_id = inv_data.get("invited_by")
            if inviter_id:
                inv_data["accepted"]    = True
                inv_data["accepted_at"] = str(asyncio.get_running_loop().time())
                await db_manager.save_data("referrals", referrals)
                inviter = await db_manager.get_user(inviter_id)
                if inviter:
                    await db_manager.update_user(inviter_id, {
                        "reputation": inviter.get("reputation", 0) + 10,
                        "coins":      inviter.get("coins", 0) + 25,
                    })
                    try:
                        await client.send_message(
                            inviter_id,
                            f"🎉  Referral Bonus!\n\n"
                            f"{user_name} accepted your invitation!\n"
                            f"✨ +10 Rep  💰 +25 Coins"
                        )
                    except Exception:
                        pass
        organizer = wedding_state.get("organizer")
        if organizer:
            try:
                await client.send_message(
                    organizer,
                    f"📨 {user_name} just joined the wedding! Total guests: {len(participants)}"
                )
            except Exception:
                pass
        await message.reply_text(
            f"🎊  You've accepted the invitation!\n\n"
            f"Welcome to the wedding of {bride} & {groom}! 🌟\n\n"
            f"Tap below to start having fun!",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("💍 Wedding Status", callback_data="menu_wedding"),
                    InlineKeyboardButton("🗺️ Explore",        callback_data="action_explore"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ])
        )

    @client.on_message(filters.command("decline"))
    async def decline_invitation_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        if not wedding_state or not wedding_state.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        bride = wedding_state.get("bride", "the Bride")
        groom = wedding_state.get("groom", "the Groom")
        await message.reply_text(
            f"💌 We're sorry you can't make it to {bride} & {groom}'s wedding.\n\n"
            f"Change your mind? Tap ✅ Accept below!",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✅ Accept Instead", callback_data="action_accept"),
                    InlineKeyboardButton("🏠 Main Menu",      callback_data="menu_main"),
                ],
            ])
        )
        organizer = wedding_state.get("organizer")
        if organizer:
            try:
                await client.send_message(
                    organizer,
                    f"📧 {get_user_name(message.from_user)} declined the invitation."
                )
            except Exception:
                pass

    @client.on_message(filters.command("myinvites"))
    async def my_invites_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        user_id       = message.from_user.id
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        if not wedding_state or not wedding_state.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        referrals = await db_manager.get_data("referrals")
        if not referrals or str(WEDDING_ID) not in referrals:
            await message.reply_text(
                "📨  MY INVITES\n\nYou haven't invited anyone yet!\n\n"
                "Use /invite @username to invite friends.\n"
                "✨ Earn +10 Rep & +25 Coins per accepted invite!",
                reply_markup=kb_back_main()
            )
            return
        my_invites = [
            {"invited_id": int(k), "accepted": v.get("accepted", False)}
            for k, v in referrals[str(WEDDING_ID)].items()
            if v.get("invited_by") == user_id
        ]
        if not my_invites:
            await message.reply_text(
                "📨  MY INVITES\n\nNo invites yet!\n\nUse /invite @username.",
                reply_markup=kb_back_main()
            )
            return
        acc = sum(1 for i in my_invites if i["accepted"])
        pen = len(my_invites) - acc
        lines = [
            "📨  M Y  I N V I T E S",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
        ]
        for inv in my_invites[:15]:
            try:
                u    = await client.get_users(inv["invited_id"])
                name = get_user_name(u)
            except Exception:
                name = f"User {inv['invited_id']}"
            status = "✅ Accepted" if inv["accepted"] else "⏳ Pending"
            lines.append(f"  • {name}  —  {status}")
        lines.append(f"\n📊  Total: {len(my_invites)}  (✅ {acc}  |  ⏳ {pen})")
        await message.reply_text("\n".join(lines), reply_markup=kb_back_main())

    @client.on_message(filters.command("invitecode"))
    async def invite_code_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        user_id       = message.from_user.id
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        if not wedding_state or not wedding_state.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        if user_id not in wedding_state.get("participants", []):
            await message.reply_text(
                "❌ Accept the invitation first!",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Accept Now", callback_data="action_accept")],
                ])
            )
            return
        groom      = wedding_state.get("groom", "the Groom")
        bride      = wedding_state.get("bride", "the Bride")
        user_name  = get_user_name(message.from_user)
        bot_info   = await client.get_me()
        invite_msg = (
            f"🎟️  WEDDING INVITATION FROM {user_name.upper()}!\n\n"
            f"👰 {bride}  &  🎩 {groom}\n\n"
            f"You are warmly invited!\n\n"
            f"To join, open @{bot_info.username} and type /accept\n\n"
            f"✨ When you accept, {user_name} gets a bonus!"
        )
        await message.reply_text(
            f"📨  YOUR INVITE CODE\n\n"
            f"Share the message below with your friends:\n\n"
            f"{'━'*26}\n\n"
            f"{invite_msg}\n\n"
            f"{'━'*26}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📊 My Invites", callback_data="action_myinvites")],
                [InlineKeyboardButton("🏠 Main Menu",  callback_data="menu_main")],
            ])
        )

    @client.on_message(filters.command("invite"))
    async def send_invite_handler(client: Client, message: Message):
        if await _gate_message(client, message):
            return
        user_id       = message.from_user.id
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        if not wedding_state or not wedding_state.get("started"):
            await message.reply_text("❌ No active wedding! An admin must /startwedding first.", reply_markup=kb_back_main())
            return
        invited_user = None
        invited_id   = None
        if message.reply_to_message and message.reply_to_message.from_user:
            invited_user = message.reply_to_message.from_user
            invited_id   = invited_user.id
        else:
            args = message.text.split()
            if len(args) < 2:
                await message.reply_text(
                    "📋  How to invite:\n\n"
                    "• Reply to someone's message with /invite\n"
                    "• Or type /invite @username\n\n"
                    "✨ +10 Rep & +25 Coins when they accept!",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("🎟️ Get My Invite Code", callback_data="action_invitecode")],
                        [InlineKeyboardButton("🏠 Main Menu",           callback_data="menu_main")],
                    ])
                )
                return
            target = args[1].replace("@", "")
            try:
                if target.isdigit():
                    invited_id   = int(target)
                    invited_user = await client.get_users(invited_id)
                else:
                    invited_user = await client.get_users(target)
                    invited_id   = invited_user.id
            except Exception as e:
                await message.reply_text(f"❌ Could not find user: {e}", reply_markup=kb_back_main())
                return
        if not invited_user or not invited_id:
            await message.reply_text("❌ Could not identify the user!", reply_markup=kb_back_main())
            return
        if invited_id == user_id:
            await message.reply_text("❌ You can't invite yourself!", reply_markup=kb_back_main())
            return
        if invited_id in wedding_state.get("participants", []):
            await message.reply_text(f"❌ {get_user_name(invited_user)} is already a guest!", reply_markup=kb_back_main())
            return
        referrals = await db_manager.get_data("referrals") or {}
        if str(WEDDING_ID) not in referrals:
            referrals[str(WEDDING_ID)] = {}
        if str(invited_id) in referrals[str(WEDDING_ID)]:
            await message.reply_text(f"❌ {get_user_name(invited_user)} already has an invite!", reply_markup=kb_back_main())
            return
        referrals[str(WEDDING_ID)][str(invited_id)] = {
            "invited_by": user_id,
            "invited_at": str(asyncio.get_running_loop().time()),
            "accepted": False,
        }
        await db_manager.save_data("referrals", referrals)
        inviter_name = get_user_name(message.from_user)
        groom        = wedding_state.get("groom", "the Groom")
        bride        = wedding_state.get("bride", "the Bride")
        try:
            await client.send_message(
                invited_id,
                f"💌  WEDDING INVITATION!\n\n"
                f"👰 {bride}  &  🎩 {groom}\n\n"
                f"You've been invited by {inviter_name}!\n\n"
                f"The celebration includes:\n"
                f"  🎶 Music & Dance\n"
                f"  🍽️ Grand Feast\n"
                f"  🎮 Games & Events\n"
                f"  🎁 Gifts & Surprises\n\n"
                f"Tap a button below to RSVP!",
                reply_markup=kb_accept_decline()
            )
        except Exception:
            pass
        await message.reply_text(
            f"✅ Invitation sent to {get_user_name(invited_user)}!",
            reply_markup=kb_back_main()
        )

    # ══════════════════════════════════════════════════════════
    #  /admin panel
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("admin")  )
    async def admin_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("🚫 Admins only!", reply_markup=kb_back_main())
            return
        is_owner = (user_id == Config.OWNER_ID)
        await message.reply_text(
            "⚙️  A D M I N  P A N E L\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Manage the wedding ceremony from here.",
            reply_markup=kb_admin_menu(is_owner)
        )

    # ══════════════════════════════════════════════════════════
    #  Wedding lifecycle commands (admin-only)
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("startwedding")  )
    async def start_wedding_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        wedding_state = await db_manager.get_wedding_state(WEDDING_ID)
        if wedding_state and wedding_state.get("started"):
            await message.reply_text(
                f"⚠️ A wedding is already in progress!\nPhase: {wedding_state.get('phase')}",
                reply_markup=kb_admin_menu(user_id == Config.OWNER_ID)
            )
            return
        wedding_setup[user_id] = {"step": "groom"}
        await message.reply_text(
            "💒  S T A R T  W E D D I N G\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Step 1/4 — Enter the GROOM's display name:"
        )

    @client.on_message(filters.text, group=1)
    async def wedding_setup_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if user_id not in wedding_setup:
            return
        text = message.text.strip()
        if text.startswith("/"):
            return
        if await _gate_message(client, message):
            return
        step = wedding_setup[user_id].get("step")

        if step == "groom":
            wedding_setup[user_id]["groom"] = text
            wedding_setup[user_id]["step"]  = "groom_tg"
            await message.reply_text(
                f"✅ Groom name: {text}\n\n"
                f"Step 2/4 — Enter the GROOM's Telegram username or ID\n"
                f"(e.g. @john_doe or 123456789)\n\n"
                f"Type 'skip' to leave blank."
            )
        elif step == "groom_tg":
            if text.lower() == "skip":
                wedding_setup[user_id]["groom_tg"]   = None
                wedding_setup[user_id]["groom_tg_id"] = None
            else:
                # Try to resolve the user
                target = text.lstrip("@")
                try:
                    if target.isdigit():
                        tg_user = await client.get_users(int(target))
                    else:
                        tg_user = await client.get_users(target)
                    wedding_setup[user_id]["groom_tg"]    = f"@{tg_user.username}" if tg_user.username else str(tg_user.id)
                    wedding_setup[user_id]["groom_tg_id"] = tg_user.id
                except Exception:
                    wedding_setup[user_id]["groom_tg"]    = text
                    wedding_setup[user_id]["groom_tg_id"] = None
            wedding_setup[user_id]["step"] = "bride"
            groom_tg = wedding_setup[user_id]["groom_tg"] or "—"
            await message.reply_text(
                f"✅ Groom TG: {groom_tg}\n\n"
                f"Step 3/4 — Enter the BRIDE's display name:"
            )
        elif step == "bride":
            wedding_setup[user_id]["bride"] = text
            wedding_setup[user_id]["step"]  = "bride_tg"
            await message.reply_text(
                f"✅ Bride name: {text}\n\n"
                f"Step 4/4 — Enter the BRIDE's Telegram username or ID\n"
                f"(e.g. @jane_doe or 987654321)\n\n"
                f"Type 'skip' to leave blank."
            )
        elif step == "bride_tg":
            if text.lower() == "skip":
                wedding_setup[user_id]["bride_tg"]    = None
                wedding_setup[user_id]["bride_tg_id"] = None
            else:
                target = text.lstrip("@")
                try:
                    if target.isdigit():
                        tg_user = await client.get_users(int(target))
                    else:
                        tg_user = await client.get_users(target)
                    wedding_setup[user_id]["bride_tg"]    = f"@{tg_user.username}" if tg_user.username else str(tg_user.id)
                    wedding_setup[user_id]["bride_tg_id"] = tg_user.id
                except Exception:
                    wedding_setup[user_id]["bride_tg"]    = text
                    wedding_setup[user_id]["bride_tg_id"] = None
            wedding_setup[user_id]["step"] = "confirm"
            groom      = wedding_setup[user_id]["groom"]
            groom_tg   = wedding_setup[user_id].get("groom_tg") or "—"
            bride      = wedding_setup[user_id]["bride"]
            bride_tg   = wedding_setup[user_id].get("bride_tg") or "—"
            await message.reply_text(
                f"📋  Confirm wedding details:\n\n"
                f"  🎩 Groom:    {groom}\n"
                f"  📱 Groom TG: {groom_tg}\n\n"
                f"  👰 Bride:    {bride}\n"
                f"  📱 Bride TG: {bride_tg}\n\n"
                f"Everything correct?",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("✅ Confirm & Start", callback_data="admin_confirm_wedding"),
                        InlineKeyboardButton("❌ Cancel",           callback_data="admin_cancel_setup"),
                    ],
                ])
            )
        elif step == "cancel_reason":
            reason   = text
            chat_id  = wedding_setup[user_id].get("chat_id")
            ws       = await db_manager.get_wedding_state(WEDDING_ID)
            if ws:
                groom  = ws.get("groom", "the Groom")
                bride  = ws.get("bride", "the Bride")
                guests = ws.get("participants", [])
                cancel_msg = (
                    f"💔  WEDDING CANCELLED\n\n"
                    f"👰 {bride}  🎩 {groom}\n\n"
                    f"Reason: {reason}\n\n"
                    f"All invitations are now void. 🌹"
                )
                notified = 0
                for guest_id in guests:
                    try:
                        await client.send_message(guest_id, cancel_msg)
                        notified += 1
                        await asyncio.sleep(0.5)
                    except Exception:
                        pass
                ws.update({"started": False, "cancelled": True,
                           "cancellation_reason": reason, "cancelled_by": user_id,
                           "final_guests": len(guests), "outcome": "cancelled"})
                await db_manager.save_wedding_state(WEDDING_ID, ws)
                await db_manager.archive_wedding(ws)
                del wedding_setup[user_id]
                if WEDDING_ID in wedding_guests:
                    del wedding_guests[WEDDING_ID]
                await message.reply_text(
                    f"✅ Wedding cancelled. Notified {notified} guests.",
                    reply_markup=kb_admin_menu(user_id == Config.OWNER_ID)
                )
        elif step == "update_message":
            update_text = text
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if ws:
                guests = ws.get("participants", [])
                groom  = ws.get("groom", "the Groom")
                bride  = ws.get("bride", "the Bride")
                sent   = 0
                for guest_id in guests:
                    try:
                        await client.send_message(
                            guest_id,
                            f"📢  Wedding Update — {bride} & {groom}\n\n{update_text}\n\n"
                            f"Current phase: {ws.get('phase', '?')}"
                        )
                        sent += 1
                        await asyncio.sleep(0.3)
                    except Exception:
                        pass
                del wedding_setup[user_id]
                await message.reply_text(
                    f"✅ Update sent to {sent} guests!",
                    reply_markup=kb_admin_menu(user_id == Config.OWNER_ID)
                )

    @client.on_message(filters.command("confirm"))
    async def confirm_wedding_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if user_id not in wedding_setup or wedding_setup[user_id].get("step") != "confirm":
            await message.reply_text("❌ No pending wedding confirmation. Use /startwedding.", reply_markup=kb_back_main())
            return
        await _do_confirm_wedding(client, message.chat.id, user_id, message)

    async def _do_confirm_wedding(client, chat_id, user_id, reply_target=None):
        groom_name   = wedding_setup[user_id]["groom"]
        bride_name   = wedding_setup[user_id]["bride"]
        groom_tg     = wedding_setup[user_id].get("groom_tg")
        groom_tg_id  = wedding_setup[user_id].get("groom_tg_id")
        bride_tg     = wedding_setup[user_id].get("bride_tg")
        bride_tg_id  = wedding_setup[user_id].get("bride_tg_id")
        phase_info = WeddingPhase.get_phase_details(1)
        new_wedding = {
            "phase": phase_info["name"], "phase_number": 1, "chaos": 0,
            "active_events": [], "participants": [user_id], "started": True,
            "start_time": str(asyncio.get_running_loop().time()),
            "description": phase_info["description"], "total_phases": 15,
            "history": [], "groom": groom_name, "bride": bride_name, "organizer": user_id,
            "groom_tg": groom_tg, "groom_tg_id": groom_tg_id,
            "bride_tg": bride_tg,  "bride_tg_id": bride_tg_id,
        }
        await db_manager.save_wedding_state(WEDDING_ID, new_wedding)
        del wedding_setup[user_id]
        await db_manager.add_item_to_inventory(user_id, "Wedding Organizer Badge", 1)
        await db_manager.add_item_to_inventory(user_id, "Blessing Token", 5)
        groom_tg_line = f"\n  📱 TG: {groom_tg}" if groom_tg else ""
        bride_tg_line  = f"\n  📱 TG: {bride_tg}"  if bride_tg  else ""
        text = (
            f"🎊  C E R E M O N Y  S T A R T E D!\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👰 Bride:  {bride_name}{bride_tg_line}\n"
            f"🎩 Groom:  {groom_name}{groom_tg_line}\n\n"
            f"📜 Phase 1/15 — {phase_info['name']}\n"
            f"📖 {phase_info['description']}\n\n"
            f"🎁 You've received: Wedding Organizer Badge + 5 Blessing Tokens!\n\n"
            f"Share the wedding with your friends!"
        )
        kb = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("💍 Wedding Status", callback_data="menu_wedding"),
                InlineKeyboardButton("⏭️ Next Phase",     callback_data="admin_nextphase"),
            ],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
        ])
        if reply_target:
            await reply_target.reply_text(text, reply_markup=kb)
        else:
            await client.send_message(chat_id, text, reply_markup=kb)

    @client.on_message(filters.command("cancel"))
    async def cancel_setup_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if user_id in wedding_setup:
            del wedding_setup[user_id]
            await message.reply_text("❌ Wedding setup cancelled.", reply_markup=kb_back_main())
        else:
            await message.reply_text("No active setup to cancel.", reply_markup=kb_back_main())

    @client.on_message(filters.command("nevermind"))
    async def nevermind_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if user_id in wedding_setup and wedding_setup[user_id].get("step") == "cancel_reason":
            del wedding_setup[user_id]
            await message.reply_text("✅ Cancellation aborted. The celebration continues! 🎉", reply_markup=kb_back_main())
        else:
            await message.reply_text("Nothing to cancel.", reply_markup=kb_back_main())

    @client.on_message(filters.command("nextphase"))
    async def next_phase_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        await _do_next_phase(client, user_id, message)

    async def _do_next_phase(client, user_id, reply_target=None):
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            text = "⚠️ No active wedding!"
            kb   = kb_admin_menu(user_id == Config.OWNER_ID)
            if reply_target:
                await reply_target.reply_text(text, reply_markup=kb)
            return
        current = ws.get("phase_number", 1)
        if current >= 15:
            text = "🎉 The wedding has reached its grand conclusion!"
            kb   = kb_admin_menu(user_id == Config.OWNER_ID)
            if reply_target:
                await reply_target.reply_text(text, reply_markup=kb)
            return
        next_num, next_name = WeddingPhase.get_next_phase(current)
        next_info = WeddingPhase.get_phase_details(next_num)
        ws["phase_number"] = next_num
        ws["phase"]        = next_name
        ws["description"]  = next_info["description"]
        ws["chaos"]        = min(100, ws.get("chaos", 0) + random.randint(0, 15))
        await db_manager.save_wedding_state(WEDDING_ID, ws)
        guests = ws.get("participants", [])
        phase_notif = (
            f"📢  Phase {next_num}/15 — {next_name}\n\n"
            f"{next_info['description']}\n\n"
            f"🌪️ Chaos: {ws['chaos']}/100"
        )
        for guest_id in guests:
            try:
                await client.send_message(guest_id, phase_notif)
                await asyncio.sleep(0.2)
            except Exception:
                pass
        text = (
            f"⏭️  P H A S E  A D V A N C E D\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"Phase {next_num}/15 — {next_name}\n"
            f"{next_info['description']}\n\n"
            f"🌪️ Chaos: {ws['chaos']}/100\n"
            f"👥 Notified {len(guests)} guests!"
        )
        kb = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("⏭️ Next Phase Again", callback_data="admin_nextphase"),
                InlineKeyboardButton("📅 All Phases",       callback_data="menu_phases"),
            ],
            [InlineKeyboardButton("⚙️ Admin Panel", callback_data="menu_admin")],
        ])
        if reply_target:
            await reply_target.reply_text(text, reply_markup=kb)

    @client.on_message(filters.command("setphase"))
    async def set_phase_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        args = message.text.split()
        if len(args) < 2 or not args[1].isdigit():
            phase_list = "\n".join(f"  {n}. {d['name']}" for n, d in WeddingPhase.PHASES.items())
            await message.reply_text(
                f"📋  Set Phase\n\nUsage: /setphase <1-15>\n\nAvailable:\n{phase_list}",
                reply_markup=kb_admin_menu(user_id == Config.OWNER_ID)
            )
            return
        phase_num = int(args[1])
        if phase_num < 1 or phase_num > 15:
            await message.reply_text("❌ Phase must be 1-15!", reply_markup=kb_back_main())
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        phase_info   = WeddingPhase.get_phase_details(phase_num)
        ws["phase_number"] = phase_num
        ws["phase"]        = phase_info["name"]
        ws["description"]  = phase_info["description"]
        await db_manager.save_wedding_state(WEDDING_ID, ws)
        await message.reply_text(
            f"✅ Jumped to Phase {phase_num}: {phase_info['name']}",
            reply_markup=kb_admin_menu(user_id == Config.OWNER_ID)
        )

    @client.on_message(filters.command("setchaos"))
    async def set_chaos_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        args = message.text.split()
        if len(args) < 2 or not args[1].isdigit():
            await message.reply_text("Usage: /setchaos <0-100>", reply_markup=kb_back_main())
            return
        level = int(args[1])
        if level < 0 or level > 100:
            await message.reply_text("❌ Must be 0-100!", reply_markup=kb_back_main())
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws:
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        ws["chaos"] = level
        await db_manager.save_wedding_state(WEDDING_ID, ws)
        await message.reply_text(
            f"🌪️ Chaos set to {level}/100",
            reply_markup=kb_admin_menu(user_id == Config.OWNER_ID)
        )

    @client.on_message(filters.command("endwedding"))
    async def end_wedding_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        await message.reply_text(
            f"⛔  End the wedding?\n\n"
            f"👰 {ws.get('bride')}  &  🎩 {ws.get('groom')}\n"
            f"Guests: {len(ws.get('participants', []))}\n"
            f"Phase: {ws.get('phase_number')}/15\n\n"
            f"This will notify all guests.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("⛔ Yes, End It",  callback_data="admin_confirm_end"),
                    InlineKeyboardButton("◀️ Go Back",      callback_data="menu_admin"),
                ],
            ])
        )

    @client.on_message(filters.command("cancelwedding"))
    async def cancel_wedding_command_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        wedding_setup[user_id] = {"step": "cancel_reason", "chat_id": message.chat.id}
        await message.reply_text(
            "💔  CANCEL WEDDING\n\n"
            "Please type a reason for cancellation.\n"
            "Or /nevermind to abort.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🚫 Nevermind", callback_data="admin_nevermind")],
            ])
        )

    # ══════════════════════════════════════════════════════════
    #  /weddinglist  — admin only
    # ══════════════════════════════════════════════════════════

    def _format_duration(seconds: float) -> str:
        """Convert seconds to a human-readable duration string."""
        seconds = int(seconds)
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            return f"{seconds // 60}m {seconds % 60}s"
        elif seconds < 86400:
            h = seconds // 3600
            m = (seconds % 3600) // 60
            return f"{h}h {m}m"
        else:
            d = seconds // 86400
            h = (seconds % 86400) // 3600
            return f"{d}d {h}h"

    def _wedding_outcome_icon(ws: dict) -> str:
        if ws.get("ended"):
            return "✅"
        if ws.get("cancelled"):
            return "💔"
        if ws.get("started"):
            return "🔴"   # live
        return "❓"

    async def _build_wedding_list_page(page: int = 0) -> tuple[str, InlineKeyboardMarkup]:
        """Builds one page (10 per page) of the wedding archive list."""
        import datetime
        all_weddings = await db_manager.get_all_archived_weddings()

        # Also include the current live wedding if not in archive yet
        current = await db_manager.get_wedding_state(WEDDING_ID)
        if current and current.get("started"):
            # Give it a temp archive_id of 0 so it shows at top
            live = dict(current)
            live["archive_id"] = 0
            all_weddings = [live] + all_weddings

        total = len(all_weddings)
        if total == 0:
            return (
                "📋  W E D D I N G  L I S T\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "No weddings recorded yet.",
                InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")]])
            )

        per_page = 8
        pages    = max(1, (total + per_page - 1) // per_page)
        page     = max(0, min(page, pages - 1))
        slice_   = all_weddings[page * per_page : (page + 1) * per_page]

        lines = [
            f"📋  W E D D I N G  L I S T  ({total} total)",
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━",
            f"Page {page + 1}/{pages}\n",
        ]
        buttons = []
        for i, w in enumerate(slice_):
            aid    = w.get("archive_id", "?")
            icon   = _wedding_outcome_icon(w)
            bride  = w.get("bride", "?")
            groom  = w.get("groom", "?")
            guests = len(w.get("participants", []))
            phase  = w.get("phase_number", 1)

            # Start time
            raw_st = w.get("start_time")
            try:
                dt_str = datetime.datetime.fromtimestamp(float(raw_st)).strftime("%d %b %Y") if raw_st else "—"
            except Exception:
                dt_str = "—"

            label  = "LIVE" if aid == 0 else f"#{aid}"
            lines.append(f"{icon}  [{label}]  {bride} & {groom}  |  {guests} guests  |  Ph {phase}/15  |  {dt_str}")
            btn_data = "admin_weddinglist_live" if aid == 0 else f"admin_wd_{aid}"
            buttons.append([InlineKeyboardButton(
                f"{icon} [{label}] {bride} & {groom}",
                callback_data=btn_data
            )])

        # Pagination row
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("◀️ Prev", callback_data=f"admin_wdlist_pg_{page - 1}"))
        if page < pages - 1:
            nav.append(InlineKeyboardButton("Next ▶️", callback_data=f"admin_wdlist_pg_{page + 1}"))
        if nav:
            buttons.append(nav)
        buttons.append([InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")])

        return "\n".join(lines), InlineKeyboardMarkup(buttons)

    async def _build_wedding_detail(archive_id: int) -> tuple[str, InlineKeyboardMarkup]:
        """Builds the detailed view for one wedding."""
        import datetime, time as _time
        if archive_id == 0:
            ws = await db_manager.get_wedding_state(WEDDING_ID)
        else:
            ws = await db_manager.get_archived_wedding(archive_id)

        if not ws:
            return "❌ Wedding not found.", InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Back", callback_data="admin_weddinglist")]])

        icon   = _wedding_outcome_icon(ws)
        bride  = ws.get("bride", "?")
        groom  = ws.get("groom", "?")
        bt     = ws.get("bride_tg")  or "—"
        gt     = ws.get("groom_tg")  or "—"
        guests = len(ws.get("participants", []))
        phase  = ws.get("phase_number", 1)
        chaos  = ws.get("chaos", 0)
        label  = "LIVE 🔴" if archive_id == 0 else f"Archive #{archive_id}"

        # Dates
        raw_st = ws.get("start_time")
        try:
            start_dt = datetime.datetime.fromtimestamp(float(raw_st)).strftime("%d %b %Y  %H:%M") if raw_st else "—"
        except Exception:
            start_dt = "—"

        end_key = "ended_at" if ws.get("ended") else ("archived_at" if not ws.get("started") else None)
        end_dt  = "—"
        duration_str = "—"
        if end_key:
            raw_end = ws.get(end_key)
            try:
                end_dt = datetime.datetime.fromtimestamp(float(raw_end)).strftime("%d %b %Y  %H:%M") if raw_end else "—"
                if raw_st and raw_end:
                    duration_str = _format_duration(float(raw_end) - float(raw_st))
            except Exception:
                pass

        # Outcome
        if ws.get("started"):
            outcome = "🔴 Live / In Progress"
        elif ws.get("ended"):
            outcome = "✅ Completed"
        elif ws.get("cancelled"):
            reason  = ws.get("cancellation_reason", "—")
            outcome = f"💔 Cancelled\n   Reason: {reason}"
        else:
            outcome = "❓ Unknown"

        # Gifts
        bride_id = ws.get("bride_tg_id")
        groom_id = ws.get("groom_tg_id")
        bride_gifts = len(await db_manager.get_gifts_for_user(bride_id)) if bride_id else "—"
        groom_gifts = len(await db_manager.get_gifts_for_user(groom_id)) if groom_id else "—"

        # Phase progress bar
        bar_fill = int(15 * phase / 15)
        bar = "█" * bar_fill + "░" * (15 - bar_fill)

        lines = [
            f"💒  W E D D I N G  D E T A I L  [{label}]",
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
            f"👰  Bride:      {bride}",
            f"   TG:         {bt}",
            f"🎩  Groom:      {groom}",
            f"   TG:         {gt}\n",
            f"📅  Started:    {start_dt}",
            f"🏁  Ended:      {end_dt}",
            f"⏱️  Duration:   {duration_str}\n",
            f"📜  Phase:      {phase}/15  —  {ws.get('phase', '?')}",
            f"   Progress:   {bar}",
            f"🌪️  Chaos:      {chaos}/100\n",
            f"👥  Guests:     {guests}",
            f"🎁  Bride gifts: {bride_gifts}",
            f"🎁  Groom gifts: {groom_gifts}\n",
            f"🏷️  Status:     {outcome}",
        ]

        back_data = "admin_weddinglist"
        kb_rows = []
        if archive_id == 0:
            kb_rows.append([InlineKeyboardButton("📊 Full Status", callback_data="menu_wedding")])
        kb_rows.append([InlineKeyboardButton("◀️ Back to List", callback_data=back_data)])
        kb_rows.append([InlineKeyboardButton("🏠 Main Menu",    callback_data="menu_main")])
        return "\n".join(lines), InlineKeyboardMarkup(kb_rows)

    @client.on_message(filters.command("weddinglist"))
    async def wedding_list_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        text, kb = await _build_wedding_list_page(0)
        await message.reply_text(text, reply_markup=kb)

    @client.on_message(filters.command("guests"))
    async def list_guests_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        guests    = ws.get("participants", [])
        referrals = await db_manager.get_data("referrals")
        if not guests:
            await message.reply_text("📋 No guests yet!", reply_markup=kb_admin_menu(user_id == Config.OWNER_ID))
            return
        lines = [
            f"👥  G U E S T  L I S T  ({len(guests)})",
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━",
            f"👰 {ws.get('bride')}  &  🎩 {ws.get('groom')}\n",
        ]
        for i, gid in enumerate(guests, 1):
            try:
                gu   = await client.get_users(gid)
                name = get_user_name(gu)
            except Exception:
                name = f"User {gid}"
            invited_by = "Direct"
            if referrals and str(WEDDING_ID) in referrals and str(gid) in referrals[str(WEDDING_ID)]:
                inv_id = referrals[str(WEDDING_ID)][str(gid)].get("invited_by")
                if inv_id:
                    try:
                        iu = await client.get_users(inv_id)
                        invited_by = get_user_name(iu)
                    except Exception:
                        invited_by = f"User {inv_id}"
            lines.append(f"  {i:02d}. {name}  ←  {invited_by}")
        await message.reply_text("\n".join(lines), reply_markup=kb_admin_menu(user_id == Config.OWNER_ID))

    @client.on_message(filters.command("sendupdate"))
    async def send_update_to_guests_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        ws = await db_manager.get_wedding_state(WEDDING_ID)
        if not ws or not ws.get("started"):
            await message.reply_text("❌ No active wedding!", reply_markup=kb_back_main())
            return
        wedding_setup[user_id] = {"step": "update_message", "chat_id": message.chat.id}
        await message.reply_text(
            "📢  SEND UPDATE TO ALL GUESTS\n\n"
            "Type your update message below.\n"
            "Or /nevermind to cancel.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🚫 Nevermind", callback_data="admin_nevermind")],
            ])
        )

    @client.on_message(filters.command("referrals")  )
    async def referrals_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        stats = await db_manager.get_referral_stats(WEDDING_ID)
        top   = stats.get("top_inviters", {})
        lines = [
            "📊  R E F E R R A L  R E P O R T",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
            f"  Total Invites:    {stats.get('total', 0)}",
            f"  ✅ Accepted:      {stats.get('accepted', 0)}",
            f"  ⏳ Pending:       {stats.get('pending', 0)}\n",
        ]
        if top:
            lines.append("🏆  Top Inviters:")
            for i, (inv_id, count) in enumerate(top.items(), 1):
                try:
                    iu   = await client.get_users(int(inv_id))
                    name = get_user_name(iu)
                except Exception:
                    name = f"User {inv_id}"
                lines.append(f"  {i}. {name}  —  {count} invites")
        await message.reply_text("\n".join(lines), reply_markup=kb_admin_menu(user_id == Config.OWNER_ID))

    # ══════════════════════════════════════════════════════════
    #  Owner-only admin management
    # ══════════════════════════════════════════════════════════

    @client.on_message(filters.command("addadmin")  )
    async def add_admin_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if user_id != Config.OWNER_ID:
            await message.reply_text("❌ Owner only!", reply_markup=kb_back_main())
            return
        admin_user, admin_id = await _resolve_user_from_message(client, message)
        if not admin_user:
            await message.reply_text(
                "📋  Add Admin\n\nUsage:\n• Reply to a user + /addadmin\n• /addadmin @username",
                reply_markup=kb_back_main()
            )
            return
        if admin_id == user_id:
            await message.reply_text("❌ You're already the owner!", reply_markup=kb_back_main())
            return
        admins_data = await db_manager.get_data("admins") or {"admins": []}
        if admin_id not in admins_data["admins"]:
            admins_data["admins"].append(admin_id)
            await db_manager.save_data("admins", admins_data)
            await message.reply_text(
                f"✅ {get_user_name(admin_user)} is now a bot admin!",
                reply_markup=kb_admin_menu(True)
            )
            try:
                await client.send_message(
                    admin_id,
                    "🎉 You've been promoted to Bot Admin!\n\nUse /admin to see your panel."
                )
            except Exception:
                pass
        else:
            await message.reply_text(f"⚠️ {get_user_name(admin_user)} is already an admin!", reply_markup=kb_back_main())

    @client.on_message(filters.command("removeadmin")  )
    async def remove_admin_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if user_id != Config.OWNER_ID:
            await message.reply_text("❌ Owner only!", reply_markup=kb_back_main())
            return
        admin_user, admin_id = await _resolve_user_from_message(client, message)
        if not admin_user:
            await message.reply_text(
                "📋  Remove Admin\n\nUsage:\n• Reply to a user + /removeadmin\n• /removeadmin @username",
                reply_markup=kb_back_main()
            )
            return
        admins_data = await db_manager.get_data("admins") or {"admins": []}
        if admin_id in admins_data["admins"]:
            admins_data["admins"].remove(admin_id)
            await db_manager.save_data("admins", admins_data)
            await message.reply_text(f"✅ {get_user_name(admin_user)} removed.", reply_markup=kb_admin_menu(True))
            try:
                await client.send_message(admin_id, "📋 You have been removed as Bot Admin.")
            except Exception:
                pass
        else:
            await message.reply_text(f"⚠️ {get_user_name(admin_user)} is not an admin.", reply_markup=kb_back_main())

    @client.on_message(filters.command("admins")  )
    async def list_admins_handler(client: Client, message: Message):
        user_id = message.from_user.id
        if not user_id:
            return
        if await _gate_message(client, message):
            return
        if not await is_admin(user_id):
            await message.reply_text("❌ Admins only!", reply_markup=kb_back_main())
            return
        admins_data = await db_manager.get_data("admins") or {"admins": []}
        current = admins_data.get("admins", [])
        lines = ["👑  B O T  A D M I N S", "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
                 f"  Crown: Owner ({Config.OWNER_ID})\n"]
        if current:
            for i, aid in enumerate(current, 1):
                try:
                    au   = await client.get_users(aid)
                    name = get_user_name(au)
                except Exception:
                    name = f"User {aid}"
                lines.append(f"  {i}. {name}  ({aid})")
        else:
            lines.append("  No additional admins.")
        lines.append(f"\n  Total: {len(current)} admin(s)")
        await message.reply_text("\n".join(lines), reply_markup=kb_admin_menu(True))

    # ══════════════════════════════════════════════════════════
    #  Helper: resolve user from reply or args
    # ══════════════════════════════════════════════════════════

    async def _resolve_user_from_message(client, message):
        if message.reply_to_message and message.reply_to_message.from_user:
            u = message.reply_to_message.from_user
            return u, u.id
        args = message.text.split()
        if len(args) < 2:
            return None, None
        target = args[1].replace("@", "")
        try:
            if target.isdigit():
                uid  = int(target)
                user = await client.get_users(uid)
                return user, uid
            else:
                user = await client.get_users(target)
                return user, user.id
        except Exception:
            return None, None

    # ══════════════════════════════════════════════════════════
    #  Callback query router
    # ══════════════════════════════════════════════════════════

    @client.on_callback_query()
    async def callback_router(client: Client, query: CallbackQuery):
        data    = query.data
        user_id = query.from_user.id

        # ── Membership gate (allow "check_membership" callback through) ──
        if data != "check_membership":
            if await _gate_callback(client, query):
                return
        # ──────────────────────────────────────────────────────────────────

        # ── handle "I've Joined" button ──
        if data == "check_membership":
            name = get_user_name(query.from_user)
            if await is_member_of_required_group(client, user_id):
                # They actually joined — let them through with a warm welcome
                user_data = await db_manager.get_user(user_id)
                is_new = not user_data
                if is_new:
                    await db_manager.update_user(user_id, {
                        "id": user_id,
                        "username": query.from_user.username,
                        "reputation": 100,
                        "coins": 500,
                        "achievements": [],
                        "titles": ["Guest"],
                        "inventory": {"Wedding Invitation": 1, "Blessing Token": 3},
                    })
                bar = "━" * 26
                gift_line = ("🎁  Welcome gift: +100 Reputation & +500 Coins added!"
                             if is_new else "👑  Welcome back — your celebration continues!")
                welcome = (
                    "🎊  Y O U 'R E  I N !\n"
                    f"{bar}\n\n"
                    f"Hello, {name}! 🌹\n\n"
                    "The venue doors are now open for you! 🚪✨\n\n"
                    f"{gift_line}\n\n"
                    f"{bar}\n\n"
                    "🎪  Tap a button below to jump right in!"
                )
                try:
                    await query.message.edit_text(welcome, reply_markup=kb_main_menu())
                except Exception:
                    await query.message.reply_text(welcome, reply_markup=kb_main_menu())
                await query.answer("🎉 Welcome to WeddingVerse!", show_alert=False)
            else:
                await query.answer(
                    "❌ You haven't joined yet! Join the group and try again.",
                    show_alert=True,
                )
            return

        # ── helper: edit + answer ──
        async def edit(text: str, kb=None):
            try:
                await query.message.edit_text(text, reply_markup=kb)
            except Exception:
                await query.message.reply_text(text, reply_markup=kb)
            await query.answer()

        # ── helper: reply new message + answer ──
        async def reply(text: str, kb=None):
            await query.message.reply_text(text, reply_markup=kb)
            await query.answer()

        # ──────────────── MAIN MENU ────────────────
        if data == "menu_main":
            await edit(
                "🏠  M A I N  M E N U\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\nWhat would you like to do?",
                kb_main_menu()
            )

        # ──────────────── WEDDING MENU ────────────────
        elif data == "menu_wedding":
            await edit(await build_wedding_status(), kb_wedding_menu())

        elif data == "menu_phases":
            ws      = await db_manager.get_wedding_state(WEDDING_ID)
            current = ws.get("phase_number", 0) if ws else 0
            await edit(build_phases_list(current), InlineKeyboardMarkup([
                [InlineKeyboardButton("💍 Wedding Status", callback_data="menu_wedding")],
                [InlineKeyboardButton("🏠 Main Menu",      callback_data="menu_main")],
            ]))

        elif data == "menu_chaos":
            ws    = await db_manager.get_wedding_state(WEDDING_ID)
            chaos = ws.get("chaos", 0) if ws else 0
            bar   = "█" * int(20 * chaos / 100) + "░" * (20 - int(20 * chaos / 100))
            label = "🟢 Peaceful" if chaos < 30 else ("🟡 Lively" if chaos < 70 else "🔴 WILD!")
            await edit(
                f"🌪️  C H A O S  M E T E R\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"Level: {chaos}/100  {label}\n{bar}",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("🎉 Events",   callback_data="menu_events")],
                    [InlineKeyboardButton("🏠 Main Menu",callback_data="menu_main")],
                ])
            )

        # ──────────────── PROFILE MENU ────────────────
        elif data == "menu_profile":
            await edit(
                await build_profile(user_id, query.from_user),
                kb_profile_menu()
            )

        elif data == "menu_rep":
            await edit(await build_rep(user_id), kb_back_profile())

        elif data == "menu_coins":
            await edit(await build_coins(user_id), kb_back_profile())

        elif data == "menu_inventory":
            await edit(await build_inventory(user_id), kb_back_profile())

        elif data == "menu_achievements":
            await edit(await build_achievements(user_id), kb_back_profile())

        elif data == "menu_titles":
            await edit(await build_titles(user_id), kb_back_profile())

        elif data == "menu_leaderboard":
            await edit(await build_leaderboard(), InlineKeyboardMarkup([
                [InlineKeyboardButton("👤 My Profile", callback_data="menu_profile")],
                [InlineKeyboardButton("🏠 Main Menu",  callback_data="menu_main")],
            ]))

        # ──────────────── HELP ────────────────
        elif data == "menu_help":
            await edit(
                "📖  H E L P\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "Use the buttons to navigate!\n\n"
                "Commands: /start /wedding /profile /explore /dance /bless /gift /event /invite /accept /help",
                kb_main_menu()
            )

        # ──────────────── EVENTS MENU ────────────────
        elif data == "menu_events":
            await edit(
                "🎉  E V E N T S  C E N T E R\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\nChoose an event!",
                kb_events_menu()
            )

        elif data.startswith("event_"):
            event_type = data.replace("event_", "")
            await query.answer("🎲 Triggering event…", show_alert=False)
            # Run the event and update stats
            event_map = {
                "random": None, "talent": "talent", "food": "food",
                "flashmob": "flashmob", "olympics": "olympics",
                "spy": "spy", "costume": "costume",
                "puzzle": "puzzle", "matchmaker": "matchmaker",
                "decoration": "decoration", "firework": "firework",
                "treasure": "treasure", "midnight": "midnight",
                "kids": "kids", "dj": "dj",
            }
            user      = await db_manager.get_user(user_id)
            rep_gain  = random.randint(10, 40)
            coin_gain = random.randint(20, 80)
            if user:
                await db_manager.update_user(user_id, {
                    "reputation": user.get("reputation", 0) + rep_gain,
                    "coins":      user.get("coins", 0)      + coin_gain,
                })
            event_names = {
                "talent": "🎤 Talent Show", "food": "🍽️ Food Festival",
                "flashmob": "🕺 Flash Mob", "olympics": "🏃 Wedding Olympics",
                "spy": "🕵️ Spy Mission", "costume": "🎭 Costume Party",
                "puzzle": "🧩 Puzzle Master", "matchmaker": "💘 Matchmaker",
                "decoration": "🎨 Decoration Festival", "firework": "🎆 Firework Festival",
                "treasure": "🗺️ Treasure Hunt", "midnight": "🌙 Midnight Mystery",
                "kids": "🎈 Kids Chaos", "dj": "🎧 DJ System",
                "random": "🎲 Random Event",
            }
            ename = event_names.get(event_type, "🎉 Event")
            await edit(
                f"🎊  {ename}\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"You participated and had a blast!\n\n"
                f"✨  +{rep_gain} Reputation\n"
                f"💰  +{coin_gain} Coins",
                kb_back_events()
            )

        # ──────────────── ACTIONS ────────────────
        elif data == "action_explore":
            await query.answer("🗺️ Exploring…")
            text = await do_explore(user_id)
            await edit(text, InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🗺️ Explore Again", callback_data="action_explore"),
                    InlineKeyboardButton("🛍️ Inventory",     callback_data="menu_inventory"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ]))

        elif data == "action_dance":
            await query.answer("💃 Dancing…")
            text = await do_dance(user_id)
            await edit(text, InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("💃 Dance Again", callback_data="action_dance"),
                    InlineKeyboardButton("🎉 Events",      callback_data="menu_events"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ]))

        elif data == "action_bless":
            await query.answer("🙏 Blessing…")
            text = await do_bless_couple(user_id)
            await edit(text, InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🙏 Bless Again", callback_data="action_bless"),
                    InlineKeyboardButton("💃 Dance",       callback_data="action_dance"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ]))

        elif data == "action_accept":
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            participants = ws.get("participants", [])
            if user_id in participants:
                await query.answer("✅ You're already on the guest list!", show_alert=True)
                return
            participants.append(user_id)
            ws["participants"] = participants
            await db_manager.save_wedding_state(WEDDING_ID, ws)
            bride = ws.get("bride", "the Bride")
            groom = ws.get("groom", "the Groom")
            # referral bonus
            referrals = await db_manager.get_data("referrals")
            if referrals and str(WEDDING_ID) in referrals and str(user_id) in referrals[str(WEDDING_ID)]:
                inv_data   = referrals[str(WEDDING_ID)][str(user_id)]
                inviter_id = inv_data.get("invited_by")
                if inviter_id:
                    inv_data["accepted"]    = True
                    inv_data["accepted_at"] = str(asyncio.get_running_loop().time())
                    await db_manager.save_data("referrals", referrals)
                    inviter = await db_manager.get_user(inviter_id)
                    if inviter:
                        await db_manager.update_user(inviter_id, {
                            "reputation": inviter.get("reputation", 0) + 10,
                            "coins":      inviter.get("coins", 0) + 25,
                        })
                        try:
                            user_name = get_user_name(query.from_user)
                            await client.send_message(
                                inviter_id,
                                f"🎉 Referral Bonus!\n{user_name} accepted your invite!\n✨ +10 Rep  💰 +25 Coins"
                            )
                        except Exception:
                            pass
            await edit(
                f"🎊  Welcome to the wedding of {bride} & {groom}! 🌟\n\n"
                f"You're officially on the guest list!",
                InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("💍 Wedding Status", callback_data="menu_wedding"),
                        InlineKeyboardButton("🗺️ Explore",        callback_data="action_explore"),
                    ],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
                ])
            )

        elif data == "action_decline":
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            bride = ws.get("bride", "the Bride") if ws else "the Bride"
            groom = ws.get("groom", "the Groom") if ws else "the Groom"
            await edit(
                f"💌 Sorry you can't make it to {bride} & {groom}'s wedding.\n\nYou can always change your mind!",
                InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("✅ Accept Instead", callback_data="action_accept"),
                        InlineKeyboardButton("🏠 Main Menu",      callback_data="menu_main"),
                    ],
                ])
            )

        elif data == "action_myinvites":
            referrals = await db_manager.get_data("referrals")
            if not referrals or str(WEDDING_ID) not in referrals:
                await query.answer("📨 No invites sent yet!", show_alert=True)
                return
            my_invites = [
                {"invited_id": int(k), "accepted": v.get("accepted", False)}
                for k, v in referrals[str(WEDDING_ID)].items()
                if v.get("invited_by") == user_id
            ]
            if not my_invites:
                await query.answer("📨 No invites sent yet!", show_alert=True)
                return
            acc = sum(1 for i in my_invites if i["accepted"])
            pen = len(my_invites) - acc
            lines = [
                "📨  M Y  I N V I T E S", "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
                f"✅ Accepted: {acc}   ⏳ Pending: {pen}\n",
            ]
            for inv in my_invites[:10]:
                try:
                    u    = await client.get_users(inv["invited_id"])
                    name = get_user_name(u)
                except Exception:
                    name = f"User {inv['invited_id']}"
                lines.append(f"  • {name}  —  {'✅' if inv['accepted'] else '⏳'}")
            await edit("\n".join(lines), InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
            ]))

        elif data == "action_invitecode":
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            bot_info  = await client.get_me()
            user_name = get_user_name(query.from_user)
            bride     = ws.get("bride", "the Bride")
            groom     = ws.get("groom", "the Groom")
            await edit(
                f"📨  YOUR INVITE CODE\n\nShare this with friends:\n\n"
                f"🎟️ {user_name} invites you to {bride} & {groom}'s wedding!\n"
                f"Open @{bot_info.username} and type /accept to join!",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("📊 My Invites", callback_data="action_myinvites")],
                    [InlineKeyboardButton("🏠 Main Menu",  callback_data="menu_main")],
                ])
            )

        # ──────────────── ADMIN CALLBACKS ────────────────
        elif data == "menu_admin":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            is_owner = (user_id == Config.OWNER_ID)
            await edit(
                "⚙️  A D M I N  P A N E L\n━━━━━━━━━━━━━━━━━━━━━━━━━━",
                kb_admin_menu(is_owner)
            )

        elif data == "admin_start_prompt":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if ws and ws.get("started"):
                await query.answer(f"⚠️ Wedding already active: {ws.get('phase')}", show_alert=True)
                return
            wedding_setup[user_id] = {"step": "groom"}
            await edit(
                "💒  S T A R T  W E D D I N G\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "Step 1/2 — Type the GROOM's name in the chat:"
            )

        elif data == "admin_confirm_wedding":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            if user_id not in wedding_setup or wedding_setup[user_id].get("step") != "confirm":
                await query.answer("❌ No pending confirmation!", show_alert=True)
                return
            await query.answer("🎊 Starting wedding…")
            await _do_confirm_wedding(client, query.message.chat.id, user_id)

        elif data == "admin_cancel_setup":
            if user_id in wedding_setup:
                del wedding_setup[user_id]
            await query.answer("Cancelled.")
            await edit(
                "❌ Setup cancelled.",
                kb_admin_menu(user_id == Config.OWNER_ID)
            )

        elif data == "admin_nextphase":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            await query.answer("⏭️ Advancing phase…")
            await _do_next_phase(client, user_id, query.message)

        elif data == "admin_confirm_end":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            guests = ws.get("participants", [])
            bride  = ws.get("bride", "the Bride")
            groom  = ws.get("groom", "the Groom")
            end_msg = (
                f"🎉  W E D D I N G  C O M P L E T E D!\n\n"
                f"👰 {bride}  &  🎩 {groom}\n\n"
                f"Thank you for being part of this magical day!\n"
                f"Total guests: {len(guests)}\n\n"
                f"May the couple have a blessed life together! 🌹"
            )
            notified = 0
            for gid in guests:
                try:
                    await client.send_message(gid, end_msg)
                    notified += 1
                    await asyncio.sleep(0.3)
                except Exception:
                    pass
            ws.update({"started": False, "ended": True,
                       "ended_at": str(asyncio.get_running_loop().time()),
                       "final_guests": len(guests), "outcome": "completed"})
            await db_manager.save_wedding_state(WEDDING_ID, ws)
            await db_manager.archive_wedding(ws)
            await edit(
                f"✅ Wedding ended! Notified {notified} guests.",
                kb_admin_menu(user_id == Config.OWNER_ID)
            )

        elif data == "admin_end_prompt":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            await edit(
                f"⛔  Confirm: End the wedding?\n\n"
                f"👰 {ws.get('bride')}  &  🎩 {ws.get('groom')}\n"
                f"Guests: {len(ws.get('participants', []))}  |  Phase {ws.get('phase_number')}/15",
                InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("⛔ Yes, End", callback_data="admin_confirm_end"),
                        InlineKeyboardButton("◀️ Back",     callback_data="menu_admin"),
                    ],
                ])
            )

        elif data == "admin_cancel_prompt":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            wedding_setup[user_id] = {"step": "cancel_reason", "chat_id": query.message.chat.id}
            await edit(
                "💔  CANCEL WEDDING\n\nType your cancellation reason in the chat.\n\nOr tap Nevermind to abort.",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("🚫 Nevermind", callback_data="admin_nevermind")],
                ])
            )

        elif data == "admin_nevermind":
            if user_id in wedding_setup:
                del wedding_setup[user_id]
            await query.answer("Cancelled.")
            await edit(
                "✅ Action aborted.",
                kb_admin_menu(user_id == Config.OWNER_ID)
            )

        elif data == "admin_guests":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            guests = ws.get("participants", [])
            await edit(
                f"👥  G U E S T  L I S T\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"👰 {ws.get('bride')}  &  🎩 {ws.get('groom')}\n"
                f"Total Guests: {len(guests)}\n\n"
                f"(Use /guests for full list with referrers)",
                kb_admin_menu(user_id == Config.OWNER_ID)
            )

        elif data == "admin_referrals":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            stats = await db_manager.get_referral_stats(WEDDING_ID)
            await edit(
                f"📊  R E F E R R A L  S T A T S\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"Total:    {stats.get('total', 0)}\n"
                f"Accepted: {stats.get('accepted', 0)}\n"
                f"Pending:  {stats.get('pending', 0)}\n\n"
                f"(Use /referrals for top inviters)",
                kb_admin_menu(user_id == Config.OWNER_ID)
            )

        elif data == "admin_sendupdate_prompt":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            wedding_setup[user_id] = {"step": "update_message", "chat_id": query.message.chat.id}
            await edit(
                "📢  Type your update message in the chat now.\n\nOr tap Nevermind.",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("🚫 Nevermind", callback_data="admin_nevermind")],
                ])
            )

        elif data == "admin_setchaos_prompt":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            await query.answer()
            await query.message.reply_text(
                "🌪️  Type: /setchaos <0-100>\n\nExample: /setchaos 75"
            )

        elif data == "admin_addadmin_info":
            await query.answer()
            await query.message.reply_text(
                "➕  Add Admin\n\nUsage:\n• Reply to a user's message + /addadmin\n• Or: /addadmin @username"
            )

        elif data == "admin_removeadmin_info":
            await query.answer()
            await query.message.reply_text(
                "➖  Remove Admin\n\nUsage:\n• Reply to a user's message + /removeadmin\n• Or: /removeadmin @username"
            )

        elif data == "admin_listadmins":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            admins_data = await db_manager.get_data("admins") or {"admins": []}
            current = admins_data.get("admins", [])
            lines = [
                "👑  B O T  A D M I N S", "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
                f"  Crown: Owner ({Config.OWNER_ID})\n",
            ]
            for i, aid in enumerate(current, 1):
                try:
                    au   = await client.get_users(aid)
                    name = get_user_name(au)
                except Exception:
                    name = f"User {aid}"
                lines.append(f"  {i}. {name}  ({aid})")
            if not current:
                lines.append("  No additional admins.")
            await edit("\n".join(lines), kb_admin_menu(True))

        # ──────────────── GAMES MENU ────────────────
        elif data == "menu_games":
            await edit(
                "🎮  G R O U P  G A M E S\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "These games are played in group chats!\n\n"
                "🥿  Joota Chupai Auction\n"
                "   /jootachupai  — start bidding war\n"
                "   /jointeam groom | bride  — pick your side\n"
                "   /startbidding  — begin once teams are set\n"
                "   /bid <amount> | pass  — groom's move\n"
                "   /demand accept | raise  — bride's move\n\n"
                "🤫  Who Said It?\n"
                "   /whosaidit  — start the quiz\n"
                "   /joingame   — join before it begins\n"
                "   /beginwsi   — host starts the game\n\n"
                "Go to your group and use the commands above!",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("🎉 Events",    callback_data="menu_events")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")],
                ])
            )

        # ──────────────── WSI VOTE (forwarded from games.py) ────────────────
        # games.py registers its own specific filter BEFORE this catch-all,
        # so wsi_vote_ callbacks are handled there; this branch is a safety net.
        elif data.startswith("wsi_vote_"):
            # Already handled by games.py's on_callback_query(filters.regex)
            await query.answer()

        # ──────────────── GIFT SHOP ────────────────
        # ──────────────── WEDDING LIST (admin) ────────────────
        elif data == "admin_weddinglist":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            text, kb = await _build_wedding_list_page(0)
            await edit(text, kb)

        elif data.startswith("admin_wdlist_pg_"):
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            try:
                pg = int(data.split("_")[-1])
            except ValueError:
                pg = 0
            text, kb = await _build_wedding_list_page(pg)
            await edit(text, kb)

        elif data == "admin_weddinglist_live":
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            text, kb = await _build_wedding_detail(0)
            await edit(text, kb)

        elif data.startswith("admin_wd_"):
            if not await is_admin(user_id):
                await query.answer("🚫 Admins only!", show_alert=True)
                return
            try:
                aid = int(data[len("admin_wd_"):])
            except ValueError:
                await query.answer("❓ Invalid ID.", show_alert=True)
                return
            text, kb = await _build_wedding_detail(aid)
            await edit(text, kb)

        elif data == "gift_shop":
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await edit("❌ No active wedding to send gifts to!", kb_back_main())
                return
            user  = await db_manager.get_user(user_id)
            coins = user.get("coins", 0) if user else 0
            bride = ws.get("bride", "Bride")
            groom = ws.get("groom", "Groom")
            lines = [
                "🛍️  G I F T  S H O P",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
                f"💰  Your balance: {coins} coins\n",
                f"Pick a gift for 👰 {bride} or 🎩 {groom}!\n",
            ]
            for key, (emoji, name, cost, rep, desc) in GIFT_CATALOGUE.items():
                lines.append(f"{emoji}  {name}  —  {cost}🪙  (+{rep} Rep)\n    {desc}")
            await edit("\n".join(lines), kb_gift_shop(coins))

        elif data.startswith("gift_buy_"):
            gift_key = data[len("gift_buy_"):]
            if gift_key not in GIFT_CATALOGUE:
                await query.answer("❓ Unknown gift!", show_alert=True)
                return
            emoji, name, cost, rep, desc = GIFT_CATALOGUE[gift_key]
            user  = await db_manager.get_user(user_id)
            coins = user.get("coins", 0) if user else 0
            ws    = await db_manager.get_wedding_state(WEDDING_ID)
            if coins < cost:
                await query.answer(f"❌ Not enough coins! Need {cost}, have {coins}.", show_alert=True)
                return
            await edit(
                f"🎁  G I F T  C O N F I R M\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"{emoji}  {name}\n"
                f"Cost: {cost}🪙\n"
                f"Bonus: +{rep} Reputation\n\n"
                f"Who would you like to gift this to?",
                kb_gift_recipients(gift_key, ws)
            )

        elif data.startswith("gift_send_"):
            # format: gift_send_{key}_bride or gift_send_{key}_groom
            parts    = data[len("gift_send_"):].rsplit("_", 1)
            gift_key = parts[0]
            target   = parts[1] if len(parts) == 2 else None
            if gift_key not in GIFT_CATALOGUE or target not in ("bride", "groom"):
                await query.answer("❓ Invalid gift target!", show_alert=True)
                return
            emoji, name, cost, rep, desc = GIFT_CATALOGUE[gift_key]
            user  = await db_manager.get_user(user_id)
            coins = user.get("coins", 0) if user else 0
            if coins < cost:
                await query.answer(f"❌ Not enough coins! Need {cost}.", show_alert=True)
                return
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            # Deduct coins, add rep, add to recipient's inventory
            await db_manager.update_user(user_id, {
                "coins":      coins - cost,
                "reputation": (user.get("reputation", 0) if user else 0) + rep,
            })
            if target == "bride":
                display_name  = ws.get("bride", "the Bride")
                recipient_tg_id = ws.get("bride_tg_id")
                recipient_tg    = ws.get("bride_tg", "the Bride")
            else:
                display_name  = ws.get("groom", "the Groom")
                recipient_tg_id = ws.get("groom_tg_id")
                recipient_tg    = ws.get("groom_tg", "the Groom")

            # Store gift in recipient's inventory if they have a TG account in the bot
            if recipient_tg_id:
                await db_manager.add_item_to_inventory(recipient_tg_id, f"{emoji} {name}", 1)
                # Log the gift with full details
                await db_manager.log_gift(
                    recipient_role  = target,
                    recipient_tg_id = recipient_tg_id,
                    sender_id       = user_id,
                    sender_name     = get_user_name(query.from_user),
                    gift_key        = gift_key,
                    gift_name       = name,
                    gift_emoji      = emoji,
                    wedding_id      = WEDDING_ID,
                )
                try:
                    sender_name = get_user_name(query.from_user)
                    await client.send_message(
                        recipient_tg_id,
                        f"🎁  YOU RECEIVED A GIFT!\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                        f"{emoji}  {name}\n\n"
                        f"Gifted to you by {sender_name} 🌹\n\n"
                        f"Description: {desc}\n\n"
                        f"Use /mygifts to see your full gift list!",
                        reply_markup=InlineKeyboardMarkup([
                            [InlineKeyboardButton("🎁 My Gift List", callback_data="gifts_mylist")],
                        ])
                    )
                except Exception:
                    pass

            sender_name = get_user_name(query.from_user)
            await edit(
                f"💝  G I F T  S E N T!\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"{emoji}  {name}  →  {display_name}\n\n"
                f"💰  -{cost} coins\n"
                f"✨  +{rep} Reputation for your generosity!\n\n"
                f"{'📱 A DM notification was sent to them!' if recipient_tg_id else '💌 Gift recorded (no TG linked)'}",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("🛍️ Gift Again", callback_data="gift_shop")],
                    [InlineKeyboardButton("🏠 Main Menu",  callback_data="menu_main")],
                ])
            )

        elif data == "gifts_mylist":
            ws = await db_manager.get_wedding_state(WEDDING_ID)
            bride_id = ws.get("bride_tg_id") if ws else None
            groom_id = ws.get("groom_tg_id") if ws else None
            if not ws or not ws.get("started"):
                await query.answer("❌ No active wedding!", show_alert=True)
                return
            if user_id not in (bride_id, groom_id):
                await query.answer("💌 Only the Bride & Groom can view this!", show_alert=True)
                return
            role = "Bride 👰" if user_id == bride_id else "Groom 🎩"
            text = await _build_gift_list(user_id)
            await edit(
                f"  — {role}'s Gift List —\n\n{text}",
                InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Refresh",    callback_data="gifts_mylist")],
                    [InlineKeyboardButton("🏠 Main Menu",  callback_data="menu_main")],
                ])
            )

        else:
            await query.answer("🤔 Unknown action.", show_alert=False)

    print("✅ All handlers & callbacks registered successfully!")

    return {
        "start": start_handler, "help": help_handler,
        "wedding": wedding_handler, "phases": phases_handler, "chaos": chaos_handler,
        "profile": profile_handler, "rep": rep_handler, "coins": coins_handler,
        "inventory": inventory_handler, "achievements": achievements_handler,
        "title": title_handler, "leaderboard": leaderboard_handler,
        "explore": explore_handler, "dance": dance_handler,
        "bless": bless_handler, "gift": gift_handler, "mygifts": my_gifts_handler, "event": event_handler,
        "accept": accept_invitation_handler, "decline": decline_invitation_handler,
        "myinvites": my_invites_handler, "invitecode": invite_code_handler,
        "invite": send_invite_handler, "admin": admin_handler,
        "startwedding": start_wedding_handler, "confirm": confirm_wedding_handler,
        "cancel": cancel_setup_handler, "nevermind": nevermind_handler,
        "nextphase": next_phase_handler, "setphase": set_phase_handler,
        "setchaos": set_chaos_handler, "endwedding": end_wedding_handler,
        "cancelwedding": cancel_wedding_command_handler, "weddinglist": wedding_list_handler,
        "guests": list_guests_handler,
        "sendupdate": send_update_to_guests_handler, "referrals": referrals_handler,
        "addadmin": add_admin_handler, "removeadmin": remove_admin_handler,
        "admins": list_admins_handler,
        "callback_router": callback_router,
        # Games handlers are registered directly on the client by setup_game_handlers()
    }