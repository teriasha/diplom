from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519
from config import DEBUG


class KeyPair:
    def __init__(self):
        self.private_key = x25519.X25519PrivateKey.generate()
        self.public_key = self.private_key.public_key()

        if DEBUG:
            print("[KEYGEN] новая ключевая пара создана")

    def public_bytes(self) -> bytes:
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )

    @staticmethod
    def public_from_bytes(data: bytes):
        if not data or len(data) != 32:
            raise ValueError("Invalid public key bytes")
        return x25519.X25519PublicKey.from_public_bytes(data)
