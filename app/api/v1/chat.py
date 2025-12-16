"""
Chat API endpoints - Trò chuyện với AI
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json

from app.core.database import get_db
from app.models.model_user import User
from app.models.model_diary import Conversation
from app.models.model_user_profile import UserProfile
from app.schemas.sche_diary import ChatMessage, ChatResponse, ConversationResponse
from app.schemas.sche_response import DataResponse
from app.services.srv_ai import AIService
from app.utils.login_manager import login_required
from typing import List

router = APIRouter(prefix="/chat", tags=["AI"])


@router.post("", response_model=ChatResponse)
async def chat_with_ai(
    chat_data: ChatMessage,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Chat với AI có ngữ cảnh"""
    try:
        profile_dict = None
        user_profile = db.query(UserProfile).filter(
            UserProfile.user_id == current_user.id
        ).first()
        
        if user_profile:
            profile_dict = {
                "full_name": user_profile.full_name,
                "age": user_profile.age,
                "hobbies": user_profile.hobbies or []
            }
        
        # Nếu có conversation_id thì join vào đó, không thì lấy gần nhất
        if chat_data.conversation_id:
            recent_conv = db.query(Conversation).filter(
                Conversation.id == chat_data.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            if not recent_conv:
                raise HTTPException(status_code=404, detail="Không tìm thấy cuộc hội thoại")
        else:
            recent_conv = db.query(Conversation).filter(
                Conversation.user_id == current_user.id
            ).order_by(Conversation.created_at.desc()).first()
        
        conversation_history = []
        if recent_conv:
            conversation_history = recent_conv.messages_list.copy()  # Copy để không bị reference issue
            print(f"DEBUG: Loaded {len(conversation_history)} messages from DB")
        
        response = await AIService.chat_with_context(
            chat_data.message,
            conversation_history,
            profile_dict
        )
        
        conversation_history.append({"role": "user", "content": chat_data.message})
        conversation_history.append({"role": "assistant", "content": response})
        print(f"DEBUG: Total messages after append: {len(conversation_history)}")
        
        if recent_conv:
            recent_conv.messages = conversation_history  # Gán trực tiếp list, không cần json.dumps
            db.commit()
            conversation_id = recent_conv.id
        else:
            new_conv = Conversation(
                user_id=current_user.id,
                messages=conversation_history  # Gán trực tiếp list
            )
            db.add(new_conv)
            db.commit()
            db.refresh(new_conv)
            conversation_id = new_conv.id
        
        return ChatResponse(
            success=True,
            response=response,
            conversation_id=conversation_id
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi chat: {str(e)}")


@router.get("/history", response_model=DataResponse[List[ConversationResponse]])
async def get_conversation_history(
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Lấy tất cả lịch sử hội thoại"""
    try:
        conversations = db.query(Conversation).filter(
            Conversation.user_id == current_user.id
        ).order_by(Conversation.updated_at.desc()).all()
        
        return DataResponse(data=conversations)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi lấy lịch sử: {str(e)}")


@router.get("/history/{conversation_id}", response_model=DataResponse[ConversationResponse])
async def get_conversation_detail(
    conversation_id: int,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Lấy chi tiết một cuộc hội thoại"""
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc hội thoại")
        
        return DataResponse(data=conversation)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi lấy chi tiết: {str(e)}")


@router.delete("/history/{conversation_id}", response_model=DataResponse[dict])
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Xóa một cuộc hội thoại"""
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc hội thoại")
        
        db.delete(conversation)
        db.commit()
        
        return DataResponse(data={"message": "Đã xóa cuộc hội thoại thành công"})
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi xóa: {str(e)}")


@router.post("/history/new", response_model=DataResponse[ConversationResponse])
async def create_new_conversation(
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Tạo cuộc hội thoại mới (bắt đầu chat mới)"""
    try:
        new_conv = Conversation(
            user_id=current_user.id,
            messages=[]  # Empty list
        )
        db.add(new_conv)
        db.commit()
        db.refresh(new_conv)
        
        return DataResponse(data=new_conv, http_code=201)
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi tạo hội thoại: {str(e)}")
