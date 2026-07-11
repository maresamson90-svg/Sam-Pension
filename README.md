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
source venv/Scripts/activate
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
To start the bot:

```bash
python bot.py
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
- **`/checkout [room_id]`**: Manually set an occupied room back to "free".
- **`/setfixedprice [room_id] [price]`**: Permanently change a room's base fixed price.
- **`/setprice [room_id] [price]`**: Apply a temporary dynamic price to a room.
- **`/clearprice [room_id]`**: Remove dynamic pricing and revert the room to its fixed price.

## Troubleshooting

- **Bot not responding?**
  Check your console logs. If you see a `TelegramNetworkError` or `Timeout`, it usually means Telegram's API (`api.telegram.org`) is blocked on your network. Try using a VPN. If the console is clear but the bot isn't responding, ensure that your `TELEGRAM_BOT_TOKEN` is correct.
