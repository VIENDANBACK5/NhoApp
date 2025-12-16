"""
Profile API endpoints - Quản lý thông tin cá nhân
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.model_user import User
from app.models.model_user_profile import UserProfile
from app.schemas.sche_diary import UserProfileCreate, UserProfileResponse
from app.schemas.sche_response import DataResponse
from app.utils.login_manager import login_required

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("", response_model=DataResponse[UserProfileResponse])
async def get_user_profile(
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Lấy thông tin profile người dùng"""
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
        
        if not profile:
            raise HTTPException(status_code=404, detail="Chưa có profile")
        
        return DataResponse(data=profile)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi truy vấn profile: {str(e)}")


@router.post("", response_model=DataResponse[UserProfileResponse])
async def create_or_update_profile(
    profile_data: UserProfileCreate,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Tạo hoặc cập nhật profile"""
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
        
        if profile:
            # Cập nhật profile hiện có
            for key, value in profile_data.dict(exclude_unset=True).items():
                setattr(profile, key, value)
        else:
            # Tạo profile mới
            profile = UserProfile(
                user_id=current_user.id,
                **profile_data.dict(exclude_unset=True)
            )
            db.add(profile)
        
        db.commit()
        db.refresh(profile)
        
        # Tạo response object
        profile_resp = UserProfileResponse(
            id=profile.id,
            user_id=profile.user_id,
            full_name=profile.full_name,
            age=profile.age,
            birth_date=profile.birth_date,
            address=profile.address,
            phone=profile.phone,
            emergency_contact=profile.emergency_contact,
            medical_conditions=profile.medical_conditions,
            medications=profile.medications,
            allergies=profile.allergies,
            hobbies=profile.hobbies,
            important_dates=profile.important_dates,
            daily_routine=profile.daily_routine,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
            caregiver_notes=profile.caregiver_notes
        )
        
        return DataResponse(data=profile_resp, http_code=201)
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi cập nhật profile: {str(e)}")


@router.put("", response_model=DataResponse[UserProfileResponse])
async def update_profile(
    profile_data: UserProfileCreate,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Cập nhật profile (PUT - cần profile đã tồn tại)"""
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
        
        if not profile:
            raise HTTPException(status_code=404, detail="Profile chưa tồn tại. Vui lòng tạo mới bằng POST")
        
        # Cập nhật các trường được gửi
        for key, value in profile_data.dict(exclude_unset=True).items():
            setattr(profile, key, value)
        
        db.commit()
        db.refresh(profile)
        
        # Tạo response object
        profile_resp = UserProfileResponse(
            id=profile.id,
            user_id=profile.user_id,
            full_name=profile.full_name,
            age=profile.age,
            birth_date=profile.birth_date,
            address=profile.address,
            phone=profile.phone,
            emergency_contact=profile.emergency_contact,
            medical_conditions=profile.medical_conditions,
            medications=profile.medications,
            allergies=profile.allergies,
            hobbies=profile.hobbies,
            important_dates=profile.important_dates,
            daily_routine=profile.daily_routine,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
            caregiver_notes=profile.caregiver_notes
        )
        
        return DataResponse(data=profile_resp, http_code=200)
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi cập nhật profile: {str(e)}")