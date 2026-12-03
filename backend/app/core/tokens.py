import hashlib
import re
import secrets

TOKEN_BYTES = 32
TOKEN_LENGTH = 43

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")


def generate_token() -> str:
    """暗号学的に安全なURL-safeトークンを生成する。"""
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: str) -> str:
    """トークンをSHA-256の16進数ハッシュに変換する。"""
    return hashlib.sha256(
        token.encode("utf-8"),
    ).hexdigest()


def is_valid_token(token: str) -> bool:
    """トークンの長さと文字種を検証する。"""
    return len(token) == TOKEN_LENGTH and TOKEN_PATTERN.fullmatch(token) is not None
