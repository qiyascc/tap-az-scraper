import copy

import pytest

AD = {
    "legacyResourceId": 47553617,
    "title": "4-otaqlı yeni tikili, Ağ şəhər, 121 m²",
    "body": "Satılır   təmirli\n\nmənzil",
    "price": 550000.0,
    "path": "/elanlar/dasinmaz-emlak/menziller/47553617",
    "region": "Bakı",
    "updatedAt": "2026-11-28T16:08:18+04:00",
    "expiresAt": None,
    "vippedUntil": None,
    "hits": 302,
    "status": "APPROVED",
    "kinds": ["VIPPED", "BUMPED"],
    "category": {"legacyResourceId": "635", "name": "Mənzillər", "slug": "menziller", "path": "elanlar/dasinmaz-emlak/menziller", "parent": {"name": "Daşınmaz əmlak"}},
    "photos": [{"url": "https://tap.azstatic.com/a.jpg"}, {"url": "https://tap.azstatic.com/a.jpg"}, {"url": None}, {"url": "https://tap.azstatic.com/b.jpg"}],
    "azProperties": [
        {"legacyResourceId": "740", "name": "Elan növü ", "value": "Satılır", "type": "CollectionProperty"},
        {"legacyResourceId": "736", "name": "Otaq sayı", "value": "4", "type": "RangeProperty"},
    ],
    "contact": {"name": "Hüseyn", "type": "CALLS_AND_MESSAGES", "phones": ["+994 •••"]},
    "shop": None,
    "user": {"legacyId": "15678669"},
}

SHOP = {"legacyId": "3124", "name": "Sumqayıt House", "slug": "sumqayit_house", "phones": ["(070) 287-53-14"], "address": "Sumqayıt"}


@pytest.fixture
def ad():
    return copy.deepcopy(AD)


@pytest.fixture
def shop():
    return copy.deepcopy(SHOP)
