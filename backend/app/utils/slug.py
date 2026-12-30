import re
import secrets


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.strip().lower())
    return cleaned.strip("-")


def build_unique_slug(*parts: str, with_suffix: bool = True) -> str:
    base = slugify(" ".join(p for p in parts if p))[:180].strip("-") or "listing"
    if not with_suffix:
        return base
    return f"{base}-{secrets.token_hex(3)}"
