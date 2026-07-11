# Sam Pension Telegram Bot

A Telegram bot built for "Sam Pension" to allow users to view available rooms, check prices, and make booking requests. The bot communicates entirely in Amharic and includes a built-in Admin Interface for dynamic management of rooms, dynamic pricing, and automatic booking notifications.

## Features

- **Amharic Language Support**: All user-facing commands and responses are in Amharic.
- **"Dates First" Booking Flow**: Users select their check-in dates and duration first. The system automatically filters out booked rooms and only displays rooms that are available for the selected dates.
- **Fixed & Dynamic Pricing**: Admins set a fixed daily price for each room, with the option to apply temporary dynamic pricing (for holidays or special events) without altering the base price.
- **Automatic Admin Notifications**: Whenever a user submits a booking request, the admin receives an instant Telegram notification containing the booking details, payment screenshot, and inline Confirm/Reject buttons.
- **In-Bot Admin Interface**: Admins can add/edit rooms, manage dynamic prices, and approve/reject bookings directly inside Telegram.
- **Switchable Databases**: Built using SQLAlchemy (async). Easily switchable between SQLite (for local testing) and PostgreSQL (for production).

## Tech Stack

- **Python 3.10+**
- **[aiogram](https://aiogram.dev/)**: Asynchronous framework for Telegram Bot API.
- **[SQLAlchemy](https://www.sqlalchemy.org/)**: Database ORM (with `aiosqlite` for async SQLite).
- **Pydantic**: Data validation and schemas.

## Setup Instructions

### 1. Prerequisites
Ensure you have Python installed. Use a virtual environment:

```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Open `.env` and configure your settings:
- `TELEGRAM_BOT_TOKEN`: The token provided by [@BotFather](https://t.me/BotFather).
- `ADMIN_PASSWORD`: A secure password used to access the admin mode inside the bot.
- `ADMIN_TELEGRAM_ID`: Your personal Telegram ID (use @userinfobot to find it). This is required to receive automatic booking notifications.
- `DATABASE_URL`: By default, it uses a local SQLite database (`pension.db`).

### 4. Running the Bot
You have two options to run the application:

**Option A: Run only the Telegram bot**
```bash
python bot.py
```

**Option B: Run the FastAPI server and the bot together (Recommended)**
```bash
uvicorn main:app --reload
```

## How to Use

### Normal Users
Open the bot in Telegram and send `/start`. 
Use the interactive keyboard menu to view rooms or book a room. The bot will ask for your check-in date, duration, room preference, phone number, and a payment receipt.

### Administrators
To access the admin panel, send:
```
/admin <your_admin_password>
```
*(Example: `/admin admin123`)*

Once authenticated, you will see the Admin Menu and can use these commands:
- **➕ ክፍል ጨምር (Add Room)**: Add a new room with a description and fixed price.
- **📋 የተጠየቁ (View Requests)**: View pending booking requests.
- **`/block [room_id] [year] [month] [day] [duration]`**: Block a room for specific dates (e.g., for walk-in guests or maintenance).
- **`/unblock [block_id]`**: Unblock a previously blocked room.
- **`/setfixedprice [room_id] [price]`**: Permanently change a room's base fixed price.
- **`/setprice [room_id] [price] [year] [month] [day] [duration]`**: Apply a temporary dynamic price to a room for specific dates.

## Troubleshooting

- **Bot not responding?**
  Check your console logs. If you see a `TelegramNetworkError` or `Timeout`, it usually means Telegram's API (`api.telegram.org`) is blocked on your network. Try using a VPN. If the console is clear but the bot isn't responding, ensure that your `TELEGRAM_BOT_TOKEN` is correct.

## Deployment (Railway)

This application is ready to be deployed on [Railway](https://railway.app/). Follow these steps for a successful deployment:

1. **Create a PostgreSQL Database**: 
   Since Railway uses an ephemeral filesystem, the default SQLite database (`pension.db`) will be reset on every deployment. You must provision a PostgreSQL database in your Railway project.
2. **Environment Variables**:
   Add the following variables to your Railway service:
   - `TELEGRAM_BOT_TOKEN`: Your bot token
   - `ADMIN_PASSWORD`: Your admin password
   - `ADMIN_TELEGRAM_ID`: Your Telegram ID
   - `DATABASE_URL`: Reference the `DATABASE_URL` from your Railway PostgreSQL service. *(Note: The code automatically converts Railway's `postgresql://` URLs to `postgresql+asyncpg://` which is required for async database operations).*
3. **Custom Start Command**:
   In your Railway app settings under the **Deploy** section, set the **Custom Start Command** to:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port $PORT
   ```
   Railway will automatically assign the `$PORT` variable and expose your API endpoints.
4. **Deploy**:
   Link your GitHub repository to Railway, and it will automatically build and deploy your application using Python.
