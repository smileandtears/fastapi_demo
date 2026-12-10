import hmac
import time
from hashlib import sha256

from .config import SECRET_KEY


def hash_password(password: str) -> str:
    """对密码做 SHA-256 哈希，避免明文存储"""
    return sha256(password.encode("utf-8")).hexdigest()


def sign_cookie(username: str, max_age: int) -> str:
    """生成带过期时间的签名会话值：用户名.过期时间戳.签名"""
    expiry = int(time.time()) + max_age
    data = f"{username}.{expiry}"
    sig = hmac.new(SECRET_KEY, data.encode("utf-8"), sha256).hexdigest()
    return f"{data}.{sig}"


def verify_cookie(value: str | None) -> str | None:
    """校验会话签名与过期时间，通过则返回用户名，否则返回 None"""
    if not value:
        return None
    try:
        username, expiry_str, sig = value.rsplit(".", 2)
    except ValueError:
        return None

    data = f"{username}.{expiry_str}"
    expected = hmac.new(SECRET_KEY, data.encode("utf-8"), sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None

    try:
        expiry = int(expiry_str)
    except ValueError:
        return None
    if time.time() > expiry:
        return None
    return username
