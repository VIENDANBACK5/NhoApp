import base64
import aiohttp
import os
import logging
from typing import Optional
import io

logger = logging.getLogger(__name__)


class OCRService:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
    OCR_ENGINE = os.getenv("OCR_ENGINE", "openai")  # "openai" or "tesseract"
    TESSERACT_CMD = os.getenv("TESSERACT_CMD", "/usr/bin/tesseract")
    
    @staticmethod
    async def extract_text_with_tesseract(image_bytes: bytes, lang: str = "vi") -> str:
        """
        Extract text using Tesseract OCR (free, offline)
        Languages: vi (Vietnamese), eng (English), vie+eng (both)
        """
        try:
            import pytesseract
            from PIL import Image
            
            if OCRService.TESSERACT_CMD:
                pytesseract.pytesseract.tesseract_cmd = OCRService.TESSERACT_CMD
            
            lang_map = {
                "vi": "vie+eng",
                "en": "eng",
                "vie_Latn": "vie+eng"
            }
            tesseract_lang = lang_map.get(lang, "vie+eng")
            
            image = Image.open(io.BytesIO(image_bytes))
            extracted_text = pytesseract.image_to_string(image, lang=tesseract_lang)
            return extracted_text.strip()
            
        except ImportError:
            raise Exception("Tesseract not installed. Run: pip install pytesseract")
        except Exception as e:
            raise Exception(f"Tesseract OCR error: {str(e)}")
    
    @staticmethod
    async def extract_text_with_openai(image_bytes: bytes, lang: str = "vi") -> str:
        """Extract text using OpenAI Vision API (paid, high quality)"""
        try:
            if not OCRService.OPENAI_API_KEY or OCRService.OPENAI_API_KEY == "your_openai_api_key_here":
                raise Exception("OPENAI_API_KEY chưa được cấu hình")
            
            base64_image = base64.b64encode(image_bytes).decode('utf-8')
            
            headers = {
                "Authorization": f"Bearer {OCRService.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "gpt-4o-mini",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Trích xuất TẤT CẢ văn bản trong ảnh này. Chỉ trả về text thuần túy, không giải thích, không format markdown. Nếu có nhiều đoạn, xuống dòng giữa các đoạn."
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 1000
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(OCRService.OPENAI_API_URL, json=payload, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        extracted_text = data['choices'][0]['message']['content']
                        return extracted_text.strip()
                    else:
                        error_text = await response.text()
                        raise Exception(f"OpenAI API error: {error_text}")
                        
        except Exception as e:
            raise Exception(f"OpenAI OCR error: {str(e)}")
    
    @staticmethod
    async def extract_text_with_gemini(image_bytes: bytes, lang: str = "vi") -> str:
        """Extract text using Google Gemini Vision API (free tier available)"""
        try:
            GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
            if not GEMINI_API_KEY:
                raise Exception("GEMINI_API_KEY chưa được cấu hình")
            
            base64_image = base64.b64encode(image_bytes).decode('utf-8')
            
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
            
            headers = {
                "Content-Type": "application/json"
            }
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": "Trích xuất TẤT CẢ văn bản trong ảnh này. Chỉ trả về text thuần túy, không giải thích, không format markdown. Nếu có nhiều đoạn, xuống dòng giữa các đoạn."
                            },
                            {
                                "inline_data": {
                                    "mime_type": "image/png",
                                    "data": base64_image
                                }
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.1,
                    "maxOutputTokens": 2000
                }
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        candidates = data.get('candidates', [])
                        if candidates:
                            content = candidates[0].get('content', {})
                            parts = content.get('parts', [])
                            if parts:
                                return parts[0].get('text', '').strip()
                        return ""
                    else:
                        error_text = await response.text()
                        raise Exception(f"Gemini API error: {error_text}")
                        
        except Exception as e:
            raise Exception(f"Gemini OCR error: {str(e)}")
    
    @staticmethod
    async def extract_text_from_image(image_bytes: bytes, lang: str = "vi", engine: Optional[str] = None) -> str:
        """
        Universal OCR method - supports multiple engines
        
        Args:
            image_bytes: Image data as bytes
            lang: Language code (vi, en, etc.)
            engine: OCR engine to use ("tesseract", "gemini", "openai", or None for auto)
        
        Returns:
            Extracted text
        """
        try:
            selected_engine = engine or OCRService.OCR_ENGINE
            
            if selected_engine == "tesseract":
                try:
                    return await OCRService.extract_text_with_tesseract(image_bytes, lang)
                except Exception as e:
                    logger.warning(f"Tesseract failed: {e}, falling back to Gemini")
                    try:
                        return await OCRService.extract_text_with_gemini(image_bytes, lang)
                    except Exception as e2:
                        logger.warning(f"Gemini failed: {e2}, falling back to OpenAI")
                        return await OCRService.extract_text_with_openai(image_bytes, lang)
            
            elif selected_engine == "gemini":
                return await OCRService.extract_text_with_gemini(image_bytes, lang)
            
            elif selected_engine == "openai":
                return await OCRService.extract_text_with_openai(image_bytes, lang)
            
            else:
                raise Exception(f"Unknown OCR engine: {selected_engine}")
                
        except Exception as e:
            raise Exception(f"Lỗi OCR: {str(e)}")
