from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from config import DEBUG


class Handshake:
    @staticmethod
    def derive_shared_secret(own_private, peer_public_bytes: bytes, context: bytes = b'BLE chat session') -> bytes:
        try:
            if not peer_public_bytes or len(peer_public_bytes) != 32:
                raise ValueError("Invalid peer public key")

            peer_public = x25519.X25519PublicKey.from_public_bytes(peer_public_bytes)
            shared = own_private.exchange(peer_public)

            session_key = HKDF(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b'handshake_salt',
                info=context
            ).derive(shared)

            if DEBUG:
                print("[HANDSHAKE] сессионный ключ установлен")

            return session_key

        except Exception as e:
            print(f"[HANDSHAKE ERROR] {e}")
            return None
