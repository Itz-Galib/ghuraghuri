import os
import uuid
from abc import ABC, abstractmethod

import boto3
from botocore.config import Config
from fastapi import UploadFile

from app.core.config import settings
from app.core.errors import AppError


class StorageProvider(ABC):
    @abstractmethod
    async def upload(self, file: UploadFile, folder: str = "packages") -> str:
        """Uploads a file and returns its persistent storage key."""
        pass

    @abstractmethod
    def get_url(self, key: str) -> str:
        """Returns an accessible URL (direct or presigned GET) for the storage key."""
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Deletes the stored object."""
        pass


class LocalStorageProvider(StorageProvider):
    def __init__(self, upload_dir: str = settings.UPLOAD_DIR):
        self.upload_dir = upload_dir
        os.makedirs(self.upload_dir, exist_ok=True)

    async def upload(self, file: UploadFile, folder: str = "packages") -> str:
        ext = os.path.splitext(file.filename or "")[1].lower()
        if not ext:
            ext = ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        folder_path = os.path.join(self.upload_dir, folder)
        os.makedirs(folder_path, exist_ok=True)

        file_path = os.path.join(folder_path, filename)
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        return f"{folder}/{filename}"

    def get_url(self, key: str) -> str:
        # Served statically by FastAPI app via /uploads
        return f"/uploads/{key}"

    async def delete(self, key: str) -> bool:
        full_path = os.path.join(self.upload_dir, key)
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
        return False


class NeonStorageProvider(StorageProvider):
    def __init__(self) -> None:
        self.bucket = settings.BUCKET_NAME
        self.s3_client = boto3.client(
            "s3",
            endpoint_url=settings.AWS_ENDPOINT_URL_S3,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION or "us-east-1",
            config=Config(signature_version="s3v4"),
        )

    async def upload(self, file: UploadFile, folder: str = "packages") -> str:
        ext = os.path.splitext(file.filename or "")[1].lower()
        if not ext:
            ext = ".jpg"
        key = f"{folder}/{uuid.uuid4().hex}{ext}"
        content = await file.read()

        content_type = file.content_type or "application/octet-stream"
        self.s3_client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType=content_type,
        )
        return key

    def get_url(self, key: str) -> str:
        # Buckets are private by default; generate presigned GET URL
        try:
            url: str = self.s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=3600,  # 1 hour
            )
            return url
        except Exception:
            return f"/uploads/{key}"

    async def delete(self, key: str) -> bool:
        try:
            self.s3_client.delete_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False


def get_storage_provider() -> StorageProvider:
    if settings.STORAGE_PROVIDER == "neon" and settings.AWS_ACCESS_KEY_ID:
        return NeonStorageProvider()
    return LocalStorageProvider()


ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


async def validate_image_upload(file: UploadFile) -> None:
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise AppError(
            code="INVALID_FILE_TYPE",
            message=f"Only JPG, PNG, and WebP images are supported. Received: {file.content_type}",
            status_code=400,
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise AppError(
            code="FILE_TOO_LARGE",
            message="Image file size exceeds the 5MB limit",
            status_code=400,
        )
    await file.seek(0)
