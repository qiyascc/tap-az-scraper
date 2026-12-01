import pytest

from tap_scraper.parser import extract_id, flatten_categories, gid, is_masked, legacy_of, normalize_phone, parse_ad


@pytest.mark.parametrize(
    "value,expected",
    [
        ("https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617", "47553617"),
        ("https://tap.az/elanlar/elektronika/telefonlar/49324716?utm=x", "49324716"),
        ("tap.az/ru/elanlar/neqliyyat/avtomobiller/123456", "123456"),
        ("47553617", "47553617"),
        (gid("Ad", 47553617), "47553617"),
        ("https://tap.az/elanlar/dasinmaz-emlak", None),
        ("", None),
        (None, None),
    ],
)
def test_extract_id(value, expected):
    assert extract_id(value) == expected


def test_gid_roundtrip():
    assert gid("Category", 606) == "Z2lkOi8vdGFwL0NhdGVnb3J5LzYwNg"
    assert legacy_of(gid("Region", 420)) == "420"
    assert legacy_of("not base64!") is None


def test_parse_private_ad(ad):
    x = parse_ad(ad)
    assert x.id == "47553617"
    assert x.url == "https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617"
    assert x.description == "Satılır təmirli mənzil"
    assert x.price == 550000.0 and x.currency == "AZN"
    assert x.category == "Mənzillər" and x.category_id == "635" and x.parent_category == "Daşınmaz əmlak"
    assert x.properties == {"Elan növü": "Satılır", "Otaq sayı": "4"}
    assert x.property_list[1].id == "736"
    assert x.seller_type == "private" and x.seller_name == "Hüseyn" and x.shop is None
    assert x.phones == []
    assert x.is_vip and not x.is_premium
    assert x.views == 302
    assert x.images == ["https://tap.azstatic.com/a.jpg", "https://tap.azstatic.com/b.jpg"]


def test_parse_shop_ad(ad, shop):
    ad["shop"] = shop
    ad["price"] = None
    x = parse_ad(ad)
    assert x.seller_type == "shop"
    assert x.seller_name == "Sumqayıt House"
    assert x.shop.url == "https://tap.az/shops/sumqayit_house"
    assert x.shop.phones == ["+994 70 287 53 14"]
    assert x.price is None and x.currency is None


def test_parse_invalid():
    assert parse_ad(None) is None
    assert parse_ad({}) is None


@pytest.mark.parametrize(
    "raw,expected",
    [("(055) 222-82-27", "+994 55 222 82 27"), ("+994552228227", "+994 55 222 82 27"), ("12", "12")],
)
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


def test_is_masked():
    assert is_masked("+994 •••")
    assert is_masked("(099) 341-20-●●")
    assert not is_masked("(055) 222-82-27")


def test_flatten_categories():
    tree = [{"legacyResourceId": 606, "name": "Daşınmaz əmlak", "slug": "dasinmaz-emlak", "path": "elanlar/dasinmaz-emlak", "count": 5,
             "children": [{"legacyResourceId": 635, "name": "Mənzillər", "slug": "menziller", "path": "elanlar/dasinmaz-emlak/menziller", "count": 3}]}]
    flat = flatten_categories(tree)
    assert [c["id"] for c in flat] == ["606", "635"]
    assert flat[1]["parent"] == "Daşınmaz əmlak" and flat[1]["depth"] == 1


def test_extract_shop():
    from tap_scraper.parser import extract_shop
    assert extract_shop("https://tap.az/shops/mebel_evimiz") == "mebel_evimiz"
    assert extract_shop("https://tap.az/ru/shops/mebel_evimiz?page=2") == "mebel_evimiz"
    assert extract_shop("mebel_evimiz") == "mebel_evimiz"
    assert extract_shop("https://tap.az/elanlar/x/1") is None
