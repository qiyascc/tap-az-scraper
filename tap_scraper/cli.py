from __future__ import annotations

import argparse
import logging
import os
import sys
from contextlib import contextmanager
from typing import Optional

from . import __version__
from .client import NotFound, TapClient, TapError
from .export import FORMATS, Writer
from .filters import KINDS, SELLERS, SORTS, FilterError, SearchFilter


def add_output_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("output")
    g.add_argument("-f", "--format", choices=FORMATS, default="json", help="output format (default: json)")
    g.add_argument("-o", "--output", metavar="FILE", help="write to FILE instead of stdout")
    g.add_argument("--compact", action="store_true", help="single line JSON")


def add_filter_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("filters")
    g.add_argument("-q", "--keywords", help="free text search, for example 'iphone 15'")
    g.add_argument("-c", "--category", help="category id, slug, path, tap.az link or alias (real-estate, cars, phones, electronics...)")
    g.add_argument("-r", "--region", help="region id or name (baku, ganja, sumqayit...)")
    g.add_argument("--price-min", type=float)
    g.add_argument("--price-max", type=float)
    g.add_argument("--seller", choices=SELLERS, help="private sellers or shops only")
    g.add_argument("--kind", choices=list(KINDS), help="only vip, premium or bumped ads")
    g.add_argument("--user", dest="user_id", metavar="USER_ID", help="ads of one tap.az user")
    g.add_argument("--prop", action="append", dest="props", metavar="ID=OPTION", help="list property, for example 740=3722 (repeatable)")
    g.add_argument("--range", action="append", dest="ranges", metavar="ID=FROM:TO", help="range property, for example 736=2:3")
    g.add_argument("--bool", action="append", dest="bools", metavar="ID=yes|no", help="yes or no property")
    g.add_argument("--text", action="append", dest="texts", metavar="ID=TEXT", help="text property")


def filters_from(args: argparse.Namespace) -> SearchFilter:
    return SearchFilter.from_mapping(vars(args))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tap-scraper",
        description="tap.az scraper: ads by link or id, newest ads, search, full phone numbers, CLI and REST API.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--proxy", help="HTTP(S) proxy URL, also read from TAP_PROXY")
    parser.add_argument("--session", help="_tapaz_session cookie for phone reveal, also TAP_SESSION or TAP_SESSION_FILE")
    parser.add_argument("--timeout", type=float, default=30.0, help="request timeout in seconds (default: 30)")
    parser.add_argument("--retries", type=int, default=3, help="retries on 403, 429 and 5xx (default: 3)")
    parser.add_argument("--delay", type=float, default=0.0, help="minimum seconds between requests")
    parser.add_argument("-v", "--verbose", action="count", default=0, help="more logging (-vv for debug)")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    p = sub.add_parser("get", help="scrape one or more ads by tap.az link or id")
    p.add_argument("refs", nargs="*", metavar="LINK_OR_ID")
    p.add_argument("-i", "--input", metavar="FILE", help="read links or ids from FILE (one per line, - for stdin)")
    p.add_argument("-p", "--phones", action="store_true", help="also reveal full phone numbers")
    p.add_argument("-w", "--workers", type=int, default=4, help="parallel requests (default: 4)")
    p.add_argument("--raw", action="store_true", help="print the raw tap.az API object")
    add_output_args(p)

    p = sub.add_parser("newest", help="the newest N ads with full details")
    p.add_argument("-n", "--limit", type=int, default=10, help="how many ads (default: 10)")
    p.add_argument("-p", "--phones", action="store_true", help="also reveal full phone numbers")
    add_filter_args(p)
    add_output_args(p)

    p = sub.add_parser("search", help="search ads with keywords, filters and sorting")
    p.add_argument("-n", "--limit", type=int, default=50, help="max results (default: 50)")
    p.add_argument("--offset", type=int, default=0, help="skip the first N results")
    p.add_argument("-s", "--sort", choices=list(SORTS), default="newest")
    p.add_argument("-p", "--phones", action="store_true", help="also reveal full phone numbers")
    add_filter_args(p)
    add_output_args(p)

    p = sub.add_parser("ids", help="print only ad ids")
    p.add_argument("-n", "--limit", type=int, default=10, help="how many ids, 0 for all")
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("-s", "--sort", choices=list(SORTS), default="newest")
    add_filter_args(p)

    p = sub.add_parser("count", help="number of active ads matching the filters")
    add_filter_args(p)

    p = sub.add_parser("phones", help="full phone numbers of one or more ads")
    p.add_argument("refs", nargs="+", metavar="LINK_OR_ID")
    add_output_args(p)

    p = sub.add_parser("categories", help="every category with id, slug and path")
    p.add_argument("--tree", action="store_true", help="nested tree instead of a flat list")
    add_output_args(p)

    p = sub.add_parser("regions", help="region ids and names")
    add_output_args(p)

    p = sub.add_parser("properties", help="filterable properties of a category (ids for --prop, --range...)")
    p.add_argument("category", help="category id, slug, path or alias")
    add_output_args(p)

    p = sub.add_parser("shop", help="shop profile, its ad ids or all of its ads")
    p.add_argument("slug", help="shop slug or tap.az/shops link")
    p.add_argument("-n", "--limit", type=int, default=0, help="also include N of the shop's ads")
    p.add_argument("--ids", action="store_true", help="print shop info, count and every ad id as one JSON object")
    p.add_argument("--ads", action="store_true", help="every ad of the shop with full data")
    p.add_argument("-s", "--sort", choices=list(SORTS), default="newest")
    p.add_argument("-p", "--phones", action="store_true")
    add_filter_args(p)
    add_output_args(p)

    p = sub.add_parser("shops", help="list shops (slug, name, ad count, link)")
    p.add_argument("--search", help="filter by shop name")
    p.add_argument("-n", "--limit", type=int)
    add_output_args(p)

    p = sub.add_parser("related", help="ads similar to the given ad")
    p.add_argument("ref", metavar="LINK_OR_ID")
    p.add_argument("-n", "--limit", type=int, default=20)
    add_output_args(p)

    p = sub.add_parser("watch", help="poll for new ads and stream them as JSON lines")
    p.add_argument("-i", "--interval", type=float, default=60.0, help="seconds between polls (default: 60)")
    p.add_argument("-b", "--batch", type=int, default=50, help="newest ads checked per poll (default: 50)")
    p.add_argument("--ids-only", action="store_true")
    p.add_argument("--include-existing", action="store_true", help="also emit what is already there on start")
    p.add_argument("-p", "--phones", action="store_true")
    add_filter_args(p)

    p = sub.add_parser("mint-session", help="get a _tapaz_session cookie with a real browser (needs Playwright)")
    p.add_argument("--show-browser", action="store_true", help="run the browser with a window")
    p.add_argument("--save", metavar="FILE", help="write the cookie to FILE (use with TAP_SESSION_FILE)")
    p.add_argument("--insecure", action="store_true", help="ignore TLS certificate errors (behind an intercepting proxy)")

    p = sub.add_parser("serve", help="run the REST API server")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--reload", action="store_true")
    return parser


@contextmanager
def open_writer(args: argparse.Namespace, single: bool = False):
    stream = open(args.output, "w", encoding="utf-8", newline="") if getattr(args, "output", None) else sys.stdout
    writer = Writer(stream, getattr(args, "format", "jsonl"), pretty=not getattr(args, "compact", False))
    try:
        yield writer
    finally:
        writer.close(single=single)
        if stream is not sys.stdout:
            stream.close()


def read_refs(args: argparse.Namespace) -> list[str]:
    refs = list(args.refs or [])
    if args.input:
        stream = sys.stdin if args.input == "-" else open(args.input, encoding="utf-8")
        with stream:
            refs += [line.strip() for line in stream if line.strip() and not line.startswith("#")]
    return refs


def cmd_get(client: TapClient, args) -> int:
    refs = read_refs(args)
    if not refs:
        print("error: give at least one tap.az link or id", file=sys.stderr)
        return 2
    failed = 0
    with open_writer(args, single=len(refs) == 1) as w:
        if args.raw:
            for ref in refs:
                try:
                    w.write(client.raw_ad(ref))
                except TapError as exc:
                    failed += 1
                    print(f"{ref}: {exc}", file=sys.stderr)
        else:
            for ref, ad, err in client.get_ads(refs, phones=args.phones, workers=args.workers):
                if ad:
                    w.write(ad)
                else:
                    failed += 1
                    print(f"{ref}: {err}", file=sys.stderr)
    return 1 if failed and failed == len(refs) else 0


def cmd_newest(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.iter_search(filters_from(args), sort="newest", limit=args.limit, phones=args.phones))
    return 0


