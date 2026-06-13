import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

API_ID = int(os.getenv("API_ID", 0))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", 0))  
REQUIRED_GROUP_ID = int(os.getenv("REQUIRED_GROUP_ID", 0)) or None
DB_PATH = os.getenv("DB_PATH", "weddingverse.db")

class Config:
    """
    Global configuration class for the WeddingVerse Bot.
    Loads settings from environment variables and defines constants.
    """
    # --- Core Credentials ---
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    API_ID = int(os.getenv("API_ID", 0))
    API_HASH = os.getenv("API_HASH")
    OWNER_ID = int(os.getenv("OWNER_ID", 0))  # FIXED: Added this line
    REQUIRED_GROUP_ID = int(os.getenv("REQUIRED_GROUP_ID", 0)) or None

    # --- Database/Storage Configuration ---
    DATA_DIR = "data"
    
    # List of all required JSON files in the data directory
    DB_FILES = [
        "users.json", 
        "groups.json", 
        "weddings.json", 
        "inventory.json", 
        "reputation.json", 
        "coins.json", 
        "achievements.json", 
        "events_history.json", 
        "secrets.json", 
        "quests.json", 
        "titles.json",
        "admins.json",
        "referrals.json"
    ]

    # --- System Constants ---
    DEFAULT_COINS = 100
    INITIAL_REPUTATION = 5
    MAX_CHAOS_LEVEL = 100
    
    # Cooldowns (in seconds)
    COOLDOWN_GIFT = 60
    COOLDOWN_EXPLORE = 30

    # --- Role Definitions ---
    ROLES = {
        "Owner": 5,
        "Sudo Admin": 4,
        "Wedding Admin": 3,
        "Event Host": 2,
        "Moderator": 1,
        "Guest": 0
    }


# Initialize the data directory if it doesn't exist (for robustness)
if not os.path.exists(Config.DATA_DIR):
    os.makedirs(Config.DATA_DIR)

# Basic validation check
if not Config.BOT_TOKEN:
    print("WARNING: BOT_TOKEN not found in .env file. Bot will likely fail to initialize.")