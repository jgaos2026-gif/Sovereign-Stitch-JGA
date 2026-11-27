import unittest
from stitch_crypto import AuthenticationFailed, InvalidEnvelope, PayloadContext, decrypt_text, encrypt_text, opaque_dedupe_id

KEY = bytes(range(32))
CTX = PayloadContext("brick-17", "file-9", "text/plain", "4")

class StitchCryptoTests(unittest.TestCase):
    def test_round_trip_unicode(self):
        value = "AVA memory: compassion, decency, love 🔐"
        self.assertEqual(decrypt_text(encrypt_text(value, key=KEY, context=CTX), key=KEY, context=CTX), value)
    def test_fresh_nonce_randomizes_ciphertext(self):
        a = encrypt_text("same", key=KEY, context=CTX)
        b = encrypt_text("same", key=KEY, context=CTX)
        self.assertNotEqual(a, b)
        self.assertEqual(decrypt_text(a, key=KEY, context=CTX), "same")
    def test_tamper_rejected(self):
        value = bytearray(encrypt_text("fixture", key=KEY, context=CTX)); value[-1] ^= 1
        with self.assertRaises(AuthenticationFailed): decrypt_text(bytes(value), key=KEY, context=CTX)
    def test_wrong_key_rejected(self):
        with self.assertRaises(AuthenticationFailed):
            decrypt_text(encrypt_text("fixture", key=KEY, context=CTX), key=b"X"*32, context=CTX)
    def test_context_substitution_rejected(self):
        value = encrypt_text("fixture", key=KEY, context=CTX)
        with self.assertRaises(AuthenticationFailed):
            decrypt_text(value, key=KEY, context=PayloadContext("other", "file-9", "text/plain", "4"))
    def test_truncation_rejected(self):
        with self.assertRaises(InvalidEnvelope): decrypt_text(b"JGST", key=KEY, context=CTX)
    def test_unknown_version_rejected(self):
        value = bytearray(encrypt_text("fixture", key=KEY, context=CTX)); value[4] = 99
        with self.assertRaises(InvalidEnvelope): decrypt_text(bytes(value), key=KEY, context=CTX)
    def test_dedupe_is_keyed_and_scoped(self):
        a = opaque_dedupe_id(b"same", index_key=b"A"*32, namespace="tenant-a")
        self.assertNotEqual(a, opaque_dedupe_id(b"same", index_key=b"A"*32, namespace="tenant-b"))
        self.assertNotEqual(a, opaque_dedupe_id(b"same", index_key=b"B"*32, namespace="tenant-a"))

if __name__ == "__main__": unittest.main()
