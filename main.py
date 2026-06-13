import asyncio
import os
import signal
from dotenv import load_dotenv
from pyrogram import Client, idle

from config import Config
from database import DatabaseManager
from handlers import setup_handlers

# --- Initialization ---

def get_api_credentials():
    """Loads API credentials from environment variables."""
    load_dotenv()
    
    api_id = os.getenv("API_ID")
    api_hash = os.getenv("API_HASH")
    bot_token = os.getenv("BOT_TOKEN")
    
    if not all([api_id, api_hash, bot_token]):
        print("ERROR: Missing API credentials in .env file")
        print("Required: API_ID, API_HASH, BOT_TOKEN")
        return None
    
    return {
        'API_ID': int(api_id),
        'API_HASH': api_hash,
        'BOT_TOKEN': bot_token
    }

async def main_async():
    """Async main function to run the bot."""
    print("--- WeddingVerse AI Initializing ---")

    # 1. Load Environment Variables
    api_credentials = get_api_credentials()

    if not api_credentials:
        print("FATAL ERROR: Could not load API credentials. Check .env file.")
        return

    # 2. Initialize Database Manager
    try:
        db_manager = DatabaseManager()
        await db_manager.initialize_all_data()
        print("Database structure initialized successfully in 'data/' folder.")
    except Exception as e:
        print(f"FATAL ERROR during database initialization: {e}")
        return

    # 3. Initialize Economy Manager (requires running event loop)
    try:
        from economy_reputation import economy_manager
        await economy_manager.initialize()
        print("Economy manager initialized.")
    except Exception as e:
        print(f"WARNING: Economy manager init failed: {e}")

    # 4. Initialize Pyrogram Client
    api_id = api_credentials['API_ID']
    api_hash = api_credentials['API_HASH']
    bot_token = api_credentials['BOT_TOKEN']

    app = Client(
        "weddingverse_client",
        api_id=api_id,
        api_hash=api_hash,
        bot_token=bot_token
    )

    # 4. Setup Handlers
    setup_handlers(app)

    print("\n=======================================")
    print("✨ WeddingVerse AI is Online! ✨")
    print("The grand celebration awaits!")
    print("=======================================\n")

    # 5. Start the client
    await app.start()

    # 6. Register bot commands so Telegram's / menu is clean and accurate
    from pyrogram.types import BotCommand
    await app.set_bot_commands([
        BotCommand("start",        "Register & welcome message"),
        BotCommand("wedding",      "Current wedding status & phase"),
        BotCommand("phases",       "All 15 phases with progress"),
        BotCommand("accept",       "Accept wedding invitation"),
        BotCommand("decline",      "Decline invitation"),
        BotCommand("invite",       "Invite a friend"),
        BotCommand("myinvites",    "See who you invited"),
        BotCommand("invitecode",   "Get your invite message"),
        BotCommand("explore",      "Find treasures"),
        BotCommand("dance",        "Show your moves"),
        BotCommand("bless",        "Bless someone or the couple"),
        BotCommand("gift",         "Send a gift (reply to someone)"),
        BotCommand("mygifts",      "Bride & Groom: view your gift list"),
        BotCommand("event",        "Trigger a random event"),
        BotCommand("chaos",        "Chaos meter"),
        BotCommand("profile",      "Your stats"),
        BotCommand("jootachupai",  "Start Joota Chupai bidding game"),
        BotCommand("jointeam",     "Join groom/bride side"),
        BotCommand("startbidding", "Begin the auction"),
        BotCommand("bid",          "Place a bid (groom side)"),
        BotCommand("demand",       "Accept/raise demands (bride side)"),
        BotCommand("whosaidit",    "Start Who Said It? game"),
        BotCommand("joingame",     "Join Who Said It?"),
        BotCommand("beginwsi",     "Begin the Who Said It? game"),
        BotCommand("chair",        "Musical Chairs (5 players)"),
        BotCommand("emoji",        "Guess The Wedding Emoji"),
        BotCommand("typefast",     "Fast Typing Race"),
        BotCommand("foodrush",     "Food Rush"),
        BotCommand("giftdrop",     "Lucky Gift Drop"),
        BotCommand("monkey",       "Monkey Attack"),
        BotCommand("confetti",     "Confetti Storm"),
        BotCommand("ring",         "Ring Hunt"),
        BotCommand("gate",         "Gate Crasher"),
        BotCommand("cake",         "Cake Rescue"),
        BotCommand("dhol",         "Baraat Beat"),
        BotCommand("letter",       "Love Letter Scramble"),
        BotCommand("scramble",     "Wedding Word Scramble"),
        BotCommand("react",        "Reaction Shot"),
        BotCommand("mic",          "Mic Grab"),
        BotCommand("rep",          "Reputation & rank"),
        BotCommand("coins",        "Coin balance"),
        BotCommand("inventory",    "Your items"),
        BotCommand("leaderboard",  "Top players"),
        BotCommand("title",        "Your titles"),
        BotCommand("achievements", "Earned awards"),
        BotCommand("admin",        "Admin panel (admins only)"),
        BotCommand("startwedding", "Begin ceremony (admins only)"),
        BotCommand("nextphase",    "Advance to next phase (admins only)"),
        BotCommand("setphase",     "Jump to phase 1-15 (admins only)"),
        BotCommand("endwedding",   "End ceremony (admins only)"),
        BotCommand("cancelwedding","Cancel wedding (admins only)"),
        BotCommand("weddinglist",  "All past & live weddings (admins only)"),
        BotCommand("sendupdate",   "Send update to all guests (admins only)"),
        BotCommand("guests",       "View guest list (admins only)"),
        BotCommand("referrals",    "Referral stats (admins only)"),
        BotCommand("setchaos",     "Set chaos level (admins only)"),
        BotCommand("addadmin",     "Add bot admin (owner only)"),
        BotCommand("removeadmin",  "Remove bot admin (owner only)"),
        BotCommand("admins",       "List all bot admins (owner only)"),
        BotCommand("help",         "Full command list"),
    ])
    print("✅ Bot commands registered with Telegram.")
    
    # Keep the bot running until interrupted
    try:
        await idle()
    except KeyboardInterrupt:
        print("\n[SYSTEM] Bot shutting down gracefully...")
    finally:
        await app.stop()

def main():
    """Entry point for the bot."""
    # Handle Ctrl+C gracefully on Windows
    if os.name == 'nt':  # Windows
        loop = asyncio.ProactorEventLoop()
        asyncio.set_event_loop(loop)
    else:  # Linux/Mac
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    try:
        loop.run_until_complete(main_async())
    except KeyboardInterrupt:
        print("\n[SYSTEM] Bot shutting down gracefully...")
    except Exception as e:
        print(f"\n[CRITICAL FAILURE] An unhandled error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        loop.close()

if __name__ == "__main__":
    main()