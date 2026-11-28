import pytest

from tap_scraper.client import NotFound, PhoneError, TapClient, offset_cursor
from tap_scraper.filters import FilterError, SearchFilter
from tap_scraper.parser import gid


def node(i):
    return {"legacyResourceId": i, "title": f"ad {i}", "path": f"/elanlar/x/{i}"}


def page(ids, more, cursor="c"):
    return {"ads": {"totalCount": 999, "pageInfo": {"hasNextPage": more, "endCursor": cursor}, "nodes": [node(i) for i in ids]}}


class Fake(TapClient):
    def __init__(self, pages=None, post=None):
        super().__init__(retries=0)
        self.pages = list(pages or [])
        self.calls = []
        self.post_result = post
        self._regions = [{"id": "420", "name": "Bakı", "count": 1}]
        self._categories = [{"legacyResourceId": 606, "name": "Daşınmaz əmlak", "slug": "dasinmaz-emlak", "path": "elanlar/dasinmaz-emlak", "children": []}]

    def graphql(self, query, variables=None):
        self.calls.append(dict(variables or {}))
        if "ad(legacyId" in query:
            if variables["id"] == "404":
                raise NotFound("Ad not found")
            return {"ad": node(int(variables["id"]))}
        return self.pages.pop(0)

    def _post(self, body, cookies=None):
        self.cookies = cookies
        return self.post_result


def test_offset_cursor():
    assert offset_cursor(0) is None
    assert offset_cursor(10000) == "MTAwMDA"


def test_iter_search_paginates():
    c = Fake([page([1, 2, 3], True, "a"), page([3, 4, 5], True, "b")])
    ids = [a.id for a in c.iter_search(SearchFilter(region="baku"), sort="price-asc", limit=5, offset=20, page_size=3)]
    assert ids == ["1", "2", "3", "4", "5"]
    assert c.calls[0]["after"] == offset_cursor(20)
    assert c.calls[0]["orderType"] == "PRICE_ASC"
    assert c.calls[0]["filters"]["regionId"] == gid("Region", 420)
    assert c.calls[1]["after"] == "a"


def test_resolvers():
    c = Fake()
    assert c.resolve_region("Baki") == gid("Region", 420)
    assert c.resolve_region("420") == gid("Region", 420)
    assert c.resolve_category("real-estate") == gid("Category", 606)
    assert c.resolve_category("635") == gid("Category", 635)
    with pytest.raises(FilterError):
        c.resolve_region("atlantis")
    assert c.category_path("https://tap.az/elanlar/dasinmaz-emlak") == "elanlar/dasinmaz-emlak"
    assert c.category_path("dasinmaz-emlak") == "elanlar/dasinmaz-emlak"


def test_get_ads_collects_errors():
    c = Fake()
    out = list(c.get_ads(["https://tap.az/elanlar/x/7", "404"], workers=2))
    assert out[0][1].id == "7"
    assert out[1] == ("404", None, "not found")


def test_phones_ok_and_cookie():
    c = Fake(post={"data": {"createCall": {"entity": ["(055) 222-82-27"], "errors": []}}})
    c._session_cookie = "_tapaz_session=abc"
    assert c.get_phones("47553617") == ["+994 55 222 82 27"]
    assert c.cookies == {"_tapaz_session": "abc"}


def test_phones_not_found_and_refused():
    c = Fake(post={"data": {"createCall": None}, "errors": [{"message": "x not found", "extensions": {"code": "NOT_FOUND_ERROR"}}]})
    assert c.get_phones("1") == []
    c = Fake(post={"data": {"createCall": {"entity": None, "errors": [{"message": "not authorized"}]}}})
    with pytest.raises(PhoneError):
        c.get_phones("1")
