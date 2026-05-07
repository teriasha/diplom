from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from typing import Optional
import os


class AEAD:
    NONCE_SIZE = 12

    @staticmethod
    def encrypt(key: bytes, plaintext: bytes, aad: bytes = None) -> bytes:
        if not isinstance(plaintext, bytes):
            raise TypeError("plaintext must be bytes")

        nonce = os.urandom(AEAD.NONCE_SIZE)
        aead = ChaCha20Poly1305(key)

        ciphertext = aead.encrypt(nonce, plaintext, associated_data=aad)

        # формат: [nonce | ciphertext]
        return nonce + ciphertext

    @staticmethod
    def decrypt(key: bytes, data: bytes, aad: bytes = None) -> Optional[bytes]:
        if not data or len(data) < AEAD.NONCE_SIZE:
            print("[DECRYPT ERROR] data too short")
            return None

        nonce = data[:AEAD.NONCE_SIZE]
        ciphertext = data[AEAD.NONCE_SIZE:]

        aead = ChaCha20Poly1305(key)

        try:
            return aead.decrypt(nonce, ciphertext, associated_data=aad)
        except Exception:
            print("[DECRYPT ERROR] invalid key or corrupted packet")
            return None