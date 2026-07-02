"""
Fernet symmetric encryption for database passwords stored in qb_databases.
The key lives in FERNET_KEY in .env — never in source code.
"""
from cryptography.fernet import Fernet
from config import Config

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        if not Config.FERNET_KEY:
            raise RuntimeError("FERNET_KEY is not set in .env")
        _fernet = Fernet(Config.FERNET_KEY.encode())
    return _fernet


def encrypt_password(plain: str) -> str:
    return _get_fernet().encrypt(plain.encode()).decode()


def decrypt_password(encrypted: str) -> str:
    return _get_fernet().decrypt(encrypted.encode()).decode()
