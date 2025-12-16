"""
Document Memory API - Lưu trữ và phân tích tài liệu (đơn thuốc, hóa đơn...)
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import json

from app.core.database import get_db
from app.models.model_user import User
from app.models.model_diary import DocumentMemory
from app.schemas.sche_diary import DocumentMemoryCreate, DocumentMemoryResponse, DocumentAnalyzeRequest
from app.schemas.sche_response import DataResponse
from app.services.srv_ocr import OCRService
from app.services.srv_ai import AIService
from app.services.srv_storage import StorageService
from app.utils.login_manager import login_required

router = APIRouter(prefix="/documents", tags=["Document Memory"])


@router.post("", response_model=DataResponse[DocumentMemoryResponse])
async def create_document_memory(
    file: UploadFile = File(...),
    doc_type: str = Form(..., description="prescription, invoice, receipt, other"),
    title: Optional[str] = Form(None),
    note: Optional[str] = Form(None),
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """
    Upload ảnh tài liệu, OCR và lưu lại để AI có thể truy cập sau
    
    - **doc_type**: prescription (đơn thuốc), invoice (hóa đơn), receipt (biên lai), other
    - AI sẽ tự động phân tích và trích xuất thông tin quan trọng
    """
    try:
        # Validate file
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File phải là ảnh")
        
        contents = await file.read()
        
        # OCR
        extracted_text = await OCRService.extract_text_from_image(contents)
        if not extracted_text:
            raise HTTPException(status_code=400, detail="Không đọc được text từ ảnh")
        
        # Upload ảnh lên R2
        image_url = None
        try:
            image_url = await StorageService.save_image(contents, file.content_type, current_user.id)
        except Exception as e:
            pass  # Không bắt buộc phải upload thành công
        
        # AI phân tích dựa theo loại tài liệu
        extracted_data = await _analyze_document(extracted_text, doc_type)
        
        # Tự động tạo title nếu không có
        if not title:
            title = _generate_title(doc_type, extracted_data)
        
        # Lưu vào DB
        doc_memory = DocumentMemory(
            user_id=current_user.id,
            title=title,
            doc_type=doc_type,
            original_text=extracted_text,
            extracted_data=extracted_data,
            image_url=image_url,
            note=note,
            is_active=True
        )
        db.add(doc_memory)
        db.commit()
        db.refresh(doc_memory)
        
        return DataResponse(data=doc_memory, http_code=201)
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý tài liệu: {str(e)}")


@router.get("", response_model=DataResponse[List[DocumentMemoryResponse]])
async def list_document_memories(
    doc_type: Optional[str] = None,
    is_active: bool = True,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Lấy danh sách tài liệu đã lưu"""
    try:
        query = db.query(DocumentMemory).filter(
            DocumentMemory.user_id == current_user.id,
            DocumentMemory.is_active == is_active
        )
        
        if doc_type:
            query = query.filter(DocumentMemory.doc_type == doc_type)
        
        documents = query.order_by(DocumentMemory.created_at.desc()).all()
        
        return DataResponse(data=documents)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi: {str(e)}")


