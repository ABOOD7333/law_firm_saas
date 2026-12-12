"""Idempotently migrate existing payment provider credentials at rest.

Default mode is a read-only dry run. Applying changes requires both --apply and
--confirm-write. Run against a verified backup and with the configured field
encryption key before deploying application code that requires encrypted secrets.
"""
from __future__ import annotations

import argparse
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from core.payment_hub.adapters import hash_provider_api_key
from core.security_center.crypto_fields import PREFIX, decrypt_field, encrypt_field
from database.database import SessionLocal


API_KEY_HASH_PREFIX = "sha256$"


def migrate_provider_credentials(db: Session, *, apply: bool = False) -> dict[str, int]:
    """Hash legacy API keys and encrypt HMAC secrets, preserving credential values."""
    rows = db.execute(
        text("SELECT id, api_key, api_secret FROM payment_providers ORDER BY id")
    ).mappings().all()

    keys_to_hash = 0
    secrets_to_encrypt = 0
    updates: list[dict[str, Any]] = []

    for row in rows:
        api_key = str(row["api_key"] or "")
        api_secret = str(row["api_secret"] or "")
        new_key = api_key
        new_secret = api_secret

        if api_key and not api_key.startswith(API_KEY_HASH_PREFIX):
            new_key = hash_provider_api_key(api_key)
            keys_to_hash += 1

        if api_secret.startswith(PREFIX):
            # Verify the configured encryption key can decrypt existing values.
            decrypt_field(api_secret)
        elif api_secret:
            secrets_to_encrypt += 1
            if apply:
                new_secret = encrypt_field(api_secret) or ""
            else:
                # Validate key configuration in dry-run without writing anything.
                encrypt_field("payment-provider-migration-preflight")

        if apply and (new_key != api_key or new_secret != api_secret):
            updates.append({"id": row["id"], "api_key": new_key, "api_secret": new_secret})

    if apply:
        for item in updates:
            db.execute(
                text(
                    "UPDATE payment_providers "
                    "SET api_key = :api_key, api_secret = :api_secret WHERE id = :id"
                ),
                item,
            )

    return {
        "providers_scanned": len(rows),
        "api_keys_to_hash": keys_to_hash,
        "api_secrets_to_encrypt": secrets_to_encrypt,
        "rows_updated": len(updates),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the migration in a single database transaction.",
    )
    parser.add_argument(
        "--confirm-write",
        action="store_true",
        help="Required together with --apply to prevent accidental writes.",
    )
    args = parser.parse_args()

    if args.apply != args.confirm_write:
        parser.error("pass both --apply and --confirm-write to write; otherwise this is a dry run")

    db = SessionLocal()
    try:
        result = migrate_provider_credentials(db, apply=args.apply)
        if args.apply:
            db.commit()
        else:
            db.rollback()
        mode = "applied" if args.apply else "dry-run"
        print(f"Credential migration {mode}: {result}")
        return 0
    except Exception:
        db.rollback()
        print("Credential migration failed; transaction rolled back. Check key configuration and database schema.")
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
