from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class Property:
    id: Optional[str]
    name: str
    value: str
    type: str = ""


@dataclass
class Shop:
    id: Optional[str]
    name: str
    slug: str = ""
    url: str = ""
    address: str = ""
    phones: list[str] = field(default_factory=list)


@dataclass
class Ad:
    id: str
    url: str
    title: str = ""
    description: str = ""
    price: Optional[float] = None
    currency: Optional[str] = None
    region: str = ""
    category: str = ""
    category_id: Optional[str] = None
    category_path: str = ""
    parent_category: str = ""
    properties: dict[str, str] = field(default_factory=dict)
    property_list: list[Property] = field(default_factory=list)
    seller_name: str = ""
    seller_type: str = "private"
    contact_type: str = ""
    user_id: Optional[str] = None
    shop: Optional[Shop] = None
    phones: list[str] = field(default_factory=list)
    views: Optional[int] = None
    status: str = ""
    kinds: list[str] = field(default_factory=list)
    is_vip: bool = False
    is_premium: bool = False
    updated_at: Optional[str] = None
    expires_at: Optional[str] = None
    vipped_until: Optional[str] = None
    images: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
