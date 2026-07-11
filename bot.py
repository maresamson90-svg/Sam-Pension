import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from database import AsyncSessionLocal
import crud
import schemas
import utils
from aiogram.client.default import DefaultBotProperties

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
ADMIN_TELEGRAM_ID = os.getenv("ADMIN_TELEGRAM_ID", "")
if not TOKEN or TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
    logging.warning("Telegram Bot Token is not set properly! Bot will not start.")
if not ADMIN_TELEGRAM_ID:
    logging.warning("ADMIN_TELEGRAM_ID is not set! Admin will not receive automatic notifications.")

authenticated_admins = set()

dp = Dispatcher(storage=MemoryStorage())

class AddRoomStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_desc = State()
    waiting_for_weekday_price = State()

class BookRoomStates(StatesGroup):
    in_year = State()
    in_month = State()
    in_day = State()
    duration = State()
    room_id = State()
    phone = State()
    waiting_for_phone = State()
    waiting_for_receipt = State()

main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🛏️ ክፍሎች (Rooms)")],
        [KeyboardButton(text="📍 አድራሻ (Location)"), KeyboardButton(text="📝 ቦታ ያዙ (Book Room)")]
    ],
    resize_keyboard=True
)

admin_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ ክፍል ጨምር (Add Room)"), KeyboardButton(text="📋 የተጠየቁ (View Requests)")],
        [KeyboardButton(text="🚪 ክፍሎችን አስተካክል (Manage Rooms)"), KeyboardButton(text="🏠 ወደ ዋና ገጽ (Main Menu)")]
    ],
    resize_keyboard=True
)

def is_admin(user_id: int) -> bool:
    return user_id in authenticated_admins

@dp.message(CommandStart())
async def command_start_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "እንኳን በደህና መጡ ወደ ሳም ፔንሲዮን! 😊\nWelcome to Sam Pension!\n\nእባክዎ ከታች ካሉት አማራጮች ውስጥ ይምረጡ።\nPlease select an option below.",
        reply_markup=main_kb
    )

