# 🎮 Telegram Game Bot MVP

A comprehensive Telegram bot for playing group games (Mafia, Durak, Kozel) with built-in moderation, VIP subscription system, and multi-language support.

## ✨ Features

### 🎭 Games
- **Mafia** (Fully implemented) - Social deduction game with multiple roles
  - Roles: Citizen, Mafia, Don, Doctor, Sheriff, Maniac (VIP)
  - 4-20 players support
  - Automated night/day phases with timers
  - Voting system and win condition detection
- **Durak** (Coming soon) - Russian card game
- **Kozel** (Coming soon) - Team card game

### 🛡️ Patrol & Moderation
- Spam and flood detection
- Link filtering with whitelist support
- New member captcha verification
- Warning system (3 strikes)
- Automatic mute/kick/ban escalation
- Configurable per-chat rules

### 💰 Monetization
- **VIP Subscription** - Premium features and roles
- **Coin Economy** - Virtual currency system
  - Daily bonuses
  - Game rewards (win/loss)
  - In-game shop
- **Payment Integration**
  - Click payment provider (Uzbekistan)
  - Telegram Stars support

### 🌐 Multi-Language Support
- **3 Languages**: Uzbek (UZ), Russian (RU), English (EN)
- Complete i18n system with no hardcoded strings
- Per-user language preference

### 👑 Admin Panel
- User statistics dashboard
- Broadcast messaging
- Manual coin/VIP assignment
- Global user ban/unban
- Economy control

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/Bahrom20011804/telegram-game-bot.git
cd telegram-game-bot
```

2. **Create environment file**
```bash
cp .env.example .env
```

3. **Edit .env with your settings**
```env
BOT_TOKEN=your_bot_token_here
ADMIN_USER_ID=your_telegram_user_id
DB_URL=postgresql+asyncpg://bot:botpass@postgres:5432/gamebot
REDIS_URL=redis://redis:6379/0
CLICK_MERCHANT_ID=your_click_merchant_id
CLICK_SECRET_KEY=your_click_secret_key
REQUIRED_CHANNEL_ID=-100xxxxxxxxxx
```

4. **Start the bot with Docker**
```bash
docker-compose up -d
```

5. **Check logs**
```bash
docker-compose logs -f bot
```

### Manual Setup (Without Docker)

1. **Install Python 3.11+**

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Setup PostgreSQL**
```bash
# Create database
createdb gamebot

# Update .env with your database URL
DB_URL=postgresql+asyncpg://user:pass@localhost:5432/gamebot
```

4. **Setup Redis**
```bash
# Start Redis server
redis-server

