"""Authenticated encryption envelope for Stitch text payloads.

JGST v1 is an additive payload envelope. It does not rewrite JGS2/JGS3/JGS4
containers or their manifests. Integrators must explicitly wrap/unwrap the
payload at the storage boundary after key custody is configured.

Key bytes are supplied by a key-management adapter. This module never writes
keys to disk, logs them, or derives them from passwords.
"""
from __future__ import annotations
import hashlib, hmac, os, struct
from dataclasses import dataclass
try:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except ImportError as exc:
    raise RuntimeError("JGST requires cryptography from the reviewed deployment dependency set") from exc

MAGIC = b"JGST"
VERSION = 1
NONCE_BYTES = 12
TAG_BYTES = 16
HEADER = struct.Struct(">4sB12s")
MAX_PAYLOAD_BYTES = 64 * 1024 * 1024

class StitchCryptoError(Exception): pass
class InvalidEnvelope(StitchCryptoError): pass
class AuthenticationFailed(StitchCryptoError): pass
class InvalidKey(StitchCryptoError): pass

@dataclass(frozen=True)
class PayloadContext:
    brick_id: str
    file_id: str
    content_type: str
    schema_version: str = "1"

    def encode_aad(self) -> bytes:
        values = (self.brick_id, self.file_id, self.content_type, self.schema_version)
        if any(not isinstance(v, str) or not v or len(v.encode("utf-8")) > 1024 for v in values):
            raise ValueError("invalid payload context")
        out = bytearray(b"JGST-AAD\x01")
        for value in values:
            raw = value.encode("utf-8")
            out.extend(struct.pack(">I", len(raw)))
            out.extend(raw)
        return bytes(out)

def _validate_key(key: bytes) -> None:
    if not isinstance(key, bytes) or len(key) != 32:
        raise InvalidKey("JGST v1 requires exactly 32 bytes of AES-256 key material")

def encrypt_text(plaintext: str, *, key: bytes, context: PayloadContext) -> bytes:
    _validate_key(key)
    if not isinstance(plaintext, str): raise TypeError("plaintext must be str")
    raw = plaintext.encode("utf-8", errors="strict")
    if len(raw) > MAX_PAYLOAD_BYTES: raise ValueError("payload exceeds JGST v1 size limit")
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, raw, context.encode_aad())
    return HEADER.pack(MAGIC, VERSION, nonce) + ciphertext

def decrypt_text(envelope: bytes, *, key: bytes, context: PayloadContext) -> str:
    _validate_key(key)
    if not isinstance(envelope, bytes) or len(envelope) < HEADER.size + TAG_BYTES:
        raise InvalidEnvelope("truncated JGST envelope")
    if len(envelope) > HEADER.size + MAX_PAYLOAD_BYTES + TAG_BYTES:
        raise InvalidEnvelope("JGST envelope exceeds size limit")
    magic, version, nonce = HEADER.unpack(envelope[:HEADER.size])
    if magic != MAGIC or version != VERSION: raise InvalidEnvelope("unsupported JGST envelope")
    try:
        plaintext = AESGCM(key).decrypt(nonce, envelope[HEADER.size:], context.encode_aad())
    except InvalidTag as exc:
        raise AuthenticationFailed("payload authentication failed; quarantine required") from exc
    try: return plaintext.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc: raise InvalidEnvelope("authenticated payload is not UTF-8") from exc

def opaque_dedupe_id(plaintext: bytes, *, index_key: bytes, namespace: str) -> str:
    """Keyed, scoped equality index. Equality within a namespace is still leaked."""
    if not isinstance(plaintext, bytes): raise TypeError("plaintext must be bytes")
    if not isinstance(index_key, bytes) or len(index_key) != 32:
        raise InvalidKey("dedupe index key must be exactly 32 bytes")
    if not isinstance(namespace, str) or not namespace: raise ValueError("namespace is required")
    message = b"JGST-DEDUPE\x01" + namespace.encode("utf-8") + b"\x00" + plaintext
    return hmac.new(index_key, message, hashlib.sha256).hexdigest()
