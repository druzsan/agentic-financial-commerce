"""Ed25519 keys and their text form."""

import base64
import hashlib

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def generate_private_key() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.generate()


def derive_demo_key(label: str) -> Ed25519PrivateKey:
    """Derive a stable key from a label, so that demo services agree on keys after restarts.

    For the prototype only. A real key is generated randomly and kept in a hardware module.
    """
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())


def public_key_to_text(key: Ed25519PublicKey) -> str:
    """Encode the 32 raw key bytes as URL-safe base64 without padding."""
    return base64.urlsafe_b64encode(key.public_bytes_raw()).rstrip(b"=").decode()


def public_key_from_text(text: str) -> Ed25519PublicKey:
    padded = text + "=" * (-len(text) % 4)
    return Ed25519PublicKey.from_public_bytes(base64.urlsafe_b64decode(padded))
