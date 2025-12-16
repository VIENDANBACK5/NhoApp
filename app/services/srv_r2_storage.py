import boto3
import uuid
import logging
from typing import Optional
from datetime import datetime
from botocore.exceptions import ClientError
from app.core.config import settings

logger = logging.getLogger(__name__)


class R2StorageService:
    """Cloudflare R2 Storage Service sử dụng boto3 (S3-compatible)"""
    
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            endpoint_url=settings.R2_ENDPOINT_URL,
            aws_access_key_id=settings.R2_ACCESS_KEY_ID,
            aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
            region_name='auto'
        )
        self.bucket_name = settings.R2_BUCKET_NAME
        self.public_url = settings.R2_PUBLIC_URL
    
    async def upload_file(self, file_content: bytes, content_type: str, 
                         user_id: int, file_type: str = 'images') -> str:
        """
        Upload file lên R2
        
        Args:
            file_content: Nội dung file dạng bytes
            content_type: MIME type (image/jpeg, audio/mpeg, ...)
            user_id: ID người dùng
            file_type: Loại file (images, audio, videos)
        
        Returns:
            URL public để truy cập file
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_ext = content_type.split('/')[-1]
            if file_ext == 'jpeg':
                file_ext = 'jpg'
            
            filename = f"uploads/user_{user_id}/{file_type}/{timestamp}_{uuid.uuid4().hex[:8]}.{file_ext}"
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=filename,
                Body=file_content,
                ContentType=content_type,
                ACL='public-read'
            )
            
            if self.public_url:
                return f"{self.public_url}/{filename}"
            else:
                return f"{settings.R2_ENDPOINT_URL}/{self.bucket_name}/{filename}"
                
        except ClientError as e:
            logger.error(f"Lỗi upload file lên R2: {e}")
            raise Exception(f"Upload thất bại: {str(e)}")
    
    async def upload_image(self, file_content: bytes, content_type: str, user_id: int) -> str:
        """Upload ảnh lên R2"""
        return await self.upload_file(file_content, content_type, user_id, 'images')
    
    async def upload_audio(self, file_content: bytes, content_type: str, user_id: int) -> str:
        """Upload audio lên R2"""
        return await self.upload_file(file_content, content_type, user_id, 'audio')
    
    async def upload_video(self, file_content: bytes, content_type: str, user_id: int) -> str:
        """Upload video lên R2"""
        return await self.upload_file(file_content, content_type, user_id, 'videos')
    
    async def delete_file(self, file_url: str) -> bool:
        """
        Xóa file từ R2
        
        Args:
            file_url: URL đầy đủ của file
        
        Returns:
            True nếu xóa thành công
        """
        try:
            if self.public_url in file_url:
                filename = file_url.replace(f"{self.public_url}/", "")
            else:
                filename = file_url.split(f"{self.bucket_name}/")[-1]
            
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=filename
            )
            
            logger.info(f"Đã xóa file: {filename}")
            return True
            
        except ClientError as e:
            logger.error(f"Lỗi xóa file: {e}")
            return False
    
    def validate_file_type(self, content_type: str, allowed_types: tuple) -> bool:
        """Kiểm tra loại file có hợp lệ không"""
        return any(content_type.startswith(t) for t in allowed_types)
    
    async def get_presigned_url(self, filename: str, expiration: int = 3600) -> Optional[str]:
        """
        Tạo presigned URL để upload trực tiếp từ client
        
        Args:
            filename: Tên file sẽ upload
            expiration: Thời gian hết hạn (giây), mặc định 1 giờ
        
        Returns:
            Presigned URL
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': filename
                },
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            logger.error(f"Lỗi tạo presigned URL: {e}")
            return None


r2_storage = R2StorageService()