@router.get("/{doc_id}", response_model=DataResponse[DocumentMemoryResponse])
async def get_document_memory(
    doc_id: int,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Xem chi tiết một tài liệu"""
    try:
        doc = db.query(DocumentMemory).filter(
            DocumentMemory.id == doc_id,
            DocumentMemory.user_id == current_user.id
        ).first()
        
        if not doc:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
        
        return DataResponse(data=doc)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi: {str(e)}")


@router.delete("/{doc_id}", response_model=DataResponse[dict])
async def delete_document_memory(
    doc_id: int,
    permanent: bool = False,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """
    Xóa tài liệu
    - permanent=False: Chỉ đánh dấu is_active=False (soft delete)
    - permanent=True: Xóa hoàn toàn
    """
    try:
        doc = db.query(DocumentMemory).filter(
            DocumentMemory.id == doc_id,
            DocumentMemory.user_id == current_user.id
        ).first()
        
        if not doc:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
        
        if permanent:
            # Xóa ảnh từ R2 nếu có
            if doc.image_url:
                await StorageService.delete_file(doc.image_url)
            db.delete(doc)
            message = "Đã xóa tài liệu hoàn toàn"
        else:
            doc.is_active = False
            message = "Đã ẩn tài liệu (có thể khôi phục)"
        
        db.commit()
        return DataResponse(data={"message": message})
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi: {str(e)}")


@router.post("/analyze", response_model=DataResponse[dict])
async def analyze_documents(
    request: DocumentAnalyzeRequest,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """
    AI phân tích và trả lời câu hỏi dựa trên tài liệu đã lưu
    
    Ví dụ câu hỏi:
    - "Tổng tiền các hóa đơn tháng này là bao nhiêu?"
    - "Liệt kê tất cả thuốc tôi đang uống"
    - "Tính tổng số viên thuốc cần uống mỗi ngày"
    - "So sánh giá thuốc giữa các đơn"
    """
    try:
        # Lấy tài liệu
        query = db.query(DocumentMemory).filter(
            DocumentMemory.user_id == current_user.id,
            DocumentMemory.is_active == True
        )
        
        if request.doc_ids:
            query = query.filter(DocumentMemory.id.in_(request.doc_ids))
        
        documents = query.all()
        
        if not documents:
            raise HTTPException(status_code=404, detail="Không có tài liệu nào để phân tích")
        
        # Chuẩn bị context cho AI
        doc_context = _prepare_document_context(documents)
        
        # Gọi AI phân tích
        response = await AIService.analyze_documents(request.question, doc_context)
        
        return DataResponse(data={
            "question": request.question,
            "answer": response,
            "documents_used": len(documents),
            "doc_ids": [d.id for d in documents]
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi phân tích: {str(e)}")


@router.put("/{doc_id}/restore", response_model=DataResponse[dict])
async def restore_document_memory(
    doc_id: int,
    current_user: User = Depends(login_required),
    db: Session = Depends(get_db)
):
    """Khôi phục tài liệu đã xóa (soft delete)"""
    try:
        doc = db.query(DocumentMemory).filter(
            DocumentMemory.id == doc_id,
            DocumentMemory.user_id == current_user.id
        ).first()
        
        if not doc:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
        
        doc.is_active = True
        db.commit()
        
        return DataResponse(data={"message": "Đã khôi phục tài liệu"})
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi: {str(e)}")


# ========== HELPER FUNCTIONS ==========

async def _analyze_document(text: str, doc_type: str) -> dict:
    """AI phân tích và trích xuất thông tin từ tài liệu"""
    try:
        if doc_type == "prescription":
            prompt = f"""Phân tích đơn thuốc sau và trích xuất thông tin:

{text}

Trả về JSON với format:
{{
    "doctor_name": "tên bác sĩ nếu có",
    "hospital": "tên bệnh viện/phòng khám nếu có",
    "date": "ngày kê đơn nếu có",
    "diagnosis": "chẩn đoán nếu có",
    "medicines": [
        {{
            "name": "tên thuốc",
            "dosage": "liều lượng",
            "quantity": "số lượng",
            "usage": "cách dùng",
            "price": "giá nếu có"
        }}
    ],
    "total_price": "tổng tiền nếu có",
    "notes": "ghi chú thêm"
}}

Chỉ trả về JSON, không giải thích."""
            
        elif doc_type in ["invoice", "receipt"]:
            prompt = f"""Phân tích hóa đơn/biên lai sau và trích xuất thông tin:

{text}

Trả về JSON với format:
{{
    "vendor": "tên cửa hàng/đơn vị",
    "date": "ngày",
    "items": [
        {{
            "name": "tên sản phẩm/dịch vụ",
            "quantity": "số lượng",
            "unit_price": "đơn giá",
            "total": "thành tiền"
        }}
    ],
    "subtotal": "tạm tính",
    "tax": "thuế nếu có",
    "total": "tổng cộng",
    "payment_method": "phương thức thanh toán nếu có",
    "notes": "ghi chú"
}}

Chỉ trả về JSON, không giải thích."""
            
        else:
            prompt = f"""Phân tích tài liệu sau và trích xuất thông tin quan trọng:

{text}

Trả về JSON với các thông tin quan trọng tìm được.
Chỉ trả về JSON, không giải thích."""

        response = await AIService.call_groq_api(prompt, "Bạn là chuyên gia phân tích tài liệu.")
        
        # Parse JSON từ response
        try:
            # Tìm JSON trong response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        return {"raw_analysis": response}
        
    except Exception as e:
        return {"error": str(e), "raw_text": text[:500]}


def _generate_title(doc_type: str, extracted_data: dict) -> str:
    """Tự động tạo tiêu đề cho tài liệu"""
    from datetime import datetime
    date_str = datetime.now().strftime("%d/%m/%Y")
    
    type_names = {
        "prescription": "Đơn thuốc",
        "invoice": "Hóa đơn",
        "receipt": "Biên lai",
        "other": "Tài liệu"
    }
    
    base_name = type_names.get(doc_type, "Tài liệu")
    
    # Thêm thông tin bổ sung nếu có
    if doc_type == "prescription" and extracted_data.get("hospital"):
        return f"{base_name} - {extracted_data['hospital']} ({date_str})"
    elif doc_type in ["invoice", "receipt"] and extracted_data.get("vendor"):
        return f"{base_name} - {extracted_data['vendor']} ({date_str})"
    
    return f"{base_name} {date_str}"


def _prepare_document_context(documents: List[DocumentMemory]) -> str:
    """Chuẩn bị context từ danh sách tài liệu cho AI"""
    context_parts = []
    
    for doc in documents:
        doc_info = f"""
=== {doc.title or 'Tài liệu'} (ID: {doc.id}, Loại: {doc.doc_type}) ===
Nội dung gốc:
{doc.original_text}

Thông tin đã trích xuất:
{json.dumps(doc.extracted_data, ensure_ascii=False, indent=2) if doc.extracted_data else 'Chưa có'}
"""
        context_parts.append(doc_info)
    
    return "\n\n".join(context_parts)