@dp.message(Command("admin"))
async def admin_login(message: types.Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("የአድሚን የይለፍ ቃል ያስገቡ (Enter admin password): `/admin [password]`", parse_mode=ParseMode.MARKDOWN)
        return
    
    pwd = parts[1]
    if pwd == ADMIN_PASSWORD:
        authenticated_admins.add(message.from_user.id)
        await message.answer("አድሚን ሞድ ገብተዋል (Admin Mode Activated)", reply_markup=admin_kb)
    else:
        await message.answer("የተሳሳተ የይለፍ ቃል! (Incorrect password!)")

@dp.message(F.text == "🏠 ወደ ዋና ገጽ (Main Menu)")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("ወደ ዋናው ገጽ ተመልሰዋል። (Returned to Main Menu)", reply_markup=main_kb)

@dp.message(F.text == "➕ ክፍል ጨምር (Add Room)")
async def add_room_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("የክፍሉን ስም ያስገቡ (Enter room name in Amharic):", reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(AddRoomStates.waiting_for_name)

@dp.message(StateFilter(AddRoomStates.waiting_for_name))
async def add_room_name(message: types.Message, state: FSMContext):
    await state.update_data(name_am=message.text)
    await message.answer("የክፍሉን መግለጫ ያስገቡ (Enter room description):")
    await state.set_state(AddRoomStates.waiting_for_desc)

@dp.message(StateFilter(AddRoomStates.waiting_for_desc))
async def add_room_desc(message: types.Message, state: FSMContext):
    await state.update_data(description_am=message.text)
    await message.answer("የክፍሉን ደርሳ (Fixed Price) ዋጋ ያስገቡ (Enter room fixed price in ETB):")
    await state.set_state(AddRoomStates.waiting_for_weekday_price)

@dp.message(StateFilter(AddRoomStates.waiting_for_weekday_price))
async def add_room_weekday_price(message: types.Message, state: FSMContext):
    try:
        price = float(message.text)
        data = await state.get_data()
        async with AsyncSessionLocal() as db:
            room_create = schemas.RoomCreate(
                name_am=data['name_am'],
                description_am=data['description_am'],
                weekday_price=price,
                status="free"
            )
            await crud.create_room(db, room_create)
        await message.answer("ክፍሉ በተሳካ ሁኔታ ተጨምሯል! (Room added successfully!)", reply_markup=admin_kb)
        await state.clear()
    except ValueError:
        await message.answer("እባክዎ ትክክለኛ ዋጋ በቁጥር ያስገቡ (Please enter a valid number).")

@dp.message(F.text == "📋 የተጠየቁ (View Requests)")
async def view_requests(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    async with AsyncSessionLocal() as db:
        requests = await crud.get_booking_requests(db)
        
    pending = [r for r in requests if r.status == 'pending']
    if not pending:
        await message.answer("ምንም የተጠየቀ አዲስ ቦታ የለም (No pending booking requests).")
        return
        
    for req in pending:
        text = f"ID: {req.id}\n👤: {req.user_name}\n📞: {req.phone_number}\n🚪 Room ID: {req.room_id}\n"
        text += f"📅 In: {req.check_in_date} | Out: {req.check_out_date}\n"
        text += f"💵 Total: {req.total_price} ETB\n"
        text += f"📌 ሁኔታ: በጥበቃ ላይ (Pending)\n"
        
        builder = InlineKeyboardBuilder()
        builder.button(text="✅ Confirm", callback_data=f"req_confirm_{req.id}")
        builder.button(text="❌ Reject", callback_data=f"req_reject_{req.id}")
        builder.adjust(2)
        
        if req.payment_receipt:
            try:
                await message.answer_photo(photo=req.payment_receipt, caption=text, reply_markup=builder.as_markup())
            except Exception:
                text += f"\nPayment Ref: {req.payment_receipt}"
                await message.answer(text, reply_markup=builder.as_markup())
        else:
            await message.answer(text, reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("req_"))
async def process_admin_action(callback: types.CallbackQuery):
    action, req_id = callback.data.split("_")[1:]
    req_id = int(req_id)
    new_status = "confirmed" if action == "confirm" else "rejected"
    
    async with AsyncSessionLocal() as db:
        req = await crud.update_booking_status(db, req_id, new_status)
        if req:
            await callback.message.edit_reply_markup(reply_markup=None)
            status_amharic = "ተረጋግጧል (Confirmed)" if new_status == "confirmed" else "ተቀባይነት አላገኘም (Rejected)"
            await callback.message.reply(f"Request {req_id} marked as {new_status}.")
            
            user_msg = f"የቦታ ማስያዣ ጥያቄዎ {status_amharic}።\nYour booking request has been {new_status}."
            try:
                await callback.bot.send_message(req.telegram_id, user_msg)
            except Exception:
                pass
    await callback.answer()

@dp.message(F.text == "🚪 ክፍሎችን አስተካክል (Manage Rooms)")
async def admin_manage_rooms(message: types.Message):
    if not is_admin(message.from_user.id): return
    await message.answer("ክፍልን ለመዝጋት ይህን ይጠቀሙ:\n`/block [ክፍል ቁጥር] [ዓ.ም] [ወር] [ቀን] [ለስንት ቀን]`\n\nክፍልን ለመክፈት:\n`/unblock [block_id]`\n\n(To block: `/block [room_id] [year] [month] [day] [duration]`)", parse_mode=ParseMode.MARKDOWN)

@dp.message(Command("block"))
async def admin_block(message: types.Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split()
    if len(parts) < 6:
        await message.answer("አጠቃቀም: `/block [room_id] [year] [month] [day] [duration]`", parse_mode=ParseMode.MARKDOWN)
        return
    try:
        room_id, year, month, day, duration = map(int, parts[1:6])
        start_abs = utils.ethiopian_to_days(year, month, day)
        end_abs = start_abs + duration
        async with AsyncSessionLocal() as db:
            block = await crud.create_room_block(db, room_id, start_abs, end_abs, "Admin Block")
            await message.answer(f"✅ ክፍል {room_id} ታግዷል። (Block ID: {block.id})")
    except Exception as e:
        await message.answer(f"የተሳሳተ መረጃ (Invalid input): {e}")

@dp.message(Command("unblock"))
async def admin_unblock(message: types.Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("አጠቃቀም: `/unblock [block_id]`", parse_mode=ParseMode.MARKDOWN)
        return
    try:
        block_id = int(parts[1])
        async with AsyncSessionLocal() as db:
            success = await crud.delete_room_block(db, block_id)
            if success:
                await message.answer(f"✅ Block {block_id} ተነስቷል።")
            else:
                await message.answer("Block አልተገኘም።")
    except Exception:
        await message.answer("የተሳሳተ መረጃ።")

@dp.message(F.text == "🛏️ ክፍሎች (Rooms)")
async def rooms_handler(message: types.Message, state: FSMContext):
    await state.clear()
    async with AsyncSessionLocal() as db:
        rooms = await crud.get_rooms(db)
        
    if not rooms:
        await message.answer("አሁን ላይ ክፍሎች አልተገኙም። (No rooms available right now.)")
        return
        
    for r in rooms:
        text = f"▪️ **{r.name_am}** (ID: {r.id})\n"
        if r.description_am:
            text += f"   መግለጫ: {r.description_am}\n"
        
        text += f"   💰 ዋጋ (Base Price): {r.weekday_price} ETB/ቀን\n\n"
        await message.answer(text, parse_mode=ParseMode.MARKDOWN)

@dp.message(Command("setprice"))
async def admin_setprice(message: types.Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split()
    if len(parts) < 7:
        await message.answer("አጠቃቀም: `/setprice [room_id] [price] [year] [month] [day] [duration]`", parse_mode=ParseMode.MARKDOWN)
        return
    try:
        room_id = int(parts[1])
        price = float(parts[2])
        year, month, day, duration = map(int, parts[3:7])
        start_abs = utils.ethiopian_to_days(year, month, day)
        end_abs = start_abs + duration
        async with AsyncSessionLocal() as db:
            await crud.create_dynamic_price(db, room_id, start_abs, end_abs, price)
            await message.answer(f"✅ ክፍል {room_id} ⚡ Dynamic ዋጋ ወደ {price} ETB ተቀይሯል።")
    except Exception as e:
        await message.answer("የተሳሳተ መረጃ (Invalid input).")

@dp.message(Command("setfixedprice"))
async def admin_setfixedprice(message: types.Message):
    if not is_admin(message.from_user.id): return
    parts = message.text.split()
    if len(parts) < 3:
        await message.answer("እባክዎ ትክክለኛ አጠቃቀም ይጠቀሙ: `/setfixedprice [room_id] [price]`", parse_mode=ParseMode.MARKDOWN)
        return
    try:
        room_id = int(parts[1])
        price = float(parts[2])
        async with AsyncSessionLocal() as db:
            await crud.set_fixed_price(db, room_id, price)
            await message.answer(f"✅ ክፍል {room_id} 💰 Fixed ዋጋ ወደ {price} ETB ተቀይሯል።")
    except Exception:
        await message.answer("የተሳሳተ መረጃ (Invalid input).")

@dp.message(Command("clearprice"))
async def admin_clearprice(message: types.Message):
    await message.answer("ይህ ትዕዛዝ ቀርቷል። ዋጋ በጊዜያዊነት ስለሚቀናበር በራሱ ይጠፋል። (This command is deprecated. Dynamic prices are date-bound and expire automatically.)")


@dp.message(F.text == "📍 አድራሻ (Location)")
async def location_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "📍 **ሳም ፔንሲዮን (Sam Pension)**\n\n"
        "አድራሻ: አዲስ አበባ, ኢትዮጵያ (Addis Ababa, Ethiopia)\n"
        "ስልክ: +251 911 00 00 00\n"
        "ኢሜይል: info@sampension.com",
        parse_mode=ParseMode.MARKDOWN
    )

@dp.message(F.text == "📝 ቦታ ያዙ (Book Room)")
async def book_handler(message: types.Message, state: FSMContext):
    await state.clear()
    
    builder = InlineKeyboardBuilder()
    for y in [2018, 2019]:
        builder.button(text=str(y), callback_data=f"in_yr_{y}")
    builder.adjust(2)
    await message.answer("📅 የመግቢያ ዓ.ም ይምረጡ (Select Check-In Year):", reply_markup=builder.as_markup())
    await state.set_state(BookRoomStates.in_year)

@dp.callback_query(F.data.startswith("in_yr_"))
async def process_in_year(callback: types.CallbackQuery, state: FSMContext):
    year = int(callback.data.split("_")[2])
    await state.update_data(in_year=year)
    
    builder = InlineKeyboardBuilder()
    for i, m in enumerate(utils.MONTHS_AMHARIC, 1):
        builder.button(text=m, callback_data=f"in_mo_{i}")
    builder.adjust(3)
    await callback.message.edit_text(f"ዓ.ም: {year}\n📅 የመግቢያ ወር ይምረጡ (Select Check-In Month):", reply_markup=builder.as_markup())
    await state.set_state(BookRoomStates.in_month)

@dp.callback_query(F.data.startswith("in_mo_"))
async def process_in_month(callback: types.CallbackQuery, state: FSMContext):
    month = int(callback.data.split("_")[2])
    await state.update_data(in_month=month)
    
    data = await state.get_data()
    year = data['in_year']
    max_days = 30
    if month == 13:
        max_days = 6 if year % 4 == 3 else 5
        
    builder = InlineKeyboardBuilder()
    for d in range(1, max_days + 1):
        builder.button(text=str(d), callback_data=f"in_day_{d}")
    builder.adjust(5)
    
    month_name = utils.MONTHS_AMHARIC[month-1]
    await callback.message.edit_text(f"ዓ.ም: {year} | ወር: {month_name}\n📅 የመግቢያ ቀን ይምረጡ (Select Check-In Day):", reply_markup=builder.as_markup())
    await state.set_state(BookRoomStates.in_day)

@dp.callback_query(F.data.startswith("in_day_"))
async def process_in_day(callback: types.CallbackQuery, state: FSMContext):
    day = int(callback.data.split("_")[2])
    await state.update_data(in_day=day)
    
    builder = InlineKeyboardBuilder()
    for d in range(1, 11):
        builder.button(text=f"{d} ቀን (days)", callback_data=f"duration_{d}")
    builder.adjust(2)
    
    await callback.message.edit_text("⏳ ስንት ቀን ይቆያሉ? (How many days will you stay?):", reply_markup=builder.as_markup())
    await state.set_state(BookRoomStates.duration)

@dp.callback_query(F.data.startswith("duration_"))
async def process_duration(callback: types.CallbackQuery, state: FSMContext):
    duration = int(callback.data.split("_")[1])
    await state.update_data(duration=duration)
    
    data = await state.get_data()
    in_y, in_m, in_d = data['in_year'], data['in_month'], data['in_day']
    in_abs = utils.ethiopian_to_days(in_y, in_m, in_d)
    out_abs = in_abs + duration
    await state.update_data(in_abs=in_abs, out_abs=out_abs)
    
    async with AsyncSessionLocal() as db:
        available_rooms = await crud.get_available_rooms(db, in_abs, out_abs)
    
    if not available_rooms:
        await callback.message.edit_text("❌ ይቅርታ፣ በዚህ ጊዜ ምንም ክፍት ክፍል የለም። (Sorry, no rooms available for these dates.)")
        await state.clear()
        return
        
    builder = InlineKeyboardBuilder()
    for r in available_rooms:
        total_price = await crud.calculate_room_price(db, r, in_abs, duration)
        avg_price = total_price / duration
        builder.button(
            text=f"🟢 {r.name_am} (~{avg_price:.0f} ETB/ቀን)",
            callback_data=f"book_{r.id}"
        )
    builder.adjust(2)
    
    await state.set_state(BookRoomStates.room_id)
    await callback.message.edit_text(
        f"📅 ቆይታ (Duration): **{duration}** ቀናት (days)\n\n"
        "እባክዎ ክፍት ክፍል ይምረጡ (Please select an available room):",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.MARKDOWN
    )

@dp.callback_query(F.data.startswith("book_"), StateFilter(BookRoomStates.room_id))
async def process_room_selection(callback: types.CallbackQuery, state: FSMContext):
    room_id = int(callback.data.split("_")[1])
    await state.update_data(room_id=room_id)
    await state.set_state(BookRoomStates.waiting_for_phone)
    await callback.message.edit_text("እባክዎ ስልክ ቁጥርዎን ያስገቡ (Please enter your phone number):")
    
@dp.message(StateFilter(BookRoomStates.waiting_for_phone))
async def process_phone(message: types.Message, state: FSMContext):
    phone = message.text
    await state.update_data(phone=phone)
    
    data = await state.get_data()
    room_id = data.get("room_id")
    duration = data.get("duration")
    
    in_date = f"{utils.MONTHS_AMHARIC[data['in_month']-1]} {data['in_day']}, {data['in_year']}"
    out_date = f"+ {duration} ቀናት (days)"
    
    async with AsyncSessionLocal() as db:
        room = await crud.get_room(db, room_id)
        if not room:
            await message.answer("ክፍል አልተገኘም (Room not found).")
            await state.clear()
            return
            
        total_price = await crud.calculate_room_price(db, room, data['in_abs'], duration)
        await state.update_data(total_price=total_price)
        
        user_name = message.from_user.full_name
        telegram_id = str(message.from_user.id)
        
        req = await crud.create_booking_request(
            db, user_name, telegram_id, room_id, phone, None, in_date, out_date, total_price,
            data['in_abs'], data['out_abs'], status="pending_payment"
        )
        await state.update_data(request_id=req.id)
        
        payment_info = (
            "እባክዎ ለክፍያ ይህን የባንክ ሂሳብ ይጠቀሙ:\n"
            "**Commercial Bank of Ethiopia (CBE)**\n"
            "Account: `1000174738533`\n"
            "Name: Samson mare Gollo\n\n"
            f"🗓 ቆይታ: {duration} ቀናት | ድምር: **{total_price} ETB**\n\n"
            "ክፍያዎን ከፈፀሙ በኋላ፣ እባክዎ የዝውውሩን ስክሪንሾት (Screenshot) ወይም የግብይት ቁጥሩን (Transaction ID) እዚህ ይላኩ:"
        )
        await message.answer(payment_info, parse_mode=ParseMode.MARKDOWN)
        await state.set_state(BookRoomStates.waiting_for_receipt)

@dp.message(StateFilter(BookRoomStates.waiting_for_receipt), F.photo | F.text)
async def process_receipt(message: types.Message, state: FSMContext):
    receipt = message.photo[-1].file_id if message.photo else message.text
    
    data = await state.get_data()
    room_id = data["room_id"]
    phone = data["phone"]
    total_price = data["total_price"]
    request_id = data.get("request_id")
    
    in_date = f"{utils.MONTHS_AMHARIC[data['in_month']-1]} {data['in_day']}, {data['in_year']}"
    out_date = f"+ {data['duration']} ቀናት (days)"
    
    async with AsyncSessionLocal() as db:
        user_name = message.from_user.full_name
        
        if request_id:
            new_req = await crud.update_booking_with_receipt(db, request_id, receipt, "pending")
        else:
            telegram_id = str(message.from_user.id)
            new_req = await crud.create_booking_request(
                db, user_name, telegram_id, room_id, phone, receipt, in_date, out_date, total_price,
                data['in_abs'], data['out_abs']
            )
        
        await message.answer(
            "✅ ጥያቄዎ እና ክፍያዎ ተቀብለናል። አድሚን ሲያረጋግጥ መልእክት ይደርስዎታል።\n"
            "(Your booking request has been received. You will be notified once the admin confirms.)"
        )
        
        # Auto-notify admin
        if ADMIN_TELEGRAM_ID and new_req:
            try:
                room = await crud.get_room(db, room_id)
                
                admin_text = (
                    f"🔔 **አዲስ የቦታ ጥያቄ (New Booking Request)**\n\n"
                    f"🆔 Request ID: `{new_req.id}`\n"
                    f"👤 ስም (Name): {user_name}\n"
                    f"📞 ስልክ (Phone): {phone}\n"
                    f"🚪 ክፍል (Room): {room.name_am if room else room_id}\n"
                    f"📅 መግቢያ (Check-In): {in_date}\n"
                    f"⏳ ቆይታ (Duration): {data['duration']} ቀናት (days)\n"
                    f"💰 ክፍያ (Total): **{total_price} ETB**\n"
                )
                
                builder = InlineKeyboardBuilder()
                builder.button(text="✅ Confirm", callback_data=f"req_confirm_{new_req.id}")
                builder.button(text="❌ Reject", callback_data=f"req_reject_{new_req.id}")
                builder.adjust(2)
                
                if receipt and message.photo:
                    await message.bot.send_photo(
                        chat_id=int(ADMIN_TELEGRAM_ID),
                        photo=receipt,
                        caption=admin_text,
                        reply_markup=builder.as_markup(),
                        parse_mode=ParseMode.MARKDOWN
                    )
                else:
                    if receipt:
                        admin_text += f"💳 ክፍያ ማረጋገጫ: `{receipt}`\n"
                    await message.bot.send_message(
                        chat_id=int(ADMIN_TELEGRAM_ID),
                        text=admin_text,
                        reply_markup=builder.as_markup(),
                        parse_mode=ParseMode.MARKDOWN
                    )
            except Exception as e:
                logging.error(f"Failed to notify admin: {e}")
        
    await state.clear()

async def run_bot():
    import traceback
    logging.basicConfig(level=logging.INFO)
    if not TOKEN or TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        logging.error("Bot token not found. Skipping bot startup.")
        return
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
    try:
        logging.info("Starting bot polling...")
        await dp.start_polling(bot)
    except Exception as e:
        logging.error(f"Error in bot polling: {e}")
        traceback.print_exc()
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(run_bot())
