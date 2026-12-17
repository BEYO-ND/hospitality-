# ADR 0007 - Pluggable encryption and password-hashing methods

**Status:** Accepted

## Context
The owner defines the encryption method and will add it manually later. Existing data must keep working when a new method appears, and a future model may count how often each method is used (for example, a decrypt counter on the method model).

## Decision
- **Encryption envelopes are self-describing:** stored data is `enc:v1:<method>:<base64 payload>`. Decryption always dispatches on the method recorded in the envelope, never on the currently configured method.
- **The active method for new data** is `HOSPITALITY_ENCRYPTION_METHOD` (default `none`, which stores the payload unchanged - matching today's behaviour of no data encryption in the application).
- **Methods are registered at startup** (`app.security.encryption.register`). A method is any object with `name`, `encrypt(bytes) -> bytes` and `decrypt(bytes) -> bytes`. `unregister` and `registered_methods` support tests and tooling.
- **Password hashing follows the same pattern** (`app.security.passwords`): the stored value begins with the scheme name (`scrypt$...`), verification dispatches on it, and `HOSPITALITY_PASSWORD_HASH_METHOD` selects the hasher for new passwords. `app.services.auth` re-exports `hash_password`/`verify_password` for existing callers.
- **Usage counting hook:** `set_decrypt_observer(callback)` is called with the method name on every decrypt, so the owner's method-usage model can be wired in without changing crypto code.

## Consequences
- Adding a method never invalidates old ciphertext or old password hashes.
- An unknown method name fails with `UnknownMethod` rather than silently returning plaintext.
- The `none` default is not encryption; it must be replaced by a real registered method in production, and the key material must come from the secrets manager (ADR 0005-adjacent, G07).
