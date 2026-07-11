from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RoomBase(BaseModel):
    name_am: str
    description_am: Optional[str] = None
    weekday_price: float = 0.0
    dynamic_price: Optional[float] = None
    status: str = "free"

class RoomCreate(RoomBase):
    pass

class RoomUpdate(RoomBase):
    pass

class RoomResponse(RoomBase):
    id: int
    
    class Config:
        from_attributes = True

class BookingRequestResponse(BaseModel):
    id: int
    user_name: str
    telegram_id: str
    phone_number: Optional[str] = None
    room_id: int
    check_in_date: Optional[str] = None
    check_out_date: Optional[str] = None
    total_price: float = 0.0
    payment_receipt: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
