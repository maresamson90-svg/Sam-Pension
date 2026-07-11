from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime
from database import Base
import datetime

class Room(Base):
    __tablename__ = "rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    name_am = Column(String, index=True) 
    description_am = Column(Text, nullable=True) 
    weekday_price = Column(Float, default=0.0)  # base fixed price
    status = Column(String, default="free") # free, pending, occupied

class RoomBlock(Base):
    __tablename__ = "room_blocks"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, index=True)
    start_abs = Column(Integer, index=True)
    end_abs = Column(Integer, index=True)
    reason = Column(String, nullable=True)

class RoomDynamicPrice(Base):
    __tablename__ = "room_dynamic_prices"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, index=True)
    start_abs = Column(Integer, index=True)
    end_abs = Column(Integer, index=True)
    price = Column(Float)

class BookingRequest(Base):
    __tablename__ = "booking_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String)
    telegram_id = Column(String)
    phone_number = Column(String, nullable=True)
    room_id = Column(Integer)
    check_in_date = Column(String, nullable=True)
    check_out_date = Column(String, nullable=True)
    check_in_abs = Column(Integer, nullable=True)
    check_out_abs = Column(Integer, nullable=True)
    total_price = Column(Float, default=0.0)
    payment_receipt = Column(String, nullable=True) 
    status = Column(String, default="pending") 
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