# Update .env
REDIS_URL=redis://localhost:6379/0
```

5. **Run database migrations**
```bash
alembic upgrade head
```

6. **Start the bot**
```bash
python -m app.main
```

## 📖 Bot Commands

### User Commands
- `/start` - Start bot and choose language
- `/games` - Show game menu (in groups only)
- `/help` - Show help message
- `/lang` - Change language

### Mafia Game Commands (In Group)
- `/mafia` - Create Mafia game lobby
- `/join` - Join active game
- `/leave` - Leave lobby
- `/start_game` - Start game (lobby creator)

### Admin Commands (Bot Owner Only)
- `/admin` - Admin panel
- `/admin stats` - View statistics
- `/admin broadcast <message>` - Broadcast to all users
- `/admin give_vip <user_id> <days>` - Give VIP
- `/admin give_coins <user_id> <amount>` - Give coins
- `/admin ban <user_id>` - Global ban
- `/admin unban <user_id>` - Unban user

### Patrol Commands (Group Admins)
- `/patrol on` - Enable patrol system
- `/patrol off` - Disable patrol system
- `/patrol settings` - Open patrol settings
- `/warn <reply>` - Warn user
- `/unwarn <reply>` - Remove warning
- `/mute <reply> <duration>` - Mute user
- `/ban <reply>` - Ban user

## 🏗️ Architecture

### Project Structure
```
app/
├── __init__.py
├── main.py                 # Entry point
├── config.py              # Configuration
├── core/                  # Core systems
│   ├── i18n.py           # Internationalization
│   ├── locales/          # Translation files
│   ├── permissions.py    # RBAC
│   ├── rate_limit.py     # Rate limiting
│   ├── session_manager.py
│   ├── scheduler.py
│   └── middlewares.py
├── db/                    # Database layer
│   ├── database.py       # PostgreSQL connection
│   ├── redis.py          # Redis connection
│   ├── models.py         # SQLAlchemy models
│   └── repositories/     # Data access layer
├── games/                 # Game modules
│   ├── hub/              # Game selection
│   ├── mafia/            # Mafia game
│   │   ├── engine.py     # Game logic
│   │   ├── roles.py      # Role definitions
│   │   ├── states.py     # Game states
│   │   └── handlers.py   # Command handlers
│   ├── durak/            # Durak (stub)
│   └── kozel/            # Kozel (stub)
├── patrol/               # Moderation system
├── economy/              # Coin & rewards
├── access/               # VIP & payments
├── admin/                # Admin panel
└── common/               # Shared utilities
```

### Technology Stack
- **Framework**: aiogram 3.x (Telegram Bot API)
- **Database**: PostgreSQL with asyncpg
- **Cache**: Redis
- **ORM**: SQLAlchemy (async)
- **Migrations**: Alembic
- **Config**: Pydantic Settings

### Database Schema
See [Database Schema Documentation](docs/database.md) for complete table definitions.

Key tables:
- `users` - User profiles and preferences
- `chats` - Group chats
- `game_sessions` - Active game sessions
- `game_players` - Players in games
- `wallets` - User coin balances
- `subscriptions` - VIP subscriptions
- `patrol_rules` - Per-chat moderation settings

## 🎮 Mafia Game Flow

1. **Lobby Phase** (5 min timeout)
   - Players join via inline button
   - Min 4, max 20 players
   - Creator can start early

2. **Starting Phase**
   - Roles assigned randomly
   - Role info sent via DM
   - Game begins

3. **Night Phase** (60s)
   - Mafia votes on target
   - Doctor chooses who to heal
   - Sheriff checks a player
   - Maniac (VIP) chooses target

4. **Day Phase** (90s)
   - Announce night results
   - Discussion time

5. **Voting Phase** (60s)
   - Vote to eliminate a player
   - Majority wins

6. **Resolve Phase**
   - Apply elimination
   - Last words (15s)
   - Check win condition

7. **Game End**
   - Announce winner
   - Reveal roles
   - Distribute rewards

## 🌍 Internationalization

All user-facing text is in JSON locale files:
- `app/core/locales/uz.json` - Uzbek
- `app/core/locales/ru.json` - Russian
- `app/core/locales/en.json` - English

Example usage in code:
```python
await message.answer(i18n("core.start.welcome", name=user.first_name))
```

## 🔒 Security

- Rate limiting on all user actions
- Input validation and sanitization
- Role-based access control (RBAC)
- Secure payment webhook verification
- SQL injection prevention (parameterized queries)
- No hardcoded secrets (environment variables)

## 🧪 Testing

```bash
# Run tests (when implemented)
pytest

# Run with coverage
pytest --cov=app
```

## 📊 Monitoring

View logs:
```bash
docker-compose logs -f bot
```

Access database:
```bash
docker-compose exec postgres psql -U bot -d gamebot
```

Access Redis:
```bash
docker-compose exec redis redis-cli
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- aiogram community for the excellent Telegram bot framework
- PostgreSQL and Redis teams for robust data solutions
- Contributors and testers

## 📧 Support

For questions or issues:
- Open an issue on GitHub
- Contact: [Your contact information]

---

Made with ❤️ for the Telegram gaming community
