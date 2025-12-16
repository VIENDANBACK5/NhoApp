import aiohttp
import re
import os
import logging
from typing import Optional, List, Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class AIService:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_API_URL = os.getenv("OPENAI_API_URL", "https://api.openai.com/v1/chat/completions")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    GROQ_API_URL = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_API_URL = os.getenv("GEMINI_API_URL", "https://generativelanguage.googleapis.com/v1beta/models")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    
    AI_PROVIDER = os.getenv("AI_PROVIDER", "groq")  # "groq", "gemini", "openai"
    TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.7"))
    MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "1024"))
    
    @staticmethod
    async def call_gemini_api(prompt: str, system_prompt: str = "") -> Optional[str]:
        """Call Google Gemini API (free tier available)"""
        try:
            if not AIService.GEMINI_API_KEY:
                logger.warning("Gemini API key not configured")
                return None
            
            url = f"{AIService.GEMINI_API_URL}/{AIService.GEMINI_MODEL}:generateContent?key={AIService.GEMINI_API_KEY}"
            
            headers = {
                "Content-Type": "application/json"
            }
            
            # Gemini API format
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": f"{system_prompt}\n\n{prompt}" if system_prompt else prompt}
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": AIService.TEMPERATURE,
                    "maxOutputTokens": AIService.MAX_TOKENS
                }
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        # Extract text from Gemini response
                        candidates = data.get('candidates', [])
                        if candidates:
                            content = candidates[0].get('content', {})
                            parts = content.get('parts', [])
                            if parts:
                                return parts[0].get('text', '')
                        return None
                    else:
                        error_text = await response.text()
                        logger.error(f"Gemini API Error: {error_text}")
                        return None
                        
        except Exception as e:
            logger.error(f"Error calling Gemini API: {e}")
            return None
    
    @staticmethod
    async def call_groq_api(prompt: str, system_prompt: str = "") -> Optional[str]:
        """Call Groq API (cheaper alternative to OpenAI)"""
        try:
            if not AIService.GROQ_API_KEY:
                logger.warning("Groq API key not configured")
                return None
            
            headers = {
                "Authorization": f"Bearer {AIService.GROQ_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": AIService.GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": AIService.TEMPERATURE,
                "max_tokens": AIService.MAX_TOKENS
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(AIService.GROQ_API_URL, json=payload, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['choices'][0]['message']['content']
                    else:
                        error_text = await response.text()
                        logger.error(f"Groq API Error: {error_text}")
                        return None
                        
        except Exception as e:
            logger.error(f"Error calling Groq API: {e}")
            return None
    
    @staticmethod
    async def call_ai_api(prompt: str, system_prompt: str = "", functions: List[Dict] = None, function_call: str = "auto") -> Optional[str]:
        """
        Universal AI API caller - supports Groq, Gemini, and OpenAI
        Priority: Groq (fast) -> Gemini (free) -> OpenAI (paid)
        """
        try:
            # Thử Groq trước (nhanh nhất)
            if AIService.AI_PROVIDER == "groq" and AIService.GROQ_API_KEY:
                if functions:
                    logger.info("Groq doesn't support function calling, skipping")
                else:
                    result = await AIService.call_groq_api(prompt, system_prompt)
                    if result:
                        return result
                    logger.warning("Groq failed, trying Gemini")
            
            # Thử Gemini (miễn phí)
            if AIService.GEMINI_API_KEY:
                if functions:
                    logger.info("Gemini function calling limited, skipping")
                else:
                    result = await AIService.call_gemini_api(prompt, system_prompt)
                    if result:
                        return result
                    logger.warning("Gemini failed, falling back to OpenAI")
            
            if not AIService.OPENAI_API_KEY or AIService.OPENAI_API_KEY == "your_openai_api_key_here":
                return "Xin chào! Tôi là trợ lý AI hỗ trợ người cao tuổi."
            
            headers = {
                "Authorization": f"Bearer {AIService.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": AIService.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": AIService.TEMPERATURE,
                "max_tokens": AIService.MAX_TOKENS
            }
            
            if functions:
                payload["functions"] = functions
                payload["function_call"] = function_call
            
            async with aiohttp.ClientSession() as session:
                async with session.post(AIService.OPENAI_API_URL, json=payload, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        message = data['choices'][0]['message']
                        
                        if message.get('function_call'):
                            return message
                        
                        return message.get('content')
                    else:
                        error_text = await response.text()
                        logger.error(f"OpenAI API Error: {error_text}")
                        return "Xin lỗi, hệ thống AI đang gặp sự cố."
                        
        except Exception as e:
            logger.error(f"Error calling AI API: {e}")
            return "Xin lỗi, đã xảy ra lỗi khi xử lý yêu cầu."
    
    @staticmethod
    def generate_summary_prompt(text: str) -> str:
        return f"""Bạn là trợ lý AI giúp người cao tuổi ghi chép nhật ký. 

Hãy TÓM TẮT nhật ký sau đây một cách ngắn gọn, dễ hiểu, ấm áp và có cảm xúc. 
Nên giữ lại các chi tiết quan trọng về: người, địa điểm, cảm xúc, sự kiện đặc biệt.

Nhật ký gốc:
{text}

Tóm tắt (2-3 câu ngắn gọn):"""
    
    @staticmethod
    async def summarize_diary(text: str) -> Optional[str]:
        return await AIService.call_ai_api(
            AIService.generate_summary_prompt(text),
            "Bạn là trợ lý tóm tắt nhật ký cho người cao tuổi."
        )
    
    @staticmethod
    async def analyze_emotion(text: str) -> Optional[str]:
        prompt = f"""Phân tích cảm xúc chính trong đoạn text sau của người cao tuổi.
Trả lời CHỈ MỘT TỪ: vui_vẻ, hạnh_phúc, buồn, lo_lắng, bình_thường, nhớ_nhung, biết_ơn, cô_đơn

Text: {text}

Cảm xúc:"""
        
        result = await AIService.call_ai_api(prompt, "Bạn là chuyên gia phân tích cảm xúc.")
        return result.strip().lower() if result else "bình_thường"
    
    @staticmethod
    async def analyze_note(content: str, user_profile: Optional[Dict] = None) -> Dict:
        profile_context = ""
        if user_profile:
            profile_context = f"""
Thông tin người dùng:
- Tên: {user_profile.get('full_name', 'N/A')}
- Tuổi: {user_profile.get('age', 'N/A')}
- Bệnh lý: {', '.join(user_profile.get('medical_conditions', [])) or 'Không có'}
- Thuốc đang dùng: {', '.join([m.get('name', '') for m in user_profile.get('medications', [])]) or 'Không có'}
"""
        
        prompt = f"""{profile_context}

Phân tích ghi chú sau và trả lời CHÍNH XÁC theo format JSON (không thêm text nào khác):

Ghi chú: "{content}"

{{
  "category": "medication|event|appointment|task|health|other",
  "extracted_datetime": "YYYY-MM-DD HH:MM hoặc null",
  "priority": "high|medium|low",
  "should_create_reminder": true|false,
  "reminder_suggestion": "Gợi ý tiêu đề nhắc nhở (nếu có)",
  "analysis": "Giải thích ngắn gọn"
}}"""
        
        result = await AIService.call_ai_api(
            prompt,
            "Bạn là AI phân tích ghi chú thông minh. Trả lời CHỈ JSON."
        )
        
        if result:
            try:
                cleaned = result.strip()
                if cleaned.startswith("```"):
                    cleaned = re.sub(r'^```(?:json)?\n?', '', cleaned)
                    cleaned = re.sub(r'\n?```$', '', cleaned)
                
                import json
                return json.loads(cleaned)
            except:
                pass
        
        return {
            "category": "other",
            "extracted_datetime": None,
            "priority": "medium",
            "should_create_reminder": False,
            "reminder_suggestion": None,
            "analysis": "Không thể phân tích"
        }
    
    @staticmethod
    def generate_reminders_from_note(note_id: int, note_content: str, analysis: Dict, user_id: int) -> List[Dict]:
        reminders = []
        
        if not analysis.get('should_create_reminder'):
            return reminders
        
        extracted_dt = analysis.get('extracted_datetime')
        if not extracted_dt:
            return reminders
        
        try:
            remind_time = datetime.fromisoformat(extracted_dt)
            category = analysis.get('category')
            
            if category == 'medication':
                reminders.append({
                    "user_id": user_id,
                    "note_id": note_id,
                    "title": f"{analysis.get('reminder_suggestion', 'Uống thuốc')}",
                    "description": note_content,
                    "remind_at": remind_time - timedelta(minutes=30),
                    "is_completed": False
                })
            
            elif category == 'appointment':
                reminders.append({
                    "user_id": user_id,
                    "note_id": note_id,
                    "title": f"Nhắc lịch hẹn ngày mai",
                    "description": note_content,
                    "remind_at": remind_time - timedelta(days=1),
                    "is_completed": False
                })
                reminders.append({
                    "user_id": user_id,
                    "note_id": note_id,
                    "title": f"{analysis.get('reminder_suggestion', 'Chuẩn bị đi khám')}",
                    "description": note_content,
                    "remind_at": remind_time - timedelta(hours=1),
                    "is_completed": False
                })
            
            elif category == 'event':
                reminders.append({
                    "user_id": user_id,
                    "note_id": note_id,
                    "title": f"{analysis.get('reminder_suggestion', 'Sự kiện sắp diễn ra')}",
                    "description": note_content,
                    "remind_at": remind_time - timedelta(days=1),
                    "is_completed": False
                })
            
            else:
                reminders.append({
                    "user_id": user_id,
                    "note_id": note_id,
                    "title": analysis.get('reminder_suggestion', 'Nhắc nhở'),
                    "description": note_content,
                    "remind_at": remind_time,
                    "is_completed": False
                })
        
        except Exception as e:
            logger.error(f"Error generating reminders: {e}")
        
        return reminders
    
    @staticmethod
    async def generate_memory_prompt_text(diaries: List, memories: List, user_profile: Optional[Dict] = None) -> Optional[str]:
        recent_diaries = sorted(diaries, key=lambda x: x.created_at, reverse=True)[:3]
        diary_context = "\n".join([f"- {d.summary or d.content[:100]}" for d in recent_diaries])
        
        recent_memories = sorted(memories, key=lambda x: x.created_at, reverse=True)[:3]
        memory_context = "\n".join([f"- {m.content[:100]}" for m in recent_memories])
        
        profile_context = ""
        if user_profile:
            hobbies = user_profile.hobbies or []
            important_dates = user_profile.important_dates or []
            profile_context = f"""
Thông tin cá nhân:
- Sở thích: {', '.join(hobbies) if hobbies else 'Chưa có'}
- Ngày quan trọng: {', '.join([str(d) for d in important_dates]) if important_dates else 'Chưa có'}
"""
        
        prompt = f"""Bạn là trợ lý AI thân thiện giúp người cao tuổi gợi nhớ lại kỷ niệm.

{profile_context}

Nhật ký gần đây:
{diary_context if diary_context else "Chưa có nhật ký"}

Ký ức đã lưu:
{memory_context if memory_context else "Chưa có ký ức"}

Yêu cầu:
- Tạo MỘT câu hỏi gợi mở sâu sắc, ấm áp để khơi gợi ký ức đẹp
- Câu hỏi phải tự nhiên, thân mật như cháu hỏi ông bà
- Liên kết với thông tin cá nhân, sở thích, nhật ký gần đây
- Gợi mở về: gia đình, tuổi thơ, món ăn, địa điểm, con người...

Câu hỏi gợi nhớ:"""
        
        return await AIService.call_ai_api(
            prompt,
            "Bạn là trợ lý tạo câu hỏi gợi nhớ cho người cao tuổi."
        )
    
    @staticmethod
    async def analyze_health_trend(health_logs: List, user_profile: Optional[Dict] = None) -> Optional[str]:
        if not health_logs:
            return None
        
        from datetime import datetime
        recent_logs = sorted(health_logs, key=lambda x: x.created_at, reverse=True)[:10]
        log_summary = "\n".join([
            f"- {log.log_type}: {log.value} ({datetime.fromtimestamp(log.created_at).strftime('%Y-%m-%d')})"
            for log in recent_logs
        ])
        
        medical_context = ""
        if user_profile and user_profile.medical_conditions:
            medical_context = f"Bệnh lý hiện tại: {', '.join(user_profile.medical_conditions)}"
        
        prompt = f"""{medical_context}

Dữ liệu sức khỏe gần đây:
{log_summary}

Hãy phân tích xu hướng sức khỏe và đưa ra lời khuyên ngắn gọn (2-3 câu), thân thiện, dễ hiểu cho người cao tuổi.
Nếu thấy dấu hiệu bất thường, khuyên nên gặp bác sĩ."""
        
        return await AIService.call_ai_api(
            prompt,
            "Bạn là trợ lý sức khỏe AI, không phải bác sĩ, chỉ đưa ra lời khuyên tham khảo."
        )
    
    @staticmethod
    def get_current_datetime_info() -> Dict:
        from datetime import datetime
        now = datetime.now()
        
        weekdays_vi = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']
        weekday = weekdays_vi[now.weekday()]
        
        return {
            "datetime": now.strftime('%Y-%m-%d %H:%M:%S'),
            "date": now.strftime('%d/%m/%Y'),
            "time": now.strftime('%H:%M'),
            "weekday": weekday,
            "day": now.day,
            "month": now.month,
            "year": now.year,
            "formatted": f"{now.strftime('%H:%M')}, {weekday}, ngày {now.day} tháng {now.month} năm {now.year}"
        }
    
    @staticmethod
    def convert_to_lunar_date(day: int, month: int, year: int) -> Dict:
        try:
            from lunarcalendar import Converter, Lunar
            solar_date = Converter.Solar2Lunar(year, month, day)
            
            return {
                "lunar_day": solar_date.day,
                "lunar_month": solar_date.month,
                "lunar_year": solar_date.year,
                "is_leap": solar_date.isleap,
                "formatted": f"Ngày {solar_date.day} tháng {solar_date.month} năm {solar_date.year} âm lịch"
            }
        except Exception as e:
            logger.error(f"Lỗi chuyển đổi lịch âm: {e}")
            return {
                "lunar_day": day,
                "lunar_month": month,
                "lunar_year": year,
                "formatted": "Không thể chuyển đổi lịch âm"
            }
    
    @staticmethod
    async def chat_with_context(
        user_message: str,
        conversation_history: List[Dict],
        user_profile: Optional[Dict] = None
    ) -> Optional[str]:
        system_prompt = "Bạn là trợ lý AI hỗ trợ người cao tuổi. Luôn xưng 'cháu' và gọi người dùng là 'bác/ông/bà'. Lịch sự, kính trọng, thân thiện. Trả lời ngắn gọn 1-3 câu."
        
        messages = [{"role": "system", "content": system_prompt}]
        
        if conversation_history:
            messages.extend(conversation_history[-5:])
        
        messages.append({"role": "user", "content": user_message})
        
        try:
            if not AIService.OPENAI_API_KEY or AIService.OPENAI_API_KEY == "your_openai_api_key_here":
                return "Dạ bác, cháu đang gặp sự cố với hệ thống. Bác vui lòng thử lại sau ạ."
            
            headers = {
                "Authorization": f"Bearer {AIService.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": AIService.OPENAI_MODEL,
                "messages": messages,
                "temperature": AIService.TEMPERATURE,
                "max_tokens": AIService.MAX_TOKENS
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(AIService.OPENAI_API_URL, json=payload, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['choices'][0]['message']['content']
                    else:
                        return "Dạ bác, cháu đang gặp chút vấn đề. Bác thử lại sau nhé ạ."
        except Exception as e:
            logger.error(f"Chat error: {e}")
            return "Dạ bác, có lỗi xảy ra rồi ạ. Bác thử lại sau nhé."

    @staticmethod
    async def analyze_documents(question: str, document_context: str) -> str:
        """
        AI phân tích và trả lời câu hỏi dựa trên tài liệu đã lưu
        """
        system_prompt = """Bạn là trợ lý AI chuyên phân tích tài liệu y tế và hóa đơn.
Nhiệm vụ: Dựa trên các tài liệu được cung cấp, trả lời câu hỏi của người dùng một cách chính xác.

Khi tính toán:
- Nếu là tiền: tính chính xác và format số tiền (VD: 150.000đ)
- Nếu là số lượng thuốc: đếm cẩn thận từng loại
- Nếu so sánh: liệt kê rõ ràng từng mục

Trả lời bằng tiếng Việt, thân thiện với người cao tuổi. Xưng 'cháu', gọi người dùng là 'bác'."""

        prompt = f"""Dựa trên các tài liệu sau:

{document_context}

Câu hỏi của bác: {question}

Hãy trả lời chi tiết và chính xác."""

        try:
            # Ưu tiên dùng Groq (rẻ hơn, context window lớn)
            if AIService.GROQ_API_KEY:
                response = await AIService.call_groq_api(prompt, system_prompt)
                if response:
                    return response
            
            # Fallback sang OpenAI
            if AIService.OPENAI_API_KEY and AIService.OPENAI_API_KEY != "your_openai_api_key_here":
                headers = {
                    "Authorization": f"Bearer {AIService.OPENAI_API_KEY}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": AIService.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.3,  # Lower temperature for accuracy
                    "max_tokens": 2048
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(AIService.OPENAI_API_URL, json=payload, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data['choices'][0]['message']['content']
            
            return "Dạ bác, cháu không thể phân tích được. Bác kiểm tra lại API key nhé ạ."
            
        except Exception as e:
            logger.error(f"Document analysis error: {e}")
            return f"Dạ bác, có lỗi khi phân tích: {str(e)}"
