import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from pydantic import BaseModel

from database import engine, Base, get_db
import crud
import schemas
from bot import run_bot

# Create tables and start bot on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Run the bot in background
    bot_task = asyncio.create_task(run_bot())
    yield
    bot_task.cancel()

app = FastAPI(title="Sam Pension API", lifespan=lifespan)

@app.get("/api/rooms", response_model=List[schemas.RoomResponse])
async def get_rooms(db: AsyncSession = Depends(get_db)):
    return await crud.get_rooms(db)

@app.post("/api/rooms", response_model=schemas.RoomResponse)
async def create_room(room: schemas.RoomCreate, db: AsyncSession = Depends(get_db)):
    return await crud.create_room(db, room)

@app.put("/api/rooms/{room_id}", response_model=schemas.RoomResponse)
async def update_room(room_id: int, room: schemas.RoomUpdate, db: AsyncSession = Depends(get_db)):
    return await crud.update_room(db, room_id, room)

@app.delete("/api/rooms/{room_id}")
async def delete_room(room_id: int, db: AsyncSession = Depends(get_db)):
    success = await crud.delete_room(db, room_id)
    return {"success": success}

@app.get("/api/requests", response_model=List[schemas.BookingRequestResponse])
async def get_requests(db: AsyncSession = Depends(get_db)):
    return await crud.get_booking_requests(db)

class StatusUpdate(BaseModel):
    status: str

@app.put("/api/requests/{req_id}/status", response_model=schemas.BookingRequestResponse)
async def update_request_status(req_id: int, status_update: StatusUpdate, db: AsyncSession = Depends(get_db)):
    return await crud.update_booking_status(db, req_id, status_update.status)
