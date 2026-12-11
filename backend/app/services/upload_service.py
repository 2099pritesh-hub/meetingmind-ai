import os
import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from app.core.config import settings

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a"}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB


class UploadService:
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def validate_file(self, file: UploadFile) -> None:
        if not file.filename:
            raise ValueError("No filename provided")

        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")

    async def save_file(self, file: UploadFile) -> tuple[str, str]:
        self.validate_file(file)

        ext = Path(file.filename).suffix.lower()
        unique_name = f"{uuid.uuid4()}{ext}"
        file_path = self.upload_dir / unique_name

        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise ValueError("File too large. Maximum size is 100MB")

        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)

        return unique_name, str(file_path)

    def delete_file(self, file_path: str) -> None:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)


upload_service = UploadService()
