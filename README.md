# WeddingVerse AI: The Ultimate Living Wedding Universe Bot

## 💍 Project Overview

WeddingVerse AI is not just a Telegram bot; it is a fully simulated, persistent, multiplayer MMORPG experience set within the magical chaos of a grand wedding celebration. We aim to transform a simple chat group into a vibrant, living world where every interaction tells a story, and no two weddings are ever the same.

This project utilizes an advanced asynchronous architecture with local JSON persistence to create a rich, dynamic, and highly interactive social simulation environment.

---

## ⚙️ Technical Architecture & Design Principles

### Core Vision
The goal is immersion. Users should forget they are using Telegram. The group must feel like a bustling, dramatic, and joyous real-life wedding venue filled with traditions, rivalries, secrets, and legendary moments.

### Technology Stack
*   **Language:** Python 3.10+
*   **Framework:** Pyrogram (Asynchronous Telegram API)
*   **Persistence Layer:** Local JSON Files (`data/` directory). *Crucially, this project avoids external databases like MongoDB for portability and simplicity.*
*   **Concurrency:** `asyncio` and `threading.Lock()` are used extensively to ensure safe, atomic file writes across concurrent operations (especially critical on Windows 11).

### Data Structure & Persistence (`data/`)
All game state is managed through structured JSON files:
*   `users.json`: User profiles, basic stats.
*   `groups.json`: Group metadata and admin roles.
*   `weddings.json`: Core wedding event data (current phase, status).
*   `inventory.json`: Player item ownership.
*   `reputation.json`: Reputation scores and ranks.
*   `coins.json`: Economy tracking (Coins, Roses, Tickets, etc.).
*   `achievements.json`: Global achievement records.
*   `events_history.json`: Log of all major events/stories.
*   `secrets.json`: Discoverable lore and hidden facts.
*   `quests.json`: Active and completed quests.
*   `titles.json`: Permanent titles earned by players.

---

## ✨ Core Game Systems Implemented

### 👑 Role & Admin System
A robust, permission-based hierarchy ensures smooth moderation and game management:
1.  **Owner:** Full control.
2.  **Sudo Admin:** Manages core wedding mechanics (phases, global settings).
3.  **Wedding Admin:** Manages specific event logistics for the current wedding.
4.  **Event Host:** Triggers/manages live events.
5.  **Moderator:** Anti-spam and general group management.

### 🗺️ The Wedding Journey (Phases)
The narrative is structured around 15 distinct, sequential phases, ensuring a natural progression of the story:
*   Invitation Ceremony $\rightarrow$ RSVP Registration $\rightarrow$ Haldi Function $\rightarrow$ Mehendi Function $\rightarrow$ Sangeet Night $\rightarrow$ Baraat Journey $\rightarrow$ Bride Side Gatekeeping $\rightarrow$ Joota Chupai $\rightarrow$ Seven Vows $\rightarrow$ Wedding Feast $\rightarrow$ Photography Sessions $\rightarrow$ Bouquet Toss $\rightarrow$ Reception $\rightarrow$ After Party $\rightarrow$ Award Ceremony.

### 🌟 Reputation & Economy
*   **Reputation System:** Actions (Dancing, Helping, Winning) grant points, leading to escalating ranks (Guest $\rightarrow$ VIP Guest $\rightarrow$ Wedding Legend $\rightarrow$ Royal Family).
*   **Economy System:** Players earn and spend various currencies (Golden Roses, Gift Tokens, Lucky Tickets) through participation and discovery.

### 🎭 Dynamic Event Engine (The Heart of the Bot)
This system is designed to be constantly active and unpredictable. It manages dozens of mini-games and narrative triggers:
*   **Chaos System:** A dynamic level (0-100) that dictates event intensity, ranging from peaceful traditions to full-blown food fights and monkey invasions.
*   **Live Events:** Lost Ring, DJ Failure, Spy Mission, Confession Booth, etc.
*   **Hidden World/Quests:** Players can `/explore` areas (Garden, Buffet, Rooftop) to trigger secret discoveries, finding Ancient Relics or Golden Roses.
*   **Drama & Conflict:** Random family incidents (Angry Uncle, Jealous Cousin) force players to take sides and participate in role-playing drama.

### 🏆 Specialized Mini-Games & Activities
The `events_games.py` module is a massive hub containing fully implemented systems:
*   **Talent Show:** Singing, Poetry, Stand-Up Comedy (Audience voting).
*   **Food Festival:** Buffet Races and Secret Dish Challenges.
*   **Decoration Festival:** Contribution tracking for venue beautification.
*   **Matchmaker System:** Fun relationship quizzes and anonymous admirer events.
*   **Kids Chaos System:** Random mischief triggers (Balloon Theft, Water Gun Attack).
*   **Flash Mob/Dance:** Group participation mechanics with energy scoring.
*   **Puzzle Master:** Logic riddles and treasure map challenges.
*   **Midnight Mysteries & Legendary Events:** Rare, high-impact events (Ghost Bride Rumor, Golden Elephant Arrival) that define the wedding's lore.

---

## 🚀 Getting Started

### Prerequisites
Ensure you have Python 3.8+ installed on your system.

### Installation Steps
1.  **Clone Repository:** Clone the project directory.
2.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Setup Environment Variables:** Create a `.env` file in the root directory and add your bot token:
    ```ini
    # .env
    BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
    OWNER_ID=YOUR_USER_ID
    ```

### Running the Bot
Execute the main script:
```bash
python main.py
```

---

## 📜 Command Reference

| Command | Description | Permissions Required |
| :--- | :--- | :--- |
| `/start` | Registers a new user and initiates the wedding experience. | None |
| `/wedding` | Checks the current status of the wedding phase and overall progress. | All |
| `/profile` | Views your personal stats, reputation rank, and titles. | All |
| `/leaderboard` | Displays top players based on Reputation or Chaos Score. | All |
| `/inventory` | Lists all items (gifts, keys) you possess. | All |
| `/explore` | Initiates a random exploration event in the venue areas. | All |
| `/event` | Shows details of the current active live event/mini-game. | All |
| `/gift @user` | Sends a physical or virtual gift to another player. | All |
| `/title` | Views your permanent titles and associated lore. | All |
| `/achievements` | Lists earned achievements and their rewards. | All |
| `/rep` | Checks current Reputation score and rank. | All |
| `/chaos` | Displays the current Chaos Level of the wedding venue. | All |
| `/dance` | Participates in a dance event, contributing to group energy. | All |
| `/bless @user` | Blesses another guest, granting reputation points. | All |
| `/admin` | Opens the administrative panel (Owner/Sudo only). | Admin Roles |

---

## ⚠️ Development Notes & Best Practices

*   **Concurrency Safety:** Due to the high volume of concurrent reads/writes across multiple JSON files, all file I/O operations must be wrapped using `asyncio.to_thread()` and protected by `threading.Lock` instances to prevent race conditions and data corruption.
*   **Story Generation:** The AI personality layer (in `handlers.py`) must prioritize narrative flow over simple command responses. Every action should generate a dramatic, descriptive story segment.
*   **Scalability:** The modular design allows new event types or phases to be added by simply expanding the logic in `events_games.py` and updating the state machine in `wedding_phases.py`.