import hmac
from hashlib import sha256

from .config import SECRET_KEY


def hash_password(password: str) -> str:
    """对密码做 SHA-256 哈希，避免明文存储"""
    return sha256(password.encode("utf-8")).hexdigest()


def sign_cookie(username: str) -> str:
    """生成签名后的会话值：用户名.签名"""
    sig = hmac.new(SECRET_KEY, username.encode("utf-8"), sha256).hexdigest()
    return f"{username}.{sig}"


def verify_cookie(value: str | None) -> str | None:
    """校验会话签名，通过则返回用户名，否则返回 None"""
    if not value:
        return None
    try:
        username, sig = value.rsplit(".", 1)
    except ValueError:
        return None
    expected = hmac.new(SECRET_KEY, username.encode("utf-8"), sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None
    return username