def cmd_search(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.iter_search(filters_from(args), sort=args.sort, limit=args.limit, offset=args.offset, phones=args.phones))
    return 0


def cmd_ids(client: TapClient, args) -> int:
    for i in client.ids(filters_from(args), sort=args.sort, limit=args.limit or None, offset=args.offset):
        print(i, flush=True)
    return 0


def cmd_count(client: TapClient, args) -> int:
    print(client.count(filters_from(args)))
    return 0


def cmd_phones(client: TapClient, args) -> int:
    failed = 0
    with open_writer(args, single=len(args.refs) == 1) as w:
        for ref in args.refs:
            try:
                w.write({"id": ref, "phones": client.get_phones(ref)})
            except TapError as exc:
                failed += 1
                print(f"{ref}: {exc}", file=sys.stderr)
    return 1 if failed == len(args.refs) else 0


def cmd_categories(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.categories(flat=not args.tree))
    return 0


def cmd_regions(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.regions())
    return 0


def cmd_properties(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.properties(args.category))
    return 0


def cmd_shop(client: TapClient, args) -> int:
    filters = filters_from(args)
    if args.ids:
        info, ids = client.shop_ids(args.slug, filters, args.sort)
        with open_writer(args, single=True) as w:
            w.write({"shop": info, "count": len(ids), "ids": ids})
        return 0
    if args.ads:
        info, ads = client.shop_ads(args.slug, filters, args.sort, phones=args.phones)
        print(f"{info['name']} ({info['slug']}): {len(ads)} ads", file=sys.stderr)
        with open_writer(args) as w:
            w.write_all(ads)
        return 0
    with open_writer(args, single=True) as w:
        w.write(client.shop(args.slug, limit=args.limit, phones=args.phones))
    return 0


def cmd_shops(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.shops(args.search, args.limit))
    return 0


def cmd_related(client: TapClient, args) -> int:
    with open_writer(args) as w:
        w.write_all(client.related(args.ref, limit=args.limit))
    return 0


def cmd_watch(client: TapClient, args) -> int:
    stream = client.watch(
        interval=args.interval,
        filters=filters_from(args),
        batch=args.batch,
        phones=args.phones,
        ids_only=args.ids_only,
        include_existing=args.include_existing,
    )
    w = Writer(sys.stdout, "jsonl")
    try:
        for item in stream:
            w.write({"id": item} if isinstance(item, str) else item)
    except KeyboardInterrupt:
        pass
    return 0


def cmd_mint(client: TapClient, args) -> int:
    from .session import mint_session

    try:
        cookie = mint_session(
            proxy=client.proxy, headless=not args.show_browser, user_agent=client.user_agent, insecure=args.insecure
        )
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: browser failed: {str(exc).splitlines()[0]}", file=sys.stderr)
        return 1
    if not cookie:
        print("error: tap.az did not set a session cookie, try again or use --proxy", file=sys.stderr)
        return 1
    if args.save:
        with open(args.save, "w", encoding="utf-8") as fh:
            fh.write(cookie + "\n")
        print(f"saved to {args.save}", file=sys.stderr)
    else:
        print(cookie)
    return 0


def cmd_serve(args) -> int:
    try:
        import uvicorn
    except ImportError:
        print("error: the API needs extra packages: pip install 'tap-az-scraper[api]'", file=sys.stderr)
        return 2
    uvicorn.run("tap_scraper.api:app", host=args.host, port=args.port, reload=args.reload)
    return 0


COMMANDS = {
    "get": cmd_get,
    "newest": cmd_newest,
    "search": cmd_search,
    "ids": cmd_ids,
    "count": cmd_count,
    "phones": cmd_phones,
    "categories": cmd_categories,
    "regions": cmd_regions,
    "properties": cmd_properties,
    "shop": cmd_shop,
    "shops": cmd_shops,
    "related": cmd_related,
    "watch": cmd_watch,
    "mint-session": cmd_mint,
}


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    level = logging.WARNING - 10 * min(args.verbose, 2)
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")
    if args.command == "serve":
        return cmd_serve(args)
    client = TapClient(proxy=args.proxy, session=args.session, timeout=args.timeout, retries=args.retries, delay=args.delay)
    try:
        return COMMANDS[args.command](client, args)
    except FilterError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except NotFound as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 1
    except TapError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return 0
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
