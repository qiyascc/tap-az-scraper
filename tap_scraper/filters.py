from __future__ import annotations

import unicodedata
from dataclasses import asdict, dataclass, fields
from typing import Any, Callable, Optional

SORTS = {
    "newest": None,
    "price-asc": "PRICE_ASC",
    "price-desc": "PRICE_DESC",
    "vip": "VIPPED_AT_DESC",
    "random": "RANDOM",
}

KINDS = {"vip": "VIPPED", "premium": "PREMIUM", "bumped": "BUMPED"}

SELLERS = ("private", "shop")

REGION_ALIASES = {
    "baku": "420",
    "baki": "420",
    "ganja": "418",
    "gence": "418",
    "sumqayit": "419",
    "sumgait": "419",
    "mingachevir": "421",
    "mingecevir": "421",
    "nakhchivan": "422",
    "naxcivan": "422",
    "lankaran": "424",
    "lenkeran": "424",
    "gabala": "426",
    "qebele": "426",
    "xirdalan": "450",
    "shirvan": "459",
    "sirvan": "459",
    "sheki": "460",
    "seki": "460",
}

CATEGORY_ALIASES = {
    "real-estate": "606",
    "emlak": "606",
    "electronics": "621",
    "phones": "619",
    "transport": "587",
    "cars": "582",
    "home": "593",
    "services": "656",
    "jobs": "634",
    "animals": "599",
    "kids": "648",
    "personal": "610",
    "hobby": "629",
    "appliances": "590",
    "business": "631",
    "numbers": "639",
    "parts": "583",
}


class FilterError(ValueError):
    pass


def fold(text: str) -> str:
    table = str.maketrans({"ə": "e", "Ə": "e", "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ö": "o", "Ö": "o", "ü": "u", "Ü": "u"})
    text = (text or "").translate(table)
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch)).strip().lower()


@dataclass
class SearchFilter:
    keywords: Optional[str] = None
    category: Optional[str] = None
    region: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    seller: Optional[str] = None
    kind: Optional[str] = None
    user_id: Optional[str] = None
    props: Optional[list[str]] = None
    ranges: Optional[list[str]] = None
    bools: Optional[list[str]] = None
    texts: Optional[list[str]] = None

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "SearchFilter":
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in names and v is not None})

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

    def to_variables(self, resolve_category: Callable[[str], str], resolve_region: Callable[[str], str]) -> dict[str, Any]:
        f: dict[str, Any] = {}
        if self.category:
            f["categoryId"] = resolve_category(self.category)
        if self.region:
            f["regionId"] = resolve_region(self.region)
        if self.price_min is not None or self.price_max is not None:
            f["price"] = {"from": self.price_min, "to": self.price_max}
        if self.seller:
            if self.seller not in SELLERS:
                raise FilterError("seller must be private or shop")
            f["isShop"] = self.seller == "shop"
        if self.user_id:
            f["userLegacyId"] = str(self.user_id)
        options = property_options(self.props, self.ranges, self.bools, self.texts)
        if options:
            f["propertyOptions"] = options
        out: dict[str, Any] = {"filters": f or None}
        if self.keywords:
            out["keywords"] = self.keywords
        if self.kind:
            key = self.kind.lower()
            if key not in KINDS:
                raise FilterError(f"kind must be one of {', '.join(KINDS)}")
            out["adKind"] = KINDS[key]
        return out


def _split(item: str, label: str) -> tuple[str, str]:
    if "=" not in item:
        raise FilterError(f"{label} must look like PROPERTY_ID=VALUE, got '{item}'")
    key, value = item.split("=", 1)
    key = key.strip()
    if not key.isdigit():
        raise FilterError(f"{label} property id must be numeric, got '{key}'")
    return key, value.strip()


def _num(text: str) -> Optional[float]:
    text = text.strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        raise FilterError(f"not a number: '{text}'")


def property_options(props, ranges, bools, texts) -> Optional[dict]:
    collection, rng, boolean, string = [], [], [], []
    for item in props or []:
        key, value = _split(item, "--prop")
        for v in value.split(","):
            if v.strip():
                collection.append({"legacyId": key, "value": v.strip()})
    for item in ranges or []:
        key, value = _split(item, "--range")
        low, _, high = value.partition(":") if ":" in value else (value, "", value)
        rng.append({"legacyId": key, "valueFrom": _num(low), "valueTo": _num(high)})
    for item in bools or []:
        key, value = _split(item, "--bool")
        boolean.append({"legacyId": key, "value": fold(value) in ("1", "true", "yes", "y", "he", "var")})
    for item in texts or []:
        key, value = _split(item, "--text")
        string.append({"legacyId": key, "value": value})
    if not (collection or rng or boolean or string):
        return None
    return {"collection": collection, "range": rng, "boolean": boolean, "string": string}


def resolve_sort(value: Optional[str]) -> Optional[str]:
    key = (value or "newest").lower()
    if key in SORTS:
        return SORTS[key]
    raise FilterError(f"sort must be one of {', '.join(SORTS)}")
