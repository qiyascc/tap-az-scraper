import json

import pytest

from tap_scraper import cli
from tap_scraper.models import Ad


class Stub:
    proxy = None
    user_agent = "x"

    def _ad(self, i, phones=False):
        return Ad(id=str(i), url=f"https://tap.az/elanlar/x/{i}", phones=["+994 55 000 00 00"] if phones else [])

    def get_ads(self, refs, phones=False, workers=4):
        for r in refs:
            yield r, self._ad(str(r).split("/")[-1], phones), None

    def get_ad(self, ref, phones=False):
        return self._ad(str(ref).split("/")[-1], phones)

    def iter_search(self, filters=None, sort=None, limit=None, offset=0, phones=False):
        if filters is not None:
            filters.to_variables(lambda x: x, lambda x: x)
        for i in range(limit or 3):
            yield self._ad(100 + offset + i, phones)

    def search(self, filters=None, sort=None, limit=50, offset=0, phones=False):
        return list(self.iter_search(filters, sort, limit, offset, phones))

    def newest(self, limit=10, filters=None, phones=False):
        return self.search(filters, "newest", limit, 0, phones)

    def ids(self, filters=None, sort=None, limit=10, offset=0):
        return (a.id for a in self.iter_search(filters, sort, limit, offset))

    def count(self, filters=None):
        if filters is not None:
            filters.to_variables(lambda x: x, lambda x: x)
        return 42

    def get_phones(self, ref):
        return ["+994 55 000 00 00"]

    def shop_ids(self, ref, filters=None, sort=None):
        if filters is not None:
            filters.to_variables(lambda c: c, lambda r: r)
        return {"id": "40", "slug": "mebel_evimiz", "name": "Mebel Evimiz", "user_id": "13822871", "ads_count": 2}, ["11", "12"]

    def shop_ads(self, ref, filters=None, sort=None, phones=False):
        info, ids = self.shop_ids(ref, filters, sort)
        return info, [self._ad(int(i)) for i in ids]

    def shops(self, search=None, limit=None):
        return [{"id": "40", "slug": "mebel_evimiz", "name": "Mebel Evimiz", "ads_count": 119}]

    def regions(self):
        return [{"id": "420", "name": "Bakı", "count": 1}]


@pytest.fixture
def stub(monkeypatch):
    s = Stub()
    monkeypatch.setattr(cli, "TapClient", lambda **kw: s)
    return s


def test_get_single(stub, capsys):
    assert cli.main(["get", "https://tap.az/elanlar/x/5", "-p"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d["id"] == "5" and d["phones"]


def test_newest_jsonl(stub, capsys):
    assert cli.main(["newest", "-n", "3", "-f", "jsonl", "-q", "iphone"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 3


def test_search_csv_offset(stub, capsys):
    assert cli.main(["search", "-n", "2", "--offset", "10", "-f", "csv"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("id,url") and out[1].startswith("110,")


def test_count_ids(stub, capsys):
    cli.main(["count", "-r", "baku"])
    cli.main(["ids", "-n", "2"])
    assert capsys.readouterr().out.split() == ["42", "100", "101"]


def test_bad_filter(stub):
    assert cli.main(["count", "--kind", "vip", "--prop", "nope"]) == 2


def test_api(monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from tap_scraper import api

    monkeypatch.setattr(api, "client", Stub())
    monkeypatch.setenv("TAP_API_KEY", "k")
    c = TestClient(api.app)
    h = {"X-API-Key": "k"}
    assert c.get("/health").json()["status"] == "ok"
    assert c.get("/newest").status_code == 401
    assert c.get("/ads/7", headers=h).json()["id"] == "7"
    assert c.get("/ad", params={"url": "https://tap.az/elanlar/x/9"}, headers=h).json()["id"] == "9"
    assert c.get("/newest", params={"limit": 4, "q": "bmw"}, headers=h).json()["count"] == 4
    assert c.get("/newest/ids", params={"limit": 2}, headers=h).json()["ids"] == ["100", "101"]
    assert c.get("/search", params={"limit": 2, "offset": 5, "sort": "price-asc"}, headers=h).json()["items"][0]["id"] == "105"
    assert c.get("/count", params=[("prop", "740=3722"), ("range", "736=2:3")], headers=h).json()["count"] == 42
    assert c.get("/count", params={"prop": "bad"}, headers=h).status_code == 422
    assert c.get("/phones/1", headers=h).json()["phones"]
    assert c.post("/ads", json={"refs": ["1", "2"]}, headers=h).json()["count"] == 2
    assert c.get("/regions", headers=h).json()[0]["id"] == "420"
    r = c.get("/shop", params={"ref": "https://tap.az/shops/mebel_evimiz"}, headers=h).json()
    assert r["shop"]["slug"] == "mebel_evimiz" and r["count"] == 2 and r["ids"] == ["11", "12"]
    assert c.get("/shops/mebel_evimiz", params={"price_max": 500}, headers=h).json()["count"] == 2
    assert [a["id"] for a in c.get("/shops/mebel_evimiz/ads", headers=h).json()["items"]] == ["11", "12"]
    assert c.get("/shops", headers=h).json()["items"][0]["slug"] == "mebel_evimiz"


def test_cli_shop_ids_and_ads(stub, capsys):
    assert cli.main(["shop", "https://tap.az/shops/mebel_evimiz", "--ids"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 2 and data["ids"] == ["11", "12"]
    assert cli.main(["shop", "mebel_evimiz", "--ads", "-f", "jsonl"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 2
