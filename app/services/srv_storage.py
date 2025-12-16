import uuid
import boto3
import logging
from typing import Tuple
from datetime import datetime
from app.core.config import settings

logger = logging.getLogger(__name__)

class StorageService:
    @staticmethod
    def _get_s3_client():
        """Tạo S3 client cho Cloudflare R2"""
        return boto3.client(
            's3',
            endpoint_url=settings.R2_ENDPOINT_URL,
            aws_access_key_id=settings.R2_ACCESS_KEY_ID,
            aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
            region_name='auto'
        )
    
    @staticmethod
    async def save_image(file_content: bytes, content_type: str, user_id: int) -> str:
        """Upload ảnh lên R2"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_ext = content_type.split('/')[-1] if '/' in content_type else 'jpg'
        filename = f"uploads/user_{user_id}/images/{timestamp}_{uuid.uuid4().hex[:8]}.{file_ext}"
        
        try:
            s3_client = StorageService._get_s3_client()
            s3_client.put_object(
                Bucket=settings.R2_BUCKET_NAME,
                Key=filename,
                Body=file_content,
                ContentType=content_type
            )
            return f"{settings.R2_PUBLIC_URL}/{filename}"
        except Exception as e:
            logger.error(f"Lỗi upload ảnh: {e}")
            raise Exception(f"Upload ảnh thất bại: {str(e)}")

    @staticmethod
    async def save_audio(file_content: bytes, content_type: str, user_id: int) -> str:
        """Upload audio lên R2"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_ext = content_type.split('/')[-1] if '/' in content_type else 'mp3'
        filename = f"uploads/user_{user_id}/audio/{timestamp}_{uuid.uuid4().hex[:8]}.{file_ext}"
        
        try:
            s3_client = StorageService._get_s3_client()
            s3_client.put_object(
                Bucket=settings.R2_BUCKET_NAME,
                Key=filename,
                Body=file_content,
                ContentType=content_type
            )
            return f"{settings.R2_PUBLIC_URL}/{filename}"
        except Exception as e:
            logger.error(f"Lỗi upload audio: {e}")
            raise Exception(f"Upload audio thất bại: {str(e)}")

    @staticmethod
    async def delete_file(file_url: str) -> bool:
        """Xóa file từ R2"""
        try:
            # Extract filename from URL
            if settings.R2_PUBLIC_URL in file_url:
                filename = file_url.replace(f"{settings.R2_PUBLIC_URL}/", "")
            else:
                # Fallback: lấy phần sau domain
                filename = file_url.split("/")[-1]
            
            s3_client = StorageService._get_s3_client()
            s3_client.delete_object(
                Bucket=settings.R2_BUCKET_NAME,
                Key=filename
            )
            return True
        except Exception as e:
            logger.error(f"Lỗi xóa file: {e}")
            return False

    @staticmethod
    def validate_file_type(content_type: str, allowed_types: Tuple[str, ...]) -> bool:
        return any(content_type.startswith(t) for t in allowed_types)
