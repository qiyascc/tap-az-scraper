<div align="center">

# tap.az scraper

**Fast, complete tap.az scraper for the largest classifieds site in Azerbaijan: CLI and REST API**

![python](https://img.shields.io/badge/python-3.9%2B-blue)
![license](https://img.shields.io/badge/license-Attribution%20Required-orange)

[Azərbaycanca](README.md) | **English**

</div>

`tap-az-scraper` is an open source Python tool that extracts any ad from [tap.az](https://tap.az) (real estate, cars, phones, electronics, home goods, jobs, services and more) as structured JSON, JSON Lines or CSV. Fetch an ad **by link or id**, grab the **newest N ads**, run **keyword and filtered searches**, read **shop profiles** and get **full phone numbers**, all with one command or one HTTP request.

Instead of parsing HTML it talks to the same GraphQL API the tap.az website uses: it does not break when the layout changes, it returns 50 complete ads per request, and every field is exact. tap.az hides the phone number on the ad page; the scraper gets the full number through the same mechanism the site's "show number" button uses.

## Contents

- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [CLI commands](#cli-commands)
- [Filters](#filters)
- [Phone numbers and sessions](#phone-numbers-and-sessions)
- [REST API](#rest-api)
- [Use as a Python library](#use-as-a-python-library)
- [Output example](#output-example)
- [Environment variables](#environment-variables)
- [Docker](#docker)
- [FAQ](#faq)
- [Legal notice](#legal-notice)

## Features

- **Ad by link or id**: `https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617` or just `47553617`
- **Newest ads**: the latest ads site wide or in any category with `newest -n 10`
- **Keyword search**: `-q "iphone 15"`, `-q "bmw e60"`
- **Filters**: category, region, price range, private seller or shop, VIP and premium ads, user, category specific properties (rooms, area, offer type, building type, make, year and so on)
- **Sorting**: newest, price ascending/descending, VIP, random
- **Full phone numbers**: the `--phones` flag or the `phones` command, formatted as `+994 55 123 45 67`
- **Full data**: title, description, price, region, category, every property, seller name, private or shop, shop details, view count, VIP and premium status, update time, every photo
- **Shops**: shop profile (address, phones, opening hours, coordinates); by link `https://tap.az/shops/mebel_evimiz` or just `mebel_evimiz`, the ad count, every id or every ad
- **Similar ads**: the `related` command
- **Deep pagination**: jump anywhere in tens of thousands of results with `--offset`
- **Live monitoring**: `watch` streams new ads in real time as JSON Lines
- **Reference lists**: every category (127), region (76) and category property
- **REST API**: built on FastAPI, automatic Swagger docs (`/docs`), optional API key
- **Output formats**: JSON, JSON Lines, CSV (opens in Excel)
- **Reliable**: automatic retries on 403, 429 and 5xx, request throttling, proxy support

## Installation

Requires Python 3.9 or newer.

```bash
git clone https://github.com/qiyascc/tap-az-scraper.git
cd tap-az-scraper
pip install ".[api]"
```

| Package | For |
|---|---|
| `pip install .` | CLI and Python library only |
| `pip install ".[api]"` | With the REST API |
| `pip install ".[browser]"` and `playwright install chromium` | The `mint-session` command (optional) |

After installing, the `tap-scraper` command is available. `python -m tap_scraper` works too.

## Quick start

```bash
tap-scraper get https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617

tap-scraper get 47553617 --phones

tap-scraper newest -n 10

tap-scraper newest -n 20 -c real-estate -r baku -p -f csv -o real_estate.csv

tap-scraper search -q "iphone 15" -c phones --price-max 1500 --sort price-asc -n 100

tap-scraper count -c avtomobiller -r baku

tap-scraper serve --port 8000
```

## CLI commands

| Command | Description |
|---|---|
| `get LINK_OR_ID ...` | Full details of one or more ads |
| `newest -n N` | The newest N ads |
| `search` | Search with keywords, filters and sorting |
| `ids -n N` | Ad ids only (`-n 0` for all) |
| `count` | Number of active ads matching the filters |
| `phones LINK_OR_ID ...` | Full phone numbers |
| `categories` | Every category (id, slug, path) |
| `regions` | Region ids and names |
| `properties CATEGORY` | Filterable properties of a category |
| `shop LINK_OR_SLUG` | Shop profile, every ad id (`--ids`) or every ad (`--ads`) |
| `shops` | List of shops |
| `related LINK_OR_ID` | Similar ads |
| `watch` | Follow new ads in real time |
| `mint-session` | Get a `_tapaz_session` cookie with a browser |
| `serve` | Start the REST API server |

### Global flags

These go **before** the command, for example `tap-scraper --delay 1 newest -n 50`.

| Flag | Description | Default |
|---|---|---|
| `--proxy URL` | HTTP(S) proxy, for example `http://user:pass@host:port` | `TAP_PROXY` |
| `--session COOKIE` | `_tapaz_session` cookie for phones | `TAP_SESSION` |
| `--timeout SEC` | Request timeout | `30` |
| `--retries N` | Retries on 403, 429, 5xx | `3` |
| `--delay SEC` | Minimum delay between requests | `0` |
| `-v`, `-vv` | Verbose logging | |
| `-V` | Version | |

### Output flags

| Flag | Description |
|---|---|
| `-f json\|jsonl\|csv` | Output format (default `json`) |
| `-o FILE` | Write the result to a file |
| `--compact` | Single line JSON |

### `get`

```bash
tap-scraper get 47553617
tap-scraper get https://tap.az/elanlar/neqliyyat/avtomobiller/123456 47553617 -p
tap-scraper get -i links.txt -w 8 -f jsonl -o ads.jsonl
cat links.txt | tap-scraper get -i - -f csv > ads.csv
tap-scraper get 47553617 --raw
```

| Flag | Description |
|---|---|
| `-p`, `--phones` | Also fetch full phone numbers |
| `-i FILE` | Read links or ids from a file (`-` means stdin) |
| `-w N` | Parallel requests (default 4) |
| `--raw` | Print the raw tap.az API object |

### `newest` and `search`

```bash
tap-scraper newest
tap-scraper newest -n 50 -c avtomobiller -r baku -p
tap-scraper search -q "playstation 5" --seller private -s price-asc -n 30
tap-scraper search -c real-estate --kind vip -n 100 -f csv -o vip.csv
tap-scraper search -c menziller --offset 5000 -n 1000 -f jsonl -o part2.jsonl
```

| Flag | Description |
|---|---|
| `-n N` | How many ads (10 for `newest`, 50 for `search`) |
| `-p` | Include full phones |
| `-s` | `newest`, `price-asc`, `price-desc`, `vip`, `random` (`search` only) |
| `--offset N` | Skip the first N results (`search` and `ids` only) |

### `shop` and `related`

```bash
tap-scraper shop sumqayit_house
tap-scraper shop https://tap.az/shops/sumqayit_house -n 50 -f json -o shop.json
tap-scraper shop https://tap.az/shops/mebel_evimiz --ids
tap-scraper shop mebel_evimiz --ads -f csv -o mebel.csv
tap-scraper shop mebel_evimiz --ids --price-max 1000
tap-scraper shops --search mebel
tap-scraper related 47553617 -n 20
```

### `watch`

Writes every new ad to stdout as JSON Lines the moment it appears. Great for Telegram bots, alerts and filling your own database.

```bash
tap-scraper watch --interval 30 -c avtomobiller -q "prius" >> prius.jsonl
tap-scraper watch -c real-estate -r baku --seller private -p
tap-scraper watch --ids-only
```

### `categories`, `regions`, `properties`, `ids`, `count`

```bash
tap-scraper categories -f csv
tap-scraper categories --tree
tap-scraper regions
tap-scraper properties menziller
tap-scraper ids -n 0 -c menziller > all_apartment_ids.txt
tap-scraper count -q "iphone" -r baku
```

## Filters

The same filters work in `newest`, `search`, `ids`, `count`, `watch` and in the REST API.

| CLI flag | API parameter | Description |
|---|---|---|
| `-q`, `--keywords` | `q` | Keywords |
| `-c`, `--category` | `category` | Category id, slug (`menziller`), path, tap.az link or alias (below) |
| `-r`, `--region` | `region` | Region id or name: `baku`, `ganja`, `sumqayit`, `xirdalan`, `mingachevir`, `lankaran`, `sheki`, `gabala`, `nakhchivan`, `shirvan` or any region name |
| `--price-min`, `--price-max` | `price_min`, `price_max` | Price range (AZN) |
| `--seller private\|shop` | `seller` | Private sellers only or shops only |
| `--kind vip\|premium\|bumped` | `kind` | Only VIP, premium or bumped ads |
| `--user ID` | `user_id` | Ads of one user |
| `--prop ID=OPTION` | `prop` | List property, for example `740=3722` (for sale) |
| `--range ID=MIN:MAX` | `range` | Range property, for example `736=2:3` (2 to 3 rooms), `737=50:` (50 m² and up) |
| `--bool ID=yes\|no` | `bool` | Yes/no property |
| `--text ID=TEXT` | `text` | Text property |

Category aliases: `real-estate`, `cars`, `transport`, `phones`, `electronics`, `home`, `appliances`, `services`, `jobs`, `animals`, `kids`, `personal`, `hobby`, `business`, `numbers`, `parts`. Full list: `tap-scraper categories`.

**Finding property filters.** `tap-scraper properties menziller` lists every property id and its options (shortened here):

```text
740  Elan növü (offer type)       CollectionProperty   3722 for sale, 3724 for rent
747  Binanın tipi (building)      CollectionProperty   3849 new build, 3850 old build
737  Sahə, m² (area)              RangeProperty
736  Otaq sayı (rooms)            RangeProperty
```

Example: new build apartments for sale in Baku with 2 to 3 rooms and more than 60 m²:

```bash
tap-scraper search -c menziller -r baku --prop 740=3722 --prop 747=3849 --range 736=2:3 --range 737=60:
```

## Phone numbers and sessions

tap.az hides the number on the ad (`+994 •••`). `--phones` (or the `phones` command) gets the full number through tap.az's `createCall` mechanism, the same request the site sends when you press "show number".

Most of the time this works directly. Under heavy use tap.az may require an anonymous browser session. In that case:

```bash
pip install ".[browser]" && playwright install chromium
tap-scraper mint-session --save tap_session.txt
export TAP_SESSION_FILE=tap_session.txt
tap-scraper newest -n 100 -p
```

Important: the cookie is bound to your IP address. If you use a proxy, run `mint-session` with the same `--proxy` and keep using the same (sticky) IP. Behind a TLS intercepting proxy (corporate networks) use `mint-session --insecure`.

For shop ads the shop's public phones are always in `shop.phones`, no session needed.

## REST API

```bash
tap-scraper serve --host 0.0.0.0 --port 8000
```

Swagger docs: `http://localhost:8000/docs`

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Server status |
| `GET` | `/ads/{id}` | Ad by id (`?phones=true`, `?raw=true`) |
| `GET` | `/ad?url=...` | Ad by tap.az link |
| `POST` | `/ads` | Batch: `{"refs": ["47553617", "https://tap.az/elanlar/..."], "phones": false}`, up to 2000 |
| `GET` | `/newest?limit=10` | Newest ads (`phones` and filters) |
| `GET` | `/newest/ids?limit=10` | Ids of the newest ads |
| `GET` | `/search` | Search (`q`, `sort`, `limit`, `offset`, `phones` and filters) |
| `GET` | `/count` | Number of ads matching the filters |
| `GET` | `/phones/{id}` | Full phone numbers |
| `GET` | `/related/{id}` | Similar ads |
| `GET` | `/shop?ref=...` | By shop link or slug: shop info, ad count and every ad id |
| `GET` | `/shops/{slug}` | Same, with the slug in the path (filters work too) |
| `GET` | `/shops/{slug}/ads` | Every ad of the shop with full data (`phones`) |
| `GET` | `/shops?search=...` | List of shops |
| `GET` | `/categories` | Categories (`?tree=true` for a tree) |
| `GET` | `/categories/{category}/properties` | Category properties |
| `GET` | `/regions` | Regions |

Examples:

```bash
curl "http://localhost:8000/ads/47553617?phones=true"
curl "http://localhost:8000/ad?url=https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617"
curl "http://localhost:8000/newest?limit=10&category=cars&region=baku"
curl "http://localhost:8000/search?q=iphone%2015&category=phones&price_max=1500&sort=price-asc&limit=20"
curl "http://localhost:8000/count?category=menziller&prop=740%3D3722&range=736%3D2%3A3"
curl "http://localhost:8000/shop?ref=https://tap.az/shops/mebel_evimiz"
curl "http://localhost:8000/shops/mebel_evimiz/ads"
curl -X POST http://localhost:8000/ads -H "Content-Type: application/json" -d '{"refs":["47553617"],"phones":true}'
```

**API key.** When `TAP_API_KEY` is set, every request except `/health` needs an `X-API-Key` header:

```bash
TAP_API_KEY=secret tap-scraper serve
curl -H "X-API-Key: secret" "http://localhost:8000/newest?limit=5"
```

## Use as a Python library

```python
from tap_scraper import SearchFilter, TapClient

client = TapClient(delay=0.5)

ad = client.get_ad("https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617", phones=True)
print(ad.title, ad.price, ad.region, ad.properties, ad.phones)

for item in client.newest(limit=10):
    print(item.id, item.title, item.price)

f = SearchFilter(keywords="iphone 15", category="phones", region="baku", price_max=1500)
for item in client.iter_search(f, sort="price-asc", limit=100):
    print(item.id, item.price, item.seller_type)

f = SearchFilter(category="menziller", props=["740=3722"], ranges=["736=2:3"])
print(client.count(f))
```

## Output example

```json
{
  "id": "47553617",
  "url": "https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617",
  "title": "4-otaqlı yeni tikili, Ağ şəhər, 121 m²",
  "description": "Şəhərin ən yeni möhtəşəm şəhərciyi olan Ağ Şəhərdə yerləşən...",
  "price": 550000.0,
  "currency": "AZN",
  "region": "Bakı",
  "category": "Mənzillər",
  "category_id": "635",
  "category_path": "elanlar/dasinmaz-emlak/menziller",
  "parent_category": "Daşınmaz əmlak",
  "properties": {
    "Elan növü": "Satılır",
    "Binanın tipi": "Yeni tikili",
    "Sahə, m²": "121",
    "Otaq sayı": "4",
    "Yerləşmə yeri": "Ağ şəhər"
  },
  "property_list": [
    {"id": "740", "name": "Elan növü", "value": "Satılır", "type": "CollectionProperty"},
    {"id": "736", "name": "Otaq sayı", "value": "4", "type": "RangeProperty"}
  ],
  "seller_name": "Hüseyn",
  "seller_type": "private",
  "contact_type": "CALLS_AND_MESSAGES",
  "user_id": "15678669",
  "shop": null,
  "phones": ["+994 55 123 45 67"],
  "views": 320,
  "status": "APPROVED",
  "kinds": [],
  "is_vip": false,
  "is_premium": false,
  "updated_at": "2026-11-28T16:08:18+04:00",
  "expires_at": null,
  "vipped_until": null,
  "images": ["https://tap.azstatic.com/uploads/full/2026%2F05%2F02%2F...jpg"]
}
```

`seller_type` is `private` or `shop`. For shop ads the `shop` field holds the name, slug, link, address and phones.

## Environment variables

| Variable | Description | Default |
|---|---|---|
| `TAP_PROXY` | HTTP(S) proxy URL | empty |
| `TAP_SESSION` | `_tapaz_session` cookie | empty |
| `TAP_SESSION_FILE` | File holding the cookie | empty |
| `TAP_API_KEY` | REST API key | empty (no key) |
| `TAP_TIMEOUT` | Request timeout (seconds) | `30` |
| `TAP_RETRIES` | Retry count | `3` |
| `TAP_DELAY` | Delay between requests (seconds) | `0` |
| `TAP_WORKERS` | Parallel requests inside the API | `4` |
| `TAP_MAX_LIMIT` | Maximum `limit` in the API | `500` |
| `TAP_USER_AGENT` | Custom User-Agent | Chrome Android |

## Docker

```bash
docker build -t tap-az-scraper .
docker run -p 8000:8000 -e TAP_API_KEY=secret tap-az-scraper
docker run --rm tap-az-scraper newest -n 5
```

## Tests

```bash
pip install ".[dev]"
pytest
```

The tests run fully offline.

## FAQ

**How do I download tap.az ads?**
`tap-scraper newest -n 1000 -f csv -o tap.csv` writes the latest 1000 ads to a CSV file you can open in Excel. Add `-c` for one category.

**How do I extract data from a tap.az link?**
`tap-scraper get https://tap.az/elanlar/.../ID`, or `GET /ad?url=...` on the API.

**How do I see the hidden number (`•••`)?**
With the `--phones` flag. Details: [Phone numbers and sessions](#phone-numbers-and-sessions).

**Only real estate, only cars?**
`-c real-estate`, `-c cars` or any category slug (`menziller`, `heyet-evleri`, `avtomobiller`).

**Will it break when the site design changes?**
No. It uses the tap.az GraphQL API, not the HTML.

**Can it fetch deleted ads?**
tap.az removes expired ads, so only ads still on the site are available. To keep history, fill your own database with the `watch` command.

## Legal notice

This project is not affiliated with or endorsed by tap.az. Use it responsibly: respect the site's terms of use and the personal data laws of the Republic of Azerbaijan, do not overload the servers (`--delay`), and do not redistribute personal data such as phone numbers without a lawful purpose.

## License

**tap-az-scraper Attribution License.** Free to use, modify and share, on one condition: **crediting the author is mandatory.**

If you use this code (in whole or in part, modified or not) in any project, product, website, application, API, bot, research work or published dataset, you must credit the author in a visible place (README, documentation, "About" page, website footer or dataset description):

```markdown
Powered by [tap-az-scraper](https://github.com/qiyascc/tap-az-scraper) by [qiyascc](https://github.com/qiyascc)
```

Use without credit is **not permitted** and automatically terminates the license. Use without attribution requires written permission from the author. Full text: [LICENSE](LICENSE), ready made credit snippets: [NOTICE](NOTICE).

---

**Keywords:** tap.az scraper, tap az scraper, tap.az parser, tap.az API, tap az ads, scraper azerbaijan, azerbaijan classifieds scraper, tap.az phone number, Baku classifieds, cars Azerbaijan, apartments Baku, Python web scraping, REST API
