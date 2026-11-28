import pytest

from tap_scraper.filters import FilterError, SearchFilter, fold, property_options, resolve_sort


def ident(x):
    return f"ID:{x}"


def test_empty():
    assert SearchFilter().to_variables(ident, ident) == {"filters": None}


def test_full():
    f = SearchFilter(
        keywords="iphone", category="phones", region="baku", price_min=100, price_max=900,
        seller="private", kind="vip", user_id="15", props=["740=3722,3724"], ranges=["736=2:3"],
        bools=["900=yes"], texts=["812=Ağ şəhər"],
    )
    v = f.to_variables(ident, ident)
    assert v["keywords"] == "iphone"
    assert v["adKind"] == "VIPPED"
    assert v["filters"]["categoryId"] == "ID:phones"
    assert v["filters"]["regionId"] == "ID:baku"
    assert v["filters"]["price"] == {"from": 100, "to": 900}
    assert v["filters"]["isShop"] is False
    assert v["filters"]["userLegacyId"] == "15"
    po = v["filters"]["propertyOptions"]
    assert po["collection"] == [{"legacyId": "740", "value": "3722"}, {"legacyId": "740", "value": "3724"}]
    assert po["range"] == [{"legacyId": "736", "valueFrom": 2.0, "valueTo": 3.0}]
    assert po["boolean"] == [{"legacyId": "900", "value": True}]
    assert po["string"] == [{"legacyId": "812", "value": "Ağ şəhər"}]


def test_open_and_exact_ranges():
    po = property_options(None, ["737=50:", "736=3"], None, None)
    assert po["range"] == [{"legacyId": "737", "valueFrom": 50.0, "valueTo": None}, {"legacyId": "736", "valueFrom": 3.0, "valueTo": 3.0}]


@pytest.mark.parametrize("bad", [["740"], ["abc=1"]])
def test_bad_props(bad):
    with pytest.raises(FilterError):
        property_options(bad, None, None, None)


def test_bad_range_and_kind():
    with pytest.raises(FilterError):
        property_options(None, ["736=a:b"], None, None)
    with pytest.raises(FilterError):
        SearchFilter(kind="gold").to_variables(ident, ident)


def test_sort():
    assert resolve_sort(None) is None
    assert resolve_sort("price-desc") == "PRICE_DESC"
    with pytest.raises(FilterError):
        resolve_sort("cheapest")


def test_fold():
    assert fold("Şəki") == "seki"
    assert fold("Bakı") == "baki"
    assert fold("İsmayıllı") == "ismayilli"
