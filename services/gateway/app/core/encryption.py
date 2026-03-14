"""
F-02: Fernet-based at-rest encryption for sensitive OAuth tokens.

Usage:
  token_store = TokenEncryption(settings.ENCRYPTION_KEY)
  encrypted = token_store.encrypt("raw_refresh_token")
  decrypted = token_store.decrypt(encrypted)

Key generation (run once in production setup):
  from cryptography.fernet import Fernet
  print(Fernet.generate_key().decode())
"""
from cryptography.fernet import Fernet, InvalidToken
from app.core.config import settings


class TokenEncryption:
    def __init__(self, key: str):
        if not key:
            raise RuntimeError(
                "ENCRYPTION_KEY is not set. "
                "Generate one with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        self._fernet = Fernet(key.encode() if isinstance(key, str) else key)

    def encrypt(self, plaintext: str) -> str:
        """Encrypts the plaintext token and returns a URL-safe base64 encoded ciphertext."""
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypts the ciphertext and returns the original plaintext token."""
        try:
            return self._fernet.decrypt(ciphertext.encode()).decode()
        except InvalidToken as exc:
            raise ValueError("Failed to decrypt token — key may have changed.") from exc


# Module-level singleton — initialized lazily to avoid startup crash if key not set during testing
_encryptor: TokenEncryption | None = None


def get_encryptor() -> TokenEncryption:
    """Returns the singleton encryptor, initializing on first call."""
    global _encryptor
    if _encryptor is None:
        _encryptor = TokenEncryption(settings.ENCRYPTION_KEY)
    return _encryptor
