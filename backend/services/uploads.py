import os, uuid
from fastapi import HTTPException, UploadFile
from utils import config

MAX_BYTES = 5 * 1024 * 1024

def _ext(b: bytes):
    if b[:3] == b"\xff\xd8\xff": return "jpg"
    if b[:8] == b"\x89PNG\r\n\x1a\n": return "png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "webp"

def save_image(file: UploadFile) -> str:
    """Validates by file signature (not client-supplied type), then stores on Cloudinary or locally."""
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Image must be 5 MB or smaller")
    ext = _ext(data)
    if not ext:
        raise HTTPException(400, "Only JPEG, PNG or WEBP images are allowed")
    if os.getenv("CLOUDINARY_URL"):
        import cloudinary.uploader
        return cloudinary.uploader.upload(data, folder="flexstep", resource_type="image")["secure_url"]
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    with open(os.path.join(config.UPLOAD_DIR, name), "wb") as f:
        f.write(data)
    return f"/uploads/{name}"
