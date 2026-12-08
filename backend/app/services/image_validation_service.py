"""Service kiem tra tinh hop le va chuan hoa anh tai len."""
import io
from pathlib import Path

from PIL import Image, ImageOps

from app.core.config import ALLOWED_IMAGE_EXTS, MAX_UPLOAD_BYTES


class ImageValidationService:
    """Validate kich thuoc, dinh dang file va xoay EXIF ve RGB."""

    @staticmethod
    def validate_and_decode(data: bytes, filename: str) -> Image.Image:
        if not data:
            raise ValueError("File ảnh trống, vui lòng chọn ảnh hợp lệ.")
        if len(data) > MAX_UPLOAD_BYTES:
            raise ValueError("Dung lượng ảnh vượt quá giới hạn 15 MB.")

        ext = Path(filename or "").suffix.lower()
        if ext and ext not in ALLOWED_IMAGE_EXTS:
            raise ValueError(f"Định dạng '{ext}' chưa hỗ trợ. Vui lòng dùng JPG, PNG hoặc WEBP.")

        try:
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                rgb = ImageOps.exif_transpose(im).convert("RGB")
        except Exception as exc:
            raise ValueError(f"Không thể đọc file ảnh (ảnh hỏng hoặc sai định dạng): {exc}") from exc

        if min(rgb.size) < 16:
            raise ValueError("Kích thước ảnh quá nhỏ (< 16px).")
        return rgb
