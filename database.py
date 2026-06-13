import os
import json
import asyncio
import threading
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
load_dotenv()

API_ID = int(os.getenv("API_ID", 0))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", 0))
DB_PATH = os.getenv("DB_PATH", "weddingverse.db")

# --- Configuration ---
DATA_DIR = "data"
FILE_MAP = {
    "users": "users.json",
    "groups": "groups.json",
    "weddings": "weddings.json",
    "inventory": "inventory.json",
    "reputation": "reputation.json",
    "coins": "coins.json",
    "achievements": "achievements.json",
    "events_history": "events_history.json",
    "secrets": "secrets.json",
    "quests": "quests.json",
    "titles": "titles.json",
    "admins": "admins.json",
    "referrals": "referrals.json",
    "gifts_log": "gifts_log.json",
    "wedding_archive": "wedding_archive.json",
}

# Global lock for file writing safety (especially important on Windows)
file_lock = threading.Lock()

class DatabaseManager:
    """
    Manages all asynchronous interactions with local JSON files, 
    ensuring thread-safe and non-blocking I/O operations.
    """

    def __init__(self):
        self._ensure_data_directory()

    def _get_filepath(self, key: str) -> str:
        """Returns the full path for a given data key."""
        if key not in FILE_MAP:
            raise ValueError(f"Unknown data key: {key}")
        return os.path.join(DATA_DIR, FILE_MAP[key])

    def _ensure_data_directory(self):
        """Creates the data directory if it doesn't exist."""
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)
            print(f"Created data directory: {DATA_DIR}")

    async def _load_data(self, key: str) -> Dict[str, Any]:
        """Asynchronously loads data from a specified JSON file."""
        filepath = self._get_filepath(key)
        
        def sync_load():
            if not os.path.exists(filepath):
                return {}
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if not isinstance(data, dict):
                        return {}
                    return data
            except json.JSONDecodeError:
                print(f"Warning: {filepath} contains invalid JSON. Starting with empty data.")
                return {}
            except Exception as e:
                print(f"Error loading {filepath}: {e}")
                return {}

        return await asyncio.to_thread(sync_load)

    async def _save_data(self, key: str, data: Dict[str, Any]) -> None:
        """Asynchronously saves data to a specified JSON file using a lock."""
        filepath = self._get_filepath(key)

        def sync_save():
            with file_lock:
                try:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=4)
                except Exception as e:
                    print(f"CRITICAL ERROR saving {key} to {filepath}: {e}")

        await asyncio.to_thread(sync_save)

    async def initialize_all_data(self):
        """Initializes all required JSON files if they do not exist."""
        print("Initializing database structure...")
        for key, filename in FILE_MAP.items():
            filepath = os.path.join(DATA_DIR, filename)
            if not os.path.exists(filepath):
                initial_data: Dict[str, Any] = {}
                if key == "weddings":
                    initial_data = {}
                elif key == "admins":
                    initial_data = {"admins": []}
                elif key == "referrals":
                    initial_data = {}

                try:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(initial_data, f, indent=4)
                    print(f"Initialized {filename}")
                except Exception as e:
                    print(f"Failed to initialize {filename}: {e}")

    # ======================================================================
    # PUBLIC API METHODS (High-Level Interactions)
    # ======================================================================

    async def get_data(self, key: str) -> Dict[str, Any]:
        """Generic getter for any dataset."""
        return await self._load_data(key)

    async def save_data(self, key: str, data: Dict[str, Any]) -> None:
        """Generic setter/saver for any dataset."""
        await self._save_data(key, data)

    # --- User Management ---

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves a single user profile by ID."""
        users = await self.get_data("users")
        return users.get(str(user_id))

    async def update_user(self, user_id: int, updates: Dict[str, Any]) -> None:
        """Updates specific fields for a user."""
        users = await self.get_data("users")
        if str(user_id) not in users:
            users[str(user_id)] = {"id": user_id, "username": None, "reputation": 100, "coins": 500, "achievements": [], "titles": ["Guest"]}
        
        current_user = users[str(user_id)]
        current_user.update(updates)
        users[str(user_id)] = current_user
        await self.save_data("users", users)

    # --- Economy & Status Systems ---

    async def update_reputation(self, user_id: int, change: int) -> None:
        """Updates a user's reputation score."""
        user = await self.get_user(user_id)
        if not user:
            print(f"Warning: Cannot update rep for non-existent user {user_id}")
            return

        current_rep = user.get("reputation", 0)
        new_rep = max(0, current_rep + change)
        await self.update_user(user_id, {"reputation": new_rep})

    async def update_coins(self, user_id: int, amount: int) -> None:
        """Updates a user's coin balance."""
        user = await self.get_user(user_id)
        if user:
            current_coins = user.get("coins", 0)
            await self.update_user(user_id, {"coins": current_coins + amount})

    async def add_achievement(self, user_id: int, achievement_name: str, coin_reward: int = 0, rep_reward: int = 0) -> bool:
        """Adds an achievement to a user's record."""
        user = await self.get_user(user_id)
        if not user:
            return False
        
        achievements = user.get("achievements", [])
        if achievement_name not in achievements:
            achievements.append(achievement_name)
            await self.update_user(user_id, {"achievements": achievements})
            
            if coin_reward > 0 or rep_reward > 0:
                new_coins = user.get("coins", 0) + coin_reward
                new_rep = user.get("reputation", 0) + rep_reward
                await self.update_user(user_id, {"coins": new_coins, "reputation": new_rep})
            return True
        return False

    # --- Wedding State Management ---

    async def get_wedding_state(self, group_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves the current state of a specific wedding."""
        weddings = await self.get_data("weddings")
        return weddings.get(str(group_id))

    async def save_wedding_state(self, group_id: int, state: Dict[str, Any]) -> None:
        """Saves or updates the entire wedding state."""
        weddings = await self.get_data("weddings")
        weddings[str(group_id)] = state
        await self.save_data("weddings", weddings)

    # --- Inventory & Assets ---

    async def get_inventory(self, user_id: int) -> Dict[str, Any]:
        """Retrieves a user's inventory."""
        inv = await self.get_data("inventory")
        return inv.get(str(user_id), {})

    async def add_item_to_inventory(self, user_id: int, item_key: str, quantity: int = 1) -> bool:
        """Adds an item to a user's inventory."""
        inv = await self.get_data("inventory")
        user_inventory = inv.get(str(user_id), {})
        user_inventory[item_key] = user_inventory.get(item_key, 0) + quantity
        inv[str(user_id)] = user_inventory
        await self.save_data("inventory", inv)
        return True

    async def remove_item_from_inventory(self, user_id: int, item_key: str, quantity: int = 1) -> bool:
        """Removes an item from a user's inventory."""
        inv = await self.get_data("inventory")
        user_inventory = inv.get(str(user_id), {})
        
        if item_key in user_inventory and user_inventory[item_key] >= quantity:
            user_inventory[item_key] -= quantity
            if user_inventory[item_key] <= 0:
                del user_inventory[item_key]
            inv[str(user_id)] = user_inventory
            await self.save_data("inventory", inv)
            return True
        return False

    # --- Titles ---

    async def get_titles(self, user_id: int) -> List[str]:
        """Retrieves a user's titles."""
        user = await self.get_user(user_id)
        if user:
            return user.get("titles", ["Guest"])
        return ["Guest"]

    async def add_title(self, user_id: int, title: str) -> bool:
        """Adds a title to a user's collection."""
        user = await self.get_user(user_id)
        if not user:
            return False
        
        titles = user.get("titles", ["Guest"])
        if title not in titles:
            titles.append(title)
            await self.update_user(user_id, {"titles": titles})
            return True
        return False

    # --- Referral System ---

    async def add_referral(self, wedding_id: int, inviter_id: int, invited_id: int) -> bool:
        """Track who invited whom to a wedding"""
        referrals = await self.get_data("referrals")
        if not referrals:
            referrals = {}
        
        wedding_key = str(wedding_id)
        if wedding_key not in referrals:
            referrals[wedding_key] = {}
        
        if str(invited_id) not in referrals[wedding_key]:
            referrals[wedding_key][str(invited_id)] = {
                "invited_by": inviter_id,
                "invited_at": str(asyncio.get_running_loop().time()),
                "accepted": False
            }
            await self.save_data("referrals", referrals)
            return True
        return False

    async def mark_referral_accepted(self, wedding_id: int, invited_id: int) -> bool:
        """Mark a referral as accepted"""
        referrals = await self.get_data("referrals")
        if not referrals:
            return False
        
        wedding_key = str(wedding_id)
        if wedding_key in referrals and str(invited_id) in referrals[wedding_key]:
            referrals[wedding_key][str(invited_id)]["accepted"] = True
            referrals[wedding_key][str(invited_id)]["accepted_at"] = str(asyncio.get_running_loop().time())
            await self.save_data("referrals", referrals)
            return True
        return False

    async def get_referrals_by_inviter(self, wedding_id: int, inviter_id: int) -> list:
        """Get all users invited by a specific person"""
        referrals = await self.get_data("referrals")
        if not referrals:
            return []
        
        wedding_key = str(wedding_id)
        if wedding_key not in referrals:
            return []
        
        invited_list = []
        for invited_id, data in referrals[wedding_key].items():
            if data.get("invited_by") == inviter_id:
                invited_list.append({
                    "invited_id": int(invited_id),
                    "invited_at": data.get("invited_at"),
                    "accepted": data.get("accepted", False),
                    "accepted_at": data.get("accepted_at")
                })
        return invited_list

    async def get_referral_stats(self, wedding_id: int) -> dict:
        """Get referral statistics for a wedding"""
        referrals = await self.get_data("referrals")
        if not referrals:
            return {"total": 0, "accepted": 0, "pending": 0, "top_inviters": {}}
        
        wedding_key = str(wedding_id)
        if wedding_key not in referrals:
            return {"total": 0, "accepted": 0, "pending": 0, "top_inviters": {}}
        
        total = len(referrals[wedding_key])
        accepted = sum(1 for data in referrals[wedding_key].values() if data.get("accepted", False))
        
        inviter_counts = {}
        for data in referrals[wedding_key].values():
            inviter = data.get("invited_by")
            if inviter:
                inviter_counts[inviter] = inviter_counts.get(inviter, 0) + 1
        
        top_inviters = dict(sorted(inviter_counts.items(), key=lambda x: x[1], reverse=True)[:5])
        
        return {
            "total": total,
            "accepted": accepted,
            "pending": total - accepted,
            "top_inviters": top_inviters
        }


    async def archive_wedding(self, wedding_state: dict) -> int:
        """Saves a completed/cancelled wedding snapshot to the archive. Returns the new archive ID."""
        import time
        archive = await self.get_data("wedding_archive")
        # Archive is a dict keyed by sequential integer IDs
        next_id = max((int(k) for k in archive.keys()), default=0) + 1
        snapshot = dict(wedding_state)
        snapshot["archive_id"]  = next_id
        snapshot["archived_at"] = int(time.time())
        archive[str(next_id)] = snapshot
        await self.save_data("wedding_archive", archive)
        return next_id

    async def get_all_archived_weddings(self) -> list:
        """Returns all archived weddings sorted by archive_id descending (newest first)."""
        archive = await self.get_data("wedding_archive")
        weddings = list(archive.values())
        weddings.sort(key=lambda w: w.get("archive_id", 0), reverse=True)
        return weddings

    async def get_archived_wedding(self, archive_id: int) -> dict | None:
        """Returns a single archived wedding by its archive ID."""
        archive = await self.get_data("wedding_archive")
        return archive.get(str(archive_id))

    async def log_gift(self, recipient_role: str, recipient_tg_id: int,
                       sender_id: int, sender_name: str,
                       gift_key: str, gift_name: str, gift_emoji: str,
                       wedding_id: int) -> None:
        """Appends a gift record to the gifts log."""
        import time
        log = await self.get_data("gifts_log")
        key = str(recipient_tg_id)
        if key not in log:
            log[key] = []
        log[key].append({
            "gift_key":     gift_key,
            "gift_name":    gift_name,
            "gift_emoji":   gift_emoji,
            "sender_id":    sender_id,
            "sender_name":  sender_name,
            "recipient_role": recipient_role,   # "bride" or "groom"
            "wedding_id":   wedding_id,
            "timestamp":    int(time.time()),
        })
        await self.save_data("gifts_log", log)

    async def get_gifts_for_user(self, tg_id: int) -> list:
        """Returns all gift records for a given TG user ID."""
        log = await self.get_data("gifts_log")
        return log.get(str(tg_id), [])


# Singleton instance for easy access throughout the bot
db_manager: DatabaseManager = DatabaseManager()

async def initialize_database():
    """Public function to run initialization."""
    await db_manager.initialize_all_data()

if __name__ == '__main__':
    import asyncio
    asyncio.run(initialize_database())