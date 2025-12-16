# API DOCUMENTATION - NhoApp Backend

**Base URL:** `http://localhost:8010`  
**API Version:** v1  
**Swagger UI:** `http://localhost:8010/docs`

---

## 1. AUTHENTICATION (Xác thực)

### POST `/api/v1/auth/login`
**Đăng nhập**
- Body: `{"username": "string", "password": "string"}`
- Response: `{"access_token": "...", "token_type": "bearer"}`

### POST `/api/v1/auth/register`
**Đăng ký tài khoản mới**
- Body: `{"username": "string", "email": "string", "password": "string", "full_name": "string"}`
- Response: User object

---

## 2. USER PROFILE (Hồ sơ người dùng)

### GET `/api/v1/profile`
**Lấy thông tin profile**
- Headers: `Authorization: Bearer <token>`
- Response: Profile object với thông tin y tế, sở thích, ngày quan trọng

### POST `/api/v1/profile`
**Tạo/cập nhật profile**
- Body: `{"full_name": "...", "age": 70, "medical_conditions": [], "medications": [], "hobbies": []}`
- Response: Profile object

---

## �� 3. DIARY (Nhật ký)

### POST `/api/v1/diary`
**Tạo nhật ký từ ảnh chữ viết tay**
- Content-Type: `multipart/form-data`
- Form Data:
  - `file`: image file (jpg, png)
  - `auto_analyze`: boolean (default: true) - Tự động phân tích cảm xúc
- Chức năng:
  - OCR: Trích xuất text từ ảnh (Tesseract hoặc OpenAI Vision)
  - AI: Phân tích cảm xúc (vui_vẻ, buồn, nhớ_nhung, ...)
- Response: Diary object với `content`, `emotion`, `image_url`

### GET `/api/v1/diary?limit=20`
**Lấy danh sách nhật ký**
- Query: `limit` (default: 20)
- Response: Array of Diary objects, sắp xếp mới nhất

---

## 4. NOTES (Ghi chú thông minh)

### POST `/api/v1/note`
**Tạo ghi chú từ ảnh + phân tích AI**
- Form Data:
  - `file`: image
  - `auto_analyze`: boolean - AI phân tích category, thời gian, độ ưu tiên
- Chức năng AI:
  - Phân loại: medication (thuốc), appointment (hẹn), health (sức khỏe), task (nhiệm vụ)
  - Trích xuất thời gian: "uống thuốc 8h sáng" → 2025-12-12 08:00
  - Độ ưu tiên: high/medium/low
  - Tự động tạo reminder nếu cần
- Response: Note object + generated Reminders

### GET `/api/v1/note?limit=20`
**Lấy danh sách ghi chú**

---

## 5. REMINDERS (Nhắc nhở)

### POST `/api/v1/reminder`
**Tạo nhắc nhở thủ công**
- Body: `{"title": "Uống thuốc huyết áp", "remind_at": "2025-12-13T08:00:00", "category": "medication", "priority": "high"}`

### GET `/api/v1/reminder?status=active&limit=20`
**Lấy danh sách nhắc nhở**
- Query: `status` (active/completed), `limit`

### PUT `/api/v1/reminder/{id}`
**Cập nhật nhắc nhở**
- Body: `{"is_completed": 1}`

---

## 6. MEMORIES (Kỷ niệm gia đình)

### POST `/api/v1/memories/photo_audio`
**Lưu kỷ niệm với ảnh + audio**
- Form Data:
  - `image`: image file (required)
  - `audio`: audio file (optional)
  - `content`: text description
  - `tags`: JSON array ["gia_đình", "tết_2024"]
- Chức năng:
  - Upload file lên Cloudflare R2
  - Lưu URL vào database
- Response: Memory object

### POST `/api/v1/memories`
**Tạo kỷ niệm text-only**
- Body: `{"content": "Hôm nay con về thăm...", "tags": ["gia_đình"]}`

### GET `/api/v1/memories?limit=20`
**Lấy danh sách kỷ niệm**

### GET `/api/v1/memories/prompt`
**Lấy gợi ý AI để kể chuyện**
- Chức năng: AI phân tích lịch sử nhật ký + kỷ niệm → gợi ý câu hỏi thú vị
- Response: `{"prompt": "Bác có nhớ lần đầu gặp bà nội không ạ?"}`

### GET `/api/v1/memories/{id}`
**Lấy chi tiết 1 kỷ niệm**

### PUT `/api/v1/memories/{id}`
**Cập nhật kỷ niệm**

### DELETE `/api/v1/memories/{id}`
**Xóa kỷ niệm**

---

## 7. HEALTH (Sức khỏe)

### POST `/api/v1/health/logs`
**Ghi nhật ký sức khỏe**
- Body: `{"log_type": "blood_pressure", "value": "120/80", "unit": "mmHg", "notes": "Buổi sáng"}`
- Loại: blood_pressure, blood_sugar, weight, medication, symptom

### GET `/api/v1/health/logs?limit=10`
**Lấy nhật ký sức khỏe**

### GET `/api/v1/health/insights`
**Phân tích xu hướng sức khỏe bằng AI**
- Chức năng:
  - Phân tích 30 bản ghi gần nhất
  - Kết hợp thông tin y tế từ profile
  - AI đưa ra nhận xét + khuyến nghị
- Response: `{"insights": "Huyết áp có xu hướng tăng...", "suggestion": "Nên giảm muối..."}`

---

## 8. CHAT AI (Trò chuyện)

### POST `/api/v1/chat`
**Chat với AI có ngữ cảnh**
- Body: `{"message": "Hôm nay tôi cảm thấy mệt mỏi"}`
- Chức năng:
  - Load profile người dùng (tuổi, bệnh lý, thuốc)
  - Load lịch sử chat gần đây
  - AI trả lời ấm áp, có ngữ cảnh
  - Lưu conversation history
- Response: `{"message": "Bác nghỉ ngơi chưa ạ? Với tuổi 75 và đang uống thuốc huyết áp..."}`

---

## 9. OCR (Nhận dạng chữ)

### POST `/api/v1/ocr`
**Trích xuất text từ ảnh**
- Form Data: `file` (image)
- Query: `lang=vie` (default)
- Engine:
  - Primary: Tesseract (free, offline)
  - Fallback: OpenAI Vision (paid, cao cấp)
- Response: `{"text": "extracted content", "confidence": 0.95, "language": "vie"}`

---

## 10. AI SERVICE CONFIGURATION

### AI Provider (2 options):
1. **Groq API** (mặc định)
   - Model: Llama 3.3 70B
   - Giá: ~$0.59/1M tokens (rẻ hơn 94.6% so với OpenAI)
   - Tốc độ: Rất nhanh
   - Hạn chế: Không hỗ trợ function calling

2. **OpenAI** (fallback)
   - Model: GPT-4o-mini
   - Giá: ~$10/1M tokens
   - Function calling: ✅
   - Vision API: ✅

### OCR Engine (2 options):
1. **Tesseract** (mặc định)
   - Free, offline
   - Hỗ trợ 100+ ngôn ngữ
   - Tốt với chữ in rõ ràng

2. **OpenAI Vision** (fallback)
   - Paid API
   - Tốt với chữ viết tay, chữ mờ
   - Hiểu ngữ cảnh tốt hơn

---

## RESPONSE FORMAT

### Success Response:
```json
{
  "http_code": 200,
  "success": true,
  "data": {...}
}
```

### Error Response:
```json
{
  "http_code": 400,
  "success": false,
  "message": "Lỗi mô tả",
  "errors": [...]
}
```

---

## AUTHENTICATION

Tất cả APIs (trừ `/auth/login`, `/auth/register`) yêu cầu JWT token:

```bash
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

---

## USE CASES

### 1. Người già viết nhật ký bằng tay
```
POST /api/v1/diary (upload ảnh)
→ OCR trích text
→ AI phân tích cảm xúc
→ Lưu vào database
```

### 2. Ghi chú "Ngày mai khám bệnh 9h"
```
POST /api/v1/note (upload ảnh ghi chú)
→ OCR đọc text
→ AI phân tích:
  - Category: appointment
  - DateTime: 2025-12-13 09:00
  - Priority: high
→ Tự động tạo reminder
```

### 3. Lưu ảnh gia đình + kể chuyện bằng giọng nói
```
POST /api/v1/memories/photo_audio
→ Upload ảnh lên R2 Storage
→ Upload audio lên R2 Storage
→ Lưu URLs + content
```

### 4. AI phân tích sức khỏe
```
GET /api/v1/health/insights
→ Load 30 bản ghi gần nhất
→ Load profile y tế
→ AI phân tích xu hướng
→ Đưa ra khuyến nghị
```

---

## TECH STACK

- **Backend:** FastAPI 0.104+
- **Database:** PostgreSQL 16
- **ORM:** SQLAlchemy 2.0
- **Migration:** Alembic
- **AI:** Groq API (Llama 3.3 70B) + OpenAI (GPT-4o-mini)
- **OCR:** Tesseract + OpenAI Vision
- **Storage:** Cloudflare R2
- **Auth:** JWT (FastAPI Security)
- **Validation:** Pydantic v2

---

## DEPLOYMENT

```bash
# Start services
docker compose up -d

# Check health
curl http://localhost:8010/healthcheck

# View docs
open http://localhost:8010/docs
```

---

**Swagger UI:** http://localhost:8010/docs - Xem interactive API documentation
