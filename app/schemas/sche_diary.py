"""
Schemas for Diary, Note, Memory features
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Union
from datetime import datetime, date



class DiaryCreate(BaseModel):
    content: str = Field(..., description="Nội dung nhật ký")
    entry_type: str = Field(default="diary", description="Loại: diary hoặc note")
    auto_analyze: bool = Field(default=True, description="Tự động phân tích bằng AI")


class DiaryResponse(BaseModel):
    id: int
    user_id: int
    content: str
    summary: Optional[str]
    emotion: Optional[str]
    image_url: Optional[str]
    entry_type: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True



class NoteCreate(BaseModel):
    content: str = Field(..., description="Nội dung ghi chú")
    auto_analyze: bool = Field(default=True, description="Tự động phân tích bằng AI")


class NoteResponse(BaseModel):
    id: int
    user_id: int
    content: str
    category: Optional[str]
    extracted_datetime: Optional[datetime]
    priority: Optional[str]
    is_reminder: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NoteAnalysisResponse(BaseModel):
    note: NoteResponse
    analysis: Optional[Dict]
    reminders_created: int
    reminders: List[Dict]



class ReminderCreate(BaseModel):
    title: str = Field(..., description="Tiêu đề nhắc nhở")
    description: Optional[str] = Field(None, description="Mô tả chi tiết")
    remind_at: datetime = Field(..., description="Thời gian nhắc nhở")
    note_id: Optional[int] = Field(None, description="ID ghi chú liên quan")


class ReminderResponse(BaseModel):
    id: int
    user_id: int
    note_id: Optional[int]
    title: str
    description: Optional[str]
    remind_at: datetime
    is_completed: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ReminderUpdate(BaseModel):
    is_completed: bool = Field(..., description="Trạng thái hoàn thành")



class MemoryCreate(BaseModel):
    content: str = Field(..., description="Nội dung ký ức")
    tags: List[str] = Field(default_factory=list, description="Danh sách tags")


class MemoryUpdate(BaseModel):
    content: Optional[str] = Field(None, description="Nội dung ký ức")
    tags: Optional[List[str]] = Field(None, description="Danh sách tags")


class MemoryResponse(BaseModel):
    id: int
    user_id: int
    content: str
    tags: List[str]
    image_url: Optional[str]
    audio_url: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
    
    @classmethod
    def model_validate(cls, obj, **kwargs):
        """Oracle compatibility: Convert tags JSON string to list"""
        import json
        if hasattr(obj, 'tags') and isinstance(obj.tags, str):
            try:
                obj.tags = json.loads(obj.tags)
            except:
                obj.tags = []
        return super().model_validate(obj, **kwargs)



class HealthLogCreate(BaseModel):
    log_type: str = Field(..., description="Loại: blood_pressure, blood_sugar, weight, medication, symptom")
    value: str = Field(..., description="Giá trị")
    note: Optional[str] = Field(None, description="Ghi chú thêm")


class HealthLogResponse(BaseModel):
    id: int
    user_id: int
    log_type: str
    value: str
    note: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ========== DOCUMENT MEMORY ==========

class DocumentMemoryCreate(BaseModel):
    """Schema tạo document memory từ ảnh"""
    title: Optional[str] = Field(None, description="Tiêu đề tài liệu")
    doc_type: str = Field(..., description="Loại: prescription (đơn thuốc), invoice (hóa đơn), receipt (biên lai), other")
    note: Optional[str] = Field(None, description="Ghi chú thêm")


class DocumentMemoryResponse(BaseModel):
    id: int
    user_id: int
    title: Optional[str]
    doc_type: str
    original_text: str
    extracted_data: Optional[Dict] = None
    image_url: Optional[str] = None
    is_active: bool
    note: Optional[str]
    created_at: Optional[float] = None
    updated_at: Optional[float] = None

    class Config:
        from_attributes = True


class DocumentAnalyzeRequest(BaseModel):
    """Schema để AI phân tích/trả lời câu hỏi"""
    question: str = Field(..., description="Câu hỏi về tài liệu (vd: tính tổng tiền, liệt kê thuốc...)")
    doc_ids: Optional[List[int]] = Field(None, description="Danh sách ID tài liệu cần phân tích, nếu None thì dùng tất cả")


class ChatMessage(BaseModel):
    message: str = Field(..., description="Tin nhắn gửi đến AI")
    conversation_id: Optional[int] = Field(None, description="ID cuộc hội thoại để chat tiếp")


class ChatResponse(BaseModel):
    success: bool
    response: str
    conversation_id: int


class ConversationResponse(BaseModel):
    id: int
    user_id: int
    messages: List[Dict]
    created_at: Optional[float] = None
    updated_at: Optional[float] = None

    class Config:
        from_attributes = True



class UserProfileCreate(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = None
    birth_date: Optional[date] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    emergency_contact: Optional[str] = None
    medical_conditions: List[str] = Field(default_factory=list)
    medications: List[Dict] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    hobbies: List[str] = Field(default_factory=list)
    important_dates: List[Dict] = Field(default_factory=list)
    daily_routine: Optional[str] = None
    
    @field_validator('birth_date', mode='before')
    @classmethod
    def parse_birth_date(cls, v):
        """Chấp nhận định dạng DD/MM/YYYY hoặc YYYY-MM-DD"""
        if v is None or isinstance(v, date):
            return v
        if isinstance(v, str):
            # Thử parse DD/MM/YYYY
            for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y'):
                try:
                    return datetime.strptime(v, fmt).date()
                except ValueError:
                    continue
            raise ValueError(f'Định dạng ngày không hợp lệ: {v}. Dùng DD/MM/YYYY hoặc YYYY-MM-DD')
        return v


class UserProfileResponse(BaseModel):
    id: int
    user_id: int
    full_name: Optional[str] = None
    age: Optional[int] = None
    birth_date: Optional[date] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    emergency_contact: Optional[str] = None
    medical_conditions: Optional[List] = None
    medications: Optional[List] = None
    allergies: Optional[List] = None
    hobbies: Optional[List] = None
    important_dates: Optional[List] = None
    daily_routine: Optional[str] = None
    created_at: Optional[float] = None
    updated_at: Optional[float] = None
    caregiver_notes: Optional[str] = None

    class Config:
        from_attributes = True



class OCRResponse(BaseModel):
    success: bool
    filename: str
    text: str
    length: int
