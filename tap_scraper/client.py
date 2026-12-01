from __future__ import annotations

import base64
import logging
import os
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Iterator, Optional

import requests

from .filters import CATEGORY_ALIASES, REGION_ALIASES, FilterError, SearchFilter, fold, resolve_sort
from .models import Ad
from .parser import BASE_URL, GID_PREFIX, extract_id, extract_shop, flatten_categories, gid, normalize_phone, parse_ad, parse_shop

log = logging.getLogger("tap_scraper")

GRAPHQL_URL = f"{BASE_URL}/graphql"
PAGE_SIZE = 50

USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 13; SM-A536B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36"
)

AD_FIELDS = (
    "legacyResourceId title body price path region updatedAt expiresAt vippedUntil hits status kinds"
    " category{ legacyResourceId name slug path parent{ name } }"
    " photos{ url }"
    " azProperties{ legacyResourceId name value type }"
    " contact{ name type phones }"
    " shop{ legacyId name slug phones address }"
    " user{ legacyId }"
)

AD_QUERY = "query($id: ID!){ ad(legacyId: $id){ " + AD_FIELDS + " } }"

SEARCH_QUERY = (
    "query($first: Int, $after: String, $filters: AdFilterInput, $keywords: String,"
    " $orderType: AdOrderEnum, $adKind: AdKindEnum){"
    " ads(source: API, first: $first, after: $after, filters: $filters, keywords: $keywords,"
    " orderType: $orderType, adKind: $adKind){"
    " totalCount pageInfo{ hasNextPage endCursor } nodes{ " + AD_FIELDS + " } } }"
)

IDS_QUERY = (
    "query($first: Int, $after: String, $filters: AdFilterInput, $keywords: String,"
    " $orderType: AdOrderEnum, $adKind: AdKindEnum){"
    " ads(source: API, first: $first, after: $after, filters: $filters, keywords: $keywords,"
    " orderType: $orderType, adKind: $adKind){"
    " totalCount pageInfo{ hasNextPage endCursor } nodes{ legacyResourceId } } }"
)

CREATE_CALL = (
    "mutation CreateCall($shopId: ID, $adId: ID, $source: SourceEnum!){"
    " createCall(shopId: $shopId, adId: $adId, source: $source){ entity errors{ message } } }"
)

CATEGORY_TREE = (
    "{ categories(scope: DEFAULT){ legacyResourceId name slug path count"
    " children{ legacyResourceId name slug path count"
    " children{ legacyResourceId name slug path count } } } }"
)

RETRY_STATUS = {403, 408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 524}


SHOP_QUERY = (
    "query($slug: String){ shop(slug: $slug){ legacyId name slug phones address description"
    " adsCount hits latitude longitude workingDays workingHours logo{ url } user{ legacyId } } }"
)

SHOPS_QUERY = (
    "query($first: Int, $after: String, $search: String){"
    " shops(first: $first, after: $after, search: $search){"
    " totalCount pageInfo{ hasNextPage endCursor } nodes{ legacyId name slug adsCount } } }"
)


class TapError(Exception):
    pass


class NotFound(TapError):
    pass


class PhoneError(TapError):
    pass


def offset_cursor(offset: int) -> Optional[str]:
    if not offset or offset <= 0:
        return None
    return base64.b64encode(str(int(offset)).encode()).decode().rstrip("=")


