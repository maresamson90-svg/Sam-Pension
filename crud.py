from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models import Room, BookingRequest, RoomBlock, RoomDynamicPrice
import schemas
import datetime

async def get_rooms(db: AsyncSession):
    result = await db.execute(select(Room))
    return result.scalars().all()

async def get_room(db: AsyncSession, room_id: int):
    result = await db.execute(select(Room).where(Room.id == room_id))
    return result.scalars().first()

async def create_room(db: AsyncSession, room: schemas.RoomCreate):
    db_room = Room(**room.model_dump())
    db.add(db_room)
    await db.commit()
    await db.refresh(db_room)
    return db_room

async def update_room(db: AsyncSession, room_id: int, room_update: schemas.RoomUpdate):
    db_room = await get_room(db, room_id)
    if db_room:
        for key, value in room_update.model_dump().items():
            setattr(db_room, key, value)
        await db.commit()
        await db.refresh(db_room)
    return db_room

async def update_room_status(db: AsyncSession, room_id: int, status: str):
    db_room = await get_room(db, room_id)
    if db_room:
        db_room.status = status
        await db.commit()
        await db.refresh(db_room)
    return db_room

async def set_fixed_price(db: AsyncSession, room_id: int, price: float):
    db_room = await get_room(db, room_id)
    if db_room:
        db_room.weekday_price = price
        await db.commit()
        await db.refresh(db_room)
    return db_room

async def create_room_block(db: AsyncSession, room_id: int, start_abs: int, end_abs: int, reason: str = None):
    block = RoomBlock(room_id=room_id, start_abs=start_abs, end_abs=end_abs, reason=reason)
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return block

async def delete_room_block(db: AsyncSession, block_id: int):
    result = await db.execute(select(RoomBlock).where(RoomBlock.id == block_id))
    block = result.scalars().first()
    if block:
        await db.delete(block)
        await db.commit()
        return True
    return False

async def create_dynamic_price(db: AsyncSession, room_id: int, start_abs: int, end_abs: int, price: float):
    dyn_price = RoomDynamicPrice(room_id=room_id, start_abs=start_abs, end_abs=end_abs, price=price)
    db.add(dyn_price)
    await db.commit()
    await db.refresh(dyn_price)
    return dyn_price

async def calculate_room_price(db: AsyncSession, room: Room, start_abs: int, duration: int):
    total_price = 0.0
    end_abs = start_abs + duration
    
    result = await db.execute(
        select(RoomDynamicPrice)
        .where(
            (RoomDynamicPrice.room_id == room.id) &
            (RoomDynamicPrice.start_abs < end_abs) &
            (RoomDynamicPrice.end_abs > start_abs)
        )
    )
    dyn_prices = result.scalars().all()
    
    price_map = {}
    for dp in dyn_prices:
        for day in range(dp.start_abs, dp.end_abs):
            price_map[day] = dp.price
            
    for day in range(start_abs, end_abs):
        if day in price_map:
            total_price += price_map[day]
        else:
            total_price += room.weekday_price
            
    return total_price

async def delete_room(db: AsyncSession, room_id: int):
    db_room = await get_room(db, room_id)
    if db_room:
        await db.delete(db_room)
        await db.commit()
        return True
    return False

async def get_booking_requests(db: AsyncSession):
    result = await db.execute(select(BookingRequest).order_by(BookingRequest.created_at.desc()))
    return result.scalars().all()

async def create_booking_request(
    db: AsyncSession, 
    user_name: str, 
    telegram_id: str, 
    room_id: int, 
    phone_number: str = None, 
    payment_receipt: str = None,
    check_in_date: str = None,
    check_out_date: str = None,
    total_price: float = 0.0,
    check_in_abs: int = None,
    check_out_abs: int = None,
    status: str = "pending"
):
    db_request = BookingRequest(
        user_name=user_name,
        telegram_id=telegram_id,
        room_id=room_id,
        phone_number=phone_number,
        payment_receipt=payment_receipt,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        total_price=total_price,
        check_in_abs=check_in_abs,
        check_out_abs=check_out_abs,
        status=status
    )
    db.add(db_request)
    await db.commit()
    await db.refresh(db_request)
    return db_request

async def update_booking_with_receipt(db: AsyncSession, request_id: int, receipt: str, status: str):
    result = await db.execute(select(BookingRequest).where(BookingRequest.id == request_id))
    db_request = result.scalars().first()
    if db_request:
        db_request.payment_receipt = receipt
        db_request.status = status
        await db.commit()
        await db.refresh(db_request)
    return db_request

async def update_booking_status(db: AsyncSession, request_id: int, status: str):
    result = await db.execute(select(BookingRequest).where(BookingRequest.id == request_id))
    db_request = result.scalars().first()
    if db_request:
        db_request.status = status
        await db.commit()
        await db.refresh(db_request)
    return db_request

async def get_available_rooms(db: AsyncSession, in_abs: int, out_abs: int):
    # Fetch all rooms
    result_rooms = await db.execute(select(Room))
    all_rooms = result_rooms.scalars().all()
    
    thirty_mins_ago = datetime.datetime.utcnow() - datetime.timedelta(minutes=30)
    
    # Fetch overlapping bookings
    result_bookings = await db.execute(
        select(BookingRequest)
        .where(
            (
                BookingRequest.status.in_(["pending", "confirmed"]) |
                ((BookingRequest.status == "pending_payment") & (BookingRequest.created_at >= thirty_mins_ago))
            ) &
            (BookingRequest.check_in_abs < out_abs) &
            (BookingRequest.check_out_abs > in_abs)
        )
    )
    overlapping_bookings = result_bookings.scalars().all()
    
    # Fetch overlapping room blocks
    result_blocks = await db.execute(
        select(RoomBlock)
        .where(
            (RoomBlock.start_abs < out_abs) &
            (RoomBlock.end_abs > in_abs)
        )
    )
    overlapping_blocks = result_blocks.scalars().all()
    
    booked_room_ids = {b.room_id for b in overlapping_bookings}
    blocked_room_ids = {b.room_id for b in overlapping_blocks}
    unavailable_ids = booked_room_ids.union(blocked_room_ids)
    
    available_rooms = [r for r in all_rooms if r.id not in unavailable_ids]
    return available_rooms
