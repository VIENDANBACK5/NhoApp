"""  
Extended User Profile Model
"""
from sqlalchemy import Column, String, Integer, Text, Date
from sqlalchemy.dialects.postgresql import JSON
from app.models.model_base import BareBaseModel
class UserProfile(BareBaseModel):
    """Thông tin chi tiết người dùng"""
    __tablename__ = "user_profiles"
    
    user_id = Column(Integer, nullable=False, unique=True)
    full_name = Column(String(100), nullable=True)
    age = Column(Integer, nullable=True)
    birth_date = Column(Date, nullable=True)
    address = Column(Text, nullable=True)
    phone = Column(String(20), nullable=True)
    caregiver_notes = Column(Text, nullable=True)
    emergency_contact = Column(String(100), nullable=True)
    
    medical_conditions = Column(JSON, default=list)
    medications = Column(JSON, default=list)
    allergies = Column(JSON, default=list)
    
    hobbies = Column(JSON, default=list)
    important_dates = Column(JSON, default=list)
    daily_routine = Column(Text, nullable=True)