class TapClient:
    def __init__(
        self,
        proxy: Optional[str] = None,
        session: Optional[str] = None,
        timeout: float = 30.0,
        retries: int = 3,
        delay: float = 0.0,
        user_agent: Optional[str] = None,
        verify: Any = True,
    ):
        self.proxy = proxy or os.environ.get("TAP_PROXY") or None
        self._session_cookie = session
        self.timeout = timeout
        self.retries = max(0, retries)
        self.delay = max(0.0, delay)
        self.user_agent = user_agent or os.environ.get("TAP_USER_AGENT") or USER_AGENT
        self.verify = verify
        self._local = threading.local()
        self._lock = threading.Lock()
        self._last = 0.0
        self._categories: Optional[list[dict]] = None
        self._regions: Optional[list[dict]] = None

    @property
    def session_cookie(self) -> Optional[str]:
        if self._session_cookie:
            return self._session_cookie
        env = os.environ.get("TAP_SESSION")
        if env:
            return env.strip()
        path = os.environ.get("TAP_SESSION_FILE")
        if path:
            try:
                with open(path, encoding="utf-8") as fh:
                    return fh.read().strip() or None
            except OSError:
                return None
        return None

    @property
    def http(self) -> requests.Session:
        s = getattr(self._local, "session", None)
        if s is None:
            s = requests.Session()
            s.headers.update({
                "User-Agent": self.user_agent,
                "Accept": "application/json",
                "Accept-Language": "az,en;q=0.8,ru;q=0.6",
                "Content-Type": "application/json",
                "Origin": BASE_URL,
                "Referer": BASE_URL + "/",
            })
            if self.proxy:
                s.proxies.update({"http": self.proxy, "https": self.proxy})
            s.verify = self.verify
            self._local.session = s
        return s

    def _throttle(self) -> None:
        if not self.delay:
            return
        with self._lock:
            wait = self._last + self.delay - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()

    def _post(self, body: dict, cookies: Optional[dict] = None) -> dict:
        last: Optional[str] = None
        for attempt in range(self.retries + 1):
            self._throttle()
            try:
                resp = self.http.post(GRAPHQL_URL, json=body, cookies=cookies, timeout=self.timeout)
            except requests.RequestException as exc:
                last = f"{type(exc).__name__}: {exc}"
            else:
                if resp.status_code not in RETRY_STATUS:
                    try:
                        return resp.json()
                    except ValueError:
                        last = f"non JSON response (HTTP {resp.status_code})"
                else:
                    last = f"HTTP {resp.status_code}"
            if attempt < self.retries:
                time.sleep(min(30.0, 1.5 * (2 ** attempt)) + random.uniform(0, 0.5))
        raise TapError(f"tap.az request failed: {last}")

    def graphql(self, query: str, variables: Optional[dict] = None) -> dict:
        payload = self._post({"query": query, "variables": variables or {}})
        errors = payload.get("errors") or []
        if errors and not payload.get("data"):
            codes = {(e.get("extensions") or {}).get("code") for e in errors if isinstance(e, dict)}
            message = "; ".join(str(e.get("message", "")) for e in errors if isinstance(e, dict))
            if "NOT_FOUND_ERROR" in codes:
                raise NotFound(message)
            raise TapError("graphql error: " + message)
        return payload.get("data") or {}

    def raw_ad(self, ref: Any) -> dict:
        aid = extract_id(ref)
        if not aid:
            raise TapError(f"cannot read a tap.az ad id from '{ref}'")
        ad = self.graphql(AD_QUERY, {"id": aid}).get("ad")
        if not ad:
            raise NotFound(aid)
        return ad

    def get_ad(self, ref: Any, phones: bool = False) -> Ad:
        ad = parse_ad(self.raw_ad(ref))
        if ad is None:
            raise NotFound(str(ref))
        if phones:
            self._fill_phones(ad)
        return ad

    def _fill_phones(self, ad: Ad) -> None:
        try:
            full = self.get_phones(ad.id)
        except PhoneError as exc:
            log.warning("phones %s: %s", ad.id, exc)
            return
        for p in full:
            if p not in ad.phones:
                ad.phones.append(p)

    def get_ads(
        self,
        refs: list[Any],
        phones: bool = False,
        workers: int = 4,
    ) -> Iterator[tuple[str, Optional[Ad], Optional[str]]]:
        def one(ref):
            try:
                return str(ref), self.get_ad(ref, phones=phones), None
            except NotFound:
                return str(ref), None, "not found"
            except TapError as exc:
                return str(ref), None, str(exc)

        if workers <= 1 or len(refs) <= 1:
            for ref in refs:
                yield one(ref)
            return
        with ThreadPoolExecutor(max_workers=workers) as pool:
            yield from pool.map(one, refs)

    def get_phones(self, ref: Any) -> list[str]:
        aid = extract_id(ref)
        if not aid:
            raise TapError(f"cannot read a tap.az ad id from '{ref}'")
        cookie = self.session_cookie
        if cookie and cookie.startswith("_tapaz_session="):
            cookie = cookie.split("=", 1)[1]
        body = {
            "operationName": "CreateCall",
            "variables": {"adId": gid("Ad", aid), "shopId": None, "source": "MOBILE"},
            "query": CREATE_CALL,
        }
        payload = self._post(body, cookies={"_tapaz_session": cookie} if cookie else None)
        call = (payload.get("data") or {}).get("createCall") or {}
        errors = payload.get("errors") or call.get("errors") or []
        if errors:
            codes = {(e.get("extensions") or {}).get("code") for e in errors if isinstance(e, dict)}
            message = " ".join(str(e.get("message", "")) for e in errors if isinstance(e, dict))
            if "NOT_FOUND_ERROR" in codes or "not found" in message.lower():
                return []
            raise PhoneError(message or "tap.az refused to reveal the number, try a session cookie (see mint-session)")
        entity = call.get("entity")
        if not isinstance(entity, list):
            return []
        return [normalize_phone(p) for p in entity if isinstance(p, str) and p.strip()]

    def categories(self, flat: bool = True) -> list[dict]:
        if self._categories is None:
            self._categories = self.graphql(CATEGORY_TREE).get("categories") or []
        return flatten_categories(self._categories) if flat else self._categories

    def regions(self) -> list[dict]:
        if self._regions is None:
            rows = self.graphql("{ regions(scope: ALL){ legacyResourceId name count } }").get("regions") or []
            self._regions = [{"id": str(r["legacyResourceId"]), "name": r.get("name") or "", "count": r.get("count")} for r in rows]
        return self._regions

    def category_path(self, ref: str) -> str:
        raw = str(ref).strip()
        m = re.search(r"tap\.az/(.+?)(?:[?#]|$)", raw)
        if m:
            raw = m.group(1)
        raw = raw.strip("/")
        if raw.startswith("elanlar/"):
            return raw
        key = fold(raw)
        for c in self.categories():
            if fold(c["slug"]) == key or fold(c["name"]) == key:
                return c["path"]
        raise FilterError(f"unknown category '{ref}', see the 'categories' command")

    def resolve_category(self, ref: str) -> str:
        raw = str(ref).strip()
        if raw.startswith(GID_PREFIX):
            return raw
        raw = CATEGORY_ALIASES.get(raw.lower(), raw)
        if raw.isdigit():
            return gid("Category", raw)
        path = self.category_path(raw)
        cat = self.graphql('query($p: String!){ category(path: $p){ id } }', {"p": path}).get("category")
        if not cat:
            raise FilterError(f"unknown category '{ref}'")
        return cat["id"]

    def resolve_region(self, ref: str) -> str:
        raw = str(ref).strip()
        if raw.startswith(GID_PREFIX):
            return raw
        raw = REGION_ALIASES.get(fold(raw), raw)
        if raw.isdigit():
            return gid("Region", raw)
        key = fold(raw)
        for r in self.regions():
            if fold(r["name"]) == key:
                return gid("Region", r["id"])
        raise FilterError(f"unknown region '{ref}', see the 'regions' command")

    def properties(self, category: str) -> list[dict]:
        path = self.category_path(CATEGORY_ALIASES.get(str(category).lower(), category)) if not str(category).isdigit() else None
        if path is None:
            match = [c for c in self.categories() if c["id"] == str(category)]
            if not match:
                raise FilterError(f"unknown category id '{category}'")
            path = match[0]["path"]
        q = (
            'query($p: String!){ category(path: $p){ properties{ legacyResourceId name type measurementUnits'
            " options{ legacyResourceId name } } } }"
        )
        cat = self.graphql(q, {"p": path}).get("category") or {}
        out = []
        for p in cat.get("properties") or []:
            out.append({
                "id": str(p.get("legacyResourceId")),
                "name": (p.get("name") or "").strip(),
                "type": p.get("type"),
                "units": p.get("measurementUnits"),
                "options": [{"id": str(o["legacyResourceId"]), "name": o.get("name")} for o in p.get("options") or []],
            })
        return out

    def _search_vars(self, filters: Optional[SearchFilter], sort: Optional[str]) -> dict:
        variables = (filters or SearchFilter()).to_variables(self.resolve_category, self.resolve_region)
        order = resolve_sort(sort)
        if order:
            variables["orderType"] = order
        return variables

    def _iter_nodes(self, query: str, filters, sort, limit, offset, page_size) -> Iterator[dict]:
        variables = self._search_vars(filters, sort)
        variables["first"] = max(1, min(page_size, PAGE_SIZE))
        variables["after"] = offset_cursor(offset)
        produced = 0
        seen: set[str] = set()
        while True:
            if limit is not None:
                variables["first"] = max(1, min(variables["first"], limit - produced))
            conn = self.graphql(query, variables).get("ads") or {}
            nodes = conn.get("nodes") or []
            for node in nodes:
                key = str((node or {}).get("legacyResourceId") or "")
                if not key or key in seen:
                    continue
                seen.add(key)
                yield node
                produced += 1
                if limit is not None and produced >= limit:
                    return
            info = conn.get("pageInfo") or {}
            if not nodes or not info.get("hasNextPage") or not info.get("endCursor"):
                return
            variables["after"] = info["endCursor"]

    def iter_search(
        self,
        filters: Optional[SearchFilter] = None,
        sort: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
        phones: bool = False,
        page_size: int = PAGE_SIZE,
    ) -> Iterator[Ad]:
        for node in self._iter_nodes(SEARCH_QUERY, filters, sort, limit, offset, page_size):
            ad = parse_ad(node)
            if ad is None:
                continue
            if phones:
                self._fill_phones(ad)
            yield ad

    def search(self, filters=None, sort=None, limit: int = 50, offset: int = 0, phones: bool = False) -> list[Ad]:
        return list(self.iter_search(filters, sort=sort, limit=limit, offset=offset, phones=phones))

    def newest(self, limit: int = 10, filters: Optional[SearchFilter] = None, phones: bool = False) -> list[Ad]:
        return self.search(filters, sort="newest", limit=limit, phones=phones)

    def ids(self, filters=None, sort=None, limit: Optional[int] = 10, offset: int = 0) -> Iterator[str]:
        for node in self._iter_nodes(IDS_QUERY, filters, sort, limit, offset, PAGE_SIZE):
            yield str(node["legacyResourceId"])

    def count(self, filters: Optional[SearchFilter] = None) -> int:
        variables = self._search_vars(filters, None)
        variables["first"] = 1
        conn = self.graphql(IDS_QUERY, variables).get("ads") or {}
        return int(conn.get("totalCount") or 0)

    def shop_info(self, ref: Any) -> dict:
        slug = extract_shop(ref)
        if not slug:
            raise TapError(f"cannot read a tap.az shop from '{ref}'")
        data = self.graphql(SHOP_QUERY, {"slug": slug}).get("shop")
        if not data:
            raise NotFound(f"shop {slug}")
        info = parse_shop(data).__dict__
        user = data.get("user") or {}
        info.update({
            "user_id": str(user["legacyId"]) if user.get("legacyId") else None,
            "ads_count": data.get("adsCount"),
            "description": (data.get("description") or "").strip(),
            "views": data.get("hits"),
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude"),
            "working_days": data.get("workingDays"),
            "working_hours": data.get("workingHours"),
            "logo": (data.get("logo") or {}).get("url"),
        })
        return info

    def _shop_filter(self, info: dict, filters: Optional[SearchFilter]) -> SearchFilter:
        if not info.get("user_id"):
            raise TapError(f"shop {info.get('slug')} has no owner id")
        data = (filters or SearchFilter()).to_dict()
        data["user_id"] = info["user_id"]
        return SearchFilter.from_mapping(data)

    def shop_ids(self, ref: Any, filters: Optional[SearchFilter] = None, sort: Optional[str] = None) -> tuple[dict, list[str]]:
        info = self.shop_info(ref)
        return info, list(self.ids(self._shop_filter(info, filters), sort=sort, limit=None))

    def shop_ads(
        self, ref: Any, filters: Optional[SearchFilter] = None, sort: Optional[str] = None, phones: bool = False
    ) -> tuple[dict, list[Ad]]:
        info = self.shop_info(ref)
        return info, list(self.iter_search(self._shop_filter(info, filters), sort=sort, phones=phones))

    def shop(self, slug: str, limit: int = 0, phones: bool = False) -> dict:
        info = self.shop_info(slug)
        if limit and info.get("user_id"):
            ads = self.search(SearchFilter(user_id=info["user_id"]), limit=limit, phones=phones)
            info["ads"] = [a.to_dict() for a in ads]
        return info

    def shops(self, search: Optional[str] = None, limit: Optional[int] = None) -> list[dict]:
        out: list[dict] = []
        variables: dict[str, Any] = {"first": 100, "after": None, "search": search or None}
        while True:
            conn = self.graphql(SHOPS_QUERY, variables).get("shops") or {}
            nodes = conn.get("nodes") or []
            for node in nodes:
                slug = node.get("slug") or ""
                out.append({
                    "id": str(node["legacyId"]) if node.get("legacyId") else None,
                    "slug": slug,
                    "name": node.get("name") or "",
                    "url": f"{BASE_URL}/shops/{slug}" if slug else "",
                    "ads_count": node.get("adsCount"),
                })
                if limit is not None and len(out) >= limit:
                    return out
            info = conn.get("pageInfo") or {}
            if not nodes or not info.get("hasNextPage") or not info.get("endCursor"):
                return out
            variables["after"] = info["endCursor"]

    def related(self, ref: Any, limit: int = 20) -> list[Ad]:
        aid = extract_id(ref)
        if not aid:
            raise TapError(f"cannot read a tap.az ad id from '{ref}'")
        q = "query($id: ID!, $first: Int){ relatedAds(legacyId: $id, first: $first){ nodes{ " + AD_FIELDS + " } } }"
        conn = self.graphql(q, {"id": aid, "first": max(1, min(limit, PAGE_SIZE))}).get("relatedAds") or {}
        return [a for a in (parse_ad(n) for n in conn.get("nodes") or []) if a]

    def watch(
        self,
        interval: float = 60.0,
        filters: Optional[SearchFilter] = None,
        batch: int = 50,
        phones: bool = False,
        ids_only: bool = False,
        include_existing: bool = False,
    ) -> Iterator[Any]:
        seen: set[str] = set()
        first = True
        while True:
            try:
                ads = self.search(filters, sort="newest", limit=batch)
            except TapError as exc:
                log.warning("watch poll failed: %s", exc)
                ads = []
            fresh = [a for a in ads if a.id not in seen]
            seen.update(a.id for a in fresh)
            if first and not include_existing:
                fresh = []
            first = False
            for ad in reversed(fresh):
                if ids_only:
                    yield ad.id
                    continue
                if phones:
                    self._fill_phones(ad)
                yield ad
            time.sleep(interval)
