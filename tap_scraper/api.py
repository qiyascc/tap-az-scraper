from __future__ import annotations

import os
from typing import Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from . import __version__
from .client import NotFound, PhoneError, TapClient, TapError
from .filters import FilterError, SearchFilter

app = FastAPI(
    title="tap.az scraper API",
    version=__version__,
    description="REST API for tap.az ads: details by link or id, newest ads, search, shops, full phone numbers.",
)

client = TapClient(
    proxy=os.environ.get("TAP_PROXY") or None,
    timeout=float(os.environ.get("TAP_TIMEOUT", "30")),
    retries=int(os.environ.get("TAP_RETRIES", "3")),
    delay=float(os.environ.get("TAP_DELAY", "0")),
)

MAX_LIMIT = int(os.environ.get("TAP_MAX_LIMIT", "500"))
WORKERS = int(os.environ.get("TAP_WORKERS", "4"))

Sort = Literal["newest", "price-asc", "price-desc", "vip", "random"]


def check_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    expected = os.environ.get("TAP_API_KEY")
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="invalid or missing X-API-Key")


def filters(
    q: Optional[str] = Query(default=None, description="free text search"),
    category: Optional[str] = None,
    region: Optional[str] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    seller: Optional[Literal["private", "shop"]] = None,
    kind: Optional[Literal["vip", "premium", "bumped"]] = None,
    user_id: Optional[str] = None,
    prop: Optional[list[str]] = Query(default=None, description="ID=OPTION"),
    range_: Optional[list[str]] = Query(default=None, alias="range", description="ID=FROM:TO"),
    bool_: Optional[list[str]] = Query(default=None, alias="bool", description="ID=yes|no"),
    text: Optional[list[str]] = Query(default=None, description="ID=TEXT"),
) -> SearchFilter:
    return SearchFilter(
        keywords=q, category=category, region=region, price_min=price_min, price_max=price_max,
        seller=seller, kind=kind, user_id=user_id, props=prop, ranges=range_, bools=bool_, texts=text,
    )


async def call(fn, *args, **kwargs):
    try:
        return await run_in_threadpool(fn, *args, **kwargs)
    except FilterError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except NotFound as exc:
        raise HTTPException(status_code=404, detail=f"not found: {exc}")
    except PhoneError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except TapError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


class BatchRequest(BaseModel):
    refs: list[str] = Field(..., description="tap.az links or ad ids", max_length=2000)
    phones: bool = False


deps = [Depends(check_key)]


def page(rows):
    items = [r.to_dict() for r in rows]
    return {"count": len(items), "items": items}


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "version": __version__}


@app.get("/ads/{ad_id}", tags=["ads"], dependencies=deps)
async def get_ad(ad_id: str, phones: bool = False, raw: bool = False):
    if raw:
        return await call(client.raw_ad, ad_id)
    return (await call(client.get_ad, ad_id, phones)).to_dict()


@app.get("/ad", tags=["ads"], dependencies=deps)
async def get_ad_by_url(url: str = Query(..., description="tap.az link or id"), phones: bool = False):
    return (await call(client.get_ad, url, phones)).to_dict()


@app.post("/ads", tags=["ads"], dependencies=deps)
async def get_many(body: BatchRequest):
    def run():
        ok, errors = [], []
        for ref, ad, err in client.get_ads(body.refs, phones=body.phones, workers=WORKERS):
            if ad:
                ok.append(ad.to_dict())
            else:
                errors.append({"ref": ref, "error": err})
        return {"count": len(ok), "items": ok, "errors": errors}

    return await call(run)


@app.get("/newest", tags=["ads"], dependencies=deps)
async def newest(limit: int = Query(10, ge=1), phones: bool = False, f: SearchFilter = Depends(filters)):
    return page(await call(client.newest, min(limit, MAX_LIMIT), f, phones))


@app.get("/newest/ids", tags=["ads"], dependencies=deps)
async def newest_ids(limit: int = Query(10, ge=1), f: SearchFilter = Depends(filters)):
    ids = await call(lambda: list(client.ids(f, "newest", min(limit, MAX_LIMIT))))
    return {"count": len(ids), "ids": ids}


@app.get("/search", tags=["ads"], dependencies=deps)
async def search(
    limit: int = Query(50, ge=1),
    offset: int = Query(0, ge=0),
    sort: Sort = "newest",
    phones: bool = False,
    f: SearchFilter = Depends(filters),
):
    return page(await call(client.search, f, sort, min(limit, MAX_LIMIT), offset, phones))


@app.get("/count", tags=["ads"], dependencies=deps)
async def count(f: SearchFilter = Depends(filters)):
    return {"count": await call(client.count, f), "filters": f.to_dict()}


@app.get("/phones/{ad_id}", tags=["phones"], dependencies=deps)
async def phones(ad_id: str):
    return {"id": ad_id, "phones": await call(client.get_phones, ad_id)}


@app.get("/related/{ad_id}", tags=["ads"], dependencies=deps)
async def related(ad_id: str, limit: int = Query(20, ge=1, le=50)):
    return page(await call(client.related, ad_id, limit))


def shop_payload(info: dict, ids: list[str]) -> dict:
    return {"shop": info, "count": len(ids), "ids": ids}


@app.get("/shops", tags=["shops"], dependencies=deps)
async def shops(search: Optional[str] = None, limit: Optional[int] = Query(None, ge=1)):
    rows = await call(client.shops, search, limit)
    return {"count": len(rows), "items": rows}


@app.get("/shop", tags=["shops"], dependencies=deps)
async def shop_by_ref(
    ref: str = Query(..., description="shop link or slug, for example https://tap.az/shops/mebel_evimiz or mebel_evimiz"),
    sort: Sort = "newest",
    f: SearchFilter = Depends(filters),
):
    info, ids = await call(client.shop_ids, ref, f, sort)
    return shop_payload(info, ids)


@app.get("/shops/{slug}", tags=["shops"], dependencies=deps)
async def shop_ids(slug: str, sort: Sort = "newest", f: SearchFilter = Depends(filters)):
    info, ids = await call(client.shop_ids, slug, f, sort)
    return shop_payload(info, ids)


@app.get("/shops/{slug}/ads", tags=["shops"], dependencies=deps)
async def shop_ads(slug: str, phones: bool = False, sort: Sort = "newest", f: SearchFilter = Depends(filters)):
    info, ads = await call(client.shop_ads, slug, f, sort, phones)
    return {"shop": info, "count": len(ads), "items": [a.to_dict() for a in ads]}


@app.get("/categories", tags=["reference"], dependencies=deps)
async def categories(tree: bool = False):
    return await call(client.categories, not tree)


@app.get("/categories/{category}/properties", tags=["reference"], dependencies=deps)
async def properties(category: str):
    return await call(client.properties, category)


@app.get("/regions", tags=["reference"], dependencies=deps)
async def regions():
    return await call(client.regions)
