# JGST v1 encrypted text payload envelope

JGST v1 is an additive authenticated-encryption envelope for Stitch text
payloads. It does not replace or rewrite JGS2/JGS3/JGS4 containers, manifests,
Merkle records, ledgers, checkpoints, or recovery formats. Existing files
remain readable by existing code. Encryption is opt-in until every relevant
reader/writer adapter is integrated and migration tests pass.

## Cryptographic construction
- AES-256-GCM authenticated encryption.
- Fresh 96-bit random nonce for every encryption.
- 128-bit authentication tag.
- Versioned binary header: magic JGST, version byte, nonce, ciphertext+tag.
- Associated authenticated data binds brick ID, file ID, content type, and
  schema version.
- Wrong key, context substitution, or bit changes fail authentication.
- No plaintext fallback is permitted after authentication failure.

## Key custody
The caller supplies a 32-byte key from a KMS/HSM or owner-controlled key
broker. This module does not persist keys or derive them from passwords.
Use distinct keys for encryption and optional dedupe indexing. Keys must be
versioned and rotated by an authorized key-management service. Rotation must
create a candidate generation, decrypt/re-encrypt, verify it, and atomically
switch the manifest pointer. Retain old keys only for an approved recovery
window.

## Deduplication
Randomized encryption intentionally makes equal plaintext produce different
ciphertext. Optional opaque dedupe uses HMAC with a separate random 256-bit
index key and tenant/brick namespace. This still reveals equality within that
namespace. Do not use unkeyed plaintext hashes for sensitive low-entropy text.
Never deduplicate across security domains without owner approval.

## Required integration sequence
1. Preserve existing Stitch/JGS manifest and version contracts.
2. Obtain key through the authorized key broker. Never store keys in a
   Stitch file, manifest, source tree, environment example, or logs.
3. Encrypt before persistence; record envelope version, key ID, ciphertext
   digest, and AAD context identifiers in the authenticated manifest.
4. Verify ciphertext digest and manifest lineage before decryption.
5. Decrypt only after authorization. Authentication failure means quarantine.
6. Write candidate/checkpoint, fsync, atomically replace, and reverify.
7. Mark legacy plaintext explicitly as LEGACY_UNENCRYPTED. Never claim it is
   encrypted. A later policy can refuse plaintext.

## Not yet implemented or proven
- KMS/HSM integration, provisioning, escrow, recovery, rotation, revocation.
- Existing Stitch writer/reader integration and bulk migration.
- Ciphertext persistence, manifest changes, key lifecycle audit wiring.
- Power-loss, filesystem, multi-process, and cross-device recovery tests.
- Independent SB712 witness attestation of key/manifest transitions.
- Production deployment validation or military certification.

This is a cryptographic building block, not a complete secure storage system.
Do not use it for classified/CUI data until the required authority, approved
cryptographic module, key-management environment, and system authorization
are established.
