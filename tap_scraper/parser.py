from __future__ import annotations

import base64
import re
from typing import Any, Optional

from .models import Ad, Property, Shop

BASE_URL = "https://tap.az"
GID_PREFIX = "Z2lkOi8v"

_WS = re.compile(r"\s+")


def gid(kind: str, legacy_id: Any) -> str:
    return base64.b64encode(f"gid://tap/{kind}/{legacy_id}".encode()).decode().rstrip("=")


def legacy_of(global_id: str) -> Optional[str]:
    raw = str(global_id or "")
    try:
        text = base64.b64decode(raw + "=" * (-len(raw) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    m = re.match(r"gid://tap/\w+/(\d+)$", text)
    return m.group(1) if m else None


_SHOP_PATTERNS = (
    re.compile(r"tap\.az/(?:[a-z]{2}/)?shops/([A-Za-z0-9_.-]+)"),
    re.compile(r"^/?shops/([A-Za-z0-9_.-]+)"),
    re.compile(r"^\s*([A-Za-z0-9_.-]+)\s*/?\s*$"),
)


def extract_shop(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    for pattern in _SHOP_PATTERNS:
        m = pattern.search(text)
        if m:
            return m.group(1)
    return None


def extract_id(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    if not text:
        return None
    if text.startswith(GID_PREFIX):
        return legacy_of(text)
    if text.isdigit():
        return text
    m = re.search(r"tap\.az/(?:[a-z]{2}/)?elanlar/[^?#]*?/(\d+)(?:[/?#]|$)", text)
    if m:
        return m.group(1)
    m = re.search(r"/(\d{5,})(?:[/?#]|$)", text)
    return m.group(1) if m else None


def ad_url(ad_id: str) -> str:
    return f"{BASE_URL}/elanlar/{ad_id}"


def clean(value: Any) -> str:
    if value is None:
        return ""
    return _WS.sub(" ", str(value).replace("\xa0", " ")).strip()


def to_float(value: Any) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    m = re.search(r"\d+", str(value))
    return int(m.group(0)) if m else None


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("994") and len(digits) == 12:
        digits = digits[3:]
    elif digits.startswith("0") and len(digits) == 10:
        digits = digits[1:]
    if len(digits) == 9:
        return f"+994 {digits[:2]} {digits[2:5]} {digits[5:7]} {digits[7:]}"
    return clean(raw)


def is_masked(phone: str) -> bool:
    return any(ch in phone for ch in "•●*") or len(re.sub(r"\D", "", phone)) < 9


def parse_shop(shop: Optional[dict]) -> Optional[Shop]:
    if not shop:
        return None
    slug = clean(shop.get("slug"))
    return Shop(
        id=str(shop["legacyId"]) if shop.get("legacyId") else None,
        name=clean(shop.get("name")),
        slug=slug,
        url=f"{BASE_URL}/shops/{slug}" if slug else "",
        address=clean(shop.get("address")),
        phones=[normalize_phone(str(p)) for p in shop.get("phones") or [] if p],
    )


def parse_ad(node: dict) -> Optional[Ad]:
    if not isinstance(node, dict) or not node.get("legacyResourceId"):
        return None
    aid = str(node["legacyResourceId"])
    path = node.get("path")
    ad = Ad(id=aid, url=BASE_URL + path if path else ad_url(aid))
    ad.title = clean(node.get("title"))
    ad.description = clean(node.get("body"))
    price = to_float(node.get("price"))
    if price:
        ad.price = price
        ad.currency = "AZN"
    ad.region = clean(node.get("region"))

    category = node.get("category") or {}
    ad.category = clean(category.get("name"))
    ad.category_id = str(category["legacyResourceId"]) if category.get("legacyResourceId") else None
    ad.category_path = clean(category.get("path"))
    ad.parent_category = clean((category.get("parent") or {}).get("name"))

    for p in node.get("azProperties") or []:
        name = clean((p or {}).get("name"))
        value = clean((p or {}).get("value"))
        if not name:
            continue
        ad.properties[name] = value
        ad.property_list.append(
            Property(id=str(p["legacyResourceId"]) if p.get("legacyResourceId") else None, name=name, value=value, type=clean(p.get("type")))
        )

    ad.shop = parse_shop(node.get("shop"))
    contact = node.get("contact") or {}
    ad.seller_type = "shop" if ad.shop else "private"
    ad.seller_name = (ad.shop.name if ad.shop else "") or clean(contact.get("name"))
    ad.contact_type = clean(contact.get("type"))
    user = node.get("user") or {}
    ad.user_id = str(user["legacyId"]) if user.get("legacyId") else None
    shown = [clean(str(p)) for p in contact.get("phones") or [] if p]
    ad.phones = [normalize_phone(p) for p in shown if not is_masked(p)]

    ad.views = to_int(node.get("hits"))
    ad.status = clean(node.get("status"))
    ad.kinds = [clean(k) for k in node.get("kinds") or []]
    ad.is_vip = "VIPPED" in ad.kinds
    ad.is_premium = "PREMIUM" in ad.kinds
    ad.updated_at = node.get("updatedAt") or None
    ad.expires_at = node.get("expiresAt") or None
    ad.vipped_until = node.get("vippedUntil") or None
    seen: list[str] = []
    for photo in node.get("photos") or []:
        url = (photo or {}).get("url")
        if url and url not in seen:
            seen.append(url)
    ad.images = seen
    return ad


def flatten_categories(nodes: list[dict], parent: str = "", depth: int = 0) -> list[dict]:
    out = []
    for c in nodes or []:
        out.append({
            "id": str(c.get("legacyResourceId")),
            "name": clean(c.get("name")),
            "slug": clean(c.get("slug")),
            "path": clean(c.get("path")),
            "parent": parent,
            "depth": depth,
            "count": c.get("count"),
        })
        out += flatten_categories(c.get("children") or [], clean(c.get("name")), depth + 1)
    return out
