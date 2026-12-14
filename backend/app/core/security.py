import io
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import bcrypt
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)
bearer_scheme = HTTPBearer(auto_error=False)

# In-memory brute-force protection tracker: key -> list of failed unix timestamps
_failed_logins: dict[str, list[float]] = defaultdict(list)


def hash_password(plain_password: str) -> str:
    return ph.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    if password_hash.startswith("$argon2"):
        try:
            return ph.verify(password_hash, plain_password)
        except (VerifyMismatchError, Exception):
            return False
    if password_hash.startswith("$2"):
        try:
            return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
        except Exception:
            return False
    return False


def check_login_rate_limit(identifier: str) -> None:
    now = time.time()
    window_start = now - settings.LOGIN_WINDOW_SECONDS
    attempts = [ts for ts in _failed_logins[identifier] if ts >= window_start]
    _failed_logins[identifier] = attempts
    if len(attempts) >= settings.LOGIN_MAX_ATTEMPTS:
        retry_in = int(settings.LOGIN_WINDOW_SECONDS - (now - attempts[0]))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {max(retry_in, 10)} giây.",
        )


def record_failed_login(identifier: str) -> None:
    _failed_logins[identifier].append(time.time())


def clear_failed_login(identifier: str) -> None:
    _failed_logins.pop(identifier, None)


def create_access_token(user_id: int, username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Phiên đăng nhập đã hết hạn.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Mã xác thực không hợp lệ.")


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from app.models.entities import User

    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except Exception:
        return None
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        return None
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from app.models.entities import User

    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Vui lòng đăng nhập để tiếp tục.")
    payload = decode_access_token(credentials.credentials)
    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Không tìm thấy tài khoản.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đang bị tạm khóa.")
    return user


def require_teacher(current_user=Depends(get_current_user)):
    if current_user.role not in ("teacher", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chức năng này chỉ dành cho giáo viên quản trị.",
        )
    return current_user


def round_public_coordinates(lat: Optional[float], lng: Optional[float]) -> tuple[Optional[float], Optional[float]]:
    """Round public student GPS coordinates (~300m grid) to protect student home privacy."""
    if lat is None or lng is None:
        return None, None
    return round(float(lat), 3), round(float(lng), 3)


def sanitize_and_save_image(raw_bytes: bytes, dest_path: Path, max_dim: int = 1920) -> None:
    """
    Validates image format, auto-orients, strips ALL EXIF/GPS metadata for student privacy,
    and writes a clean image file to disk.
    """
    if len(raw_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Dung lượng tệp vượt quá giới hạn cho phép (25MB).")
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img)
    except Exception:
        raise HTTPException(status_code=400, detail="Định dạng hình ảnh không hợp lệ.")

    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")

    w, h = img.size
    if max(w, h) > max_dim:
        scale = max_dim / float(max(w, h))
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)

    # Re-creating image from raw pixel bytes strips ALL EXIF/GPS/camera serial metadata fast & cleanly
    clean = Image.frombytes(img.mode, img.size, img.tobytes())
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    ext = dest_path.suffix.lower()
    if ext == ".png":
        clean.save(dest_path, format="PNG", optimize=True)
    else:
        if clean.mode == "RGBA":
            clean = clean.convert("RGB")
        clean.save(dest_path, format="JPEG", quality=90, optimize=True)
