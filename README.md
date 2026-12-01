<div align="center">

# tap.az scraper

**Azərbaycanın ən böyük elan saytı üçün sürətli və tam tap.az scraper: CLI və REST API**

![python](https://img.shields.io/badge/python-3.9%2B-blue)
![license](https://img.shields.io/badge/license-Attribution%20Required-orange)

**Azərbaycanca** | [English](README.en.md)

</div>

`tap-az-scraper` [tap.az](https://tap.az) saytındakı istənilən elanı (daşınmaz əmlak, avtomobil, telefon, elektronika, ev əşyaları, iş elanları, xidmətlər və s.) strukturlaşdırılmış JSON, JSON Lines və ya CSV formatında çıxaran açıq mənbəli Python alətidir. Elanı **linki və ya ID nömrəsi** ilə, **ən yeni N elanı**, **açar söz və filtrlərlə axtarışı**, **mağaza profillərini** və **tam telefon nömrələrini** bir əmrlə və ya bir HTTP sorğusu ilə əldə edə bilərsiniz.

HTML parse etmək əvəzinə tap.az saytının özünün istifadə etdiyi GraphQL API ilə işləyir: sayt dizaynı dəyişəndə sınmır, bir sorğuda 50 tam elan qaytarır və bütün sahələr dəqiqdir. tap.az elanda nömrənin son rəqəmlərini gizlədir; scraper tam nömrəni saytın "nömrəni göstər" düyməsinin istifadə etdiyi eyni mexanizmlə alır.

## Mündəricat

- [İmkanlar](#imkanlar)
- [Quraşdırma](#quraşdırma)
- [Sürətli başlanğıc](#sürətli-başlanğıc)
- [CLI əmrləri](#cli-əmrləri)
- [Filtrlər](#filtrlər)
- [Telefon nömrələri və sessiya](#telefon-nömrələri-və-sessiya)
- [REST API](#rest-api)
- [Python kitabxanası kimi](#python-kitabxanası-kimi)
- [Çıxış nümunəsi](#çıxış-nümunəsi)
- [Mühit dəyişənləri](#mühit-dəyişənləri)
- [Docker](#docker)
- [Tez verilən suallar](#tez-verilən-suallar)
- [Hüquqi qeyd](#hüquqi-qeyd)

## İmkanlar

- **Link və ya ID ilə elan**: `https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617` və ya sadəcə `47553617`
- **Ən yeni elanlar**: `newest -n 10` ilə bütün saytda və ya istənilən kateqoriyada son elanlar
- **Açar sözlə axtarış**: `-q "iphone 15"`, `-q "bmw e60"`
- **Filtrlər**: kateqoriya, region, qiymət aralığı, fərdi satıcı və ya mağaza, VIP və premium elanlar, istifadəçi, kateqoriyaya xas xüsusiyyətlər (otaq sayı, sahə, elan növü, binanın tipi, marka, il və s.)
- **Sıralama**: ən yeni, qiymət artan/azalan, VIP, təsadüfi
- **Tam telefon nömrələri**: `--phones` bayrağı və ya `phones` əmri, `+994 55 123 45 67` formatında
- **Tam məlumat**: başlıq, təsvir, qiymət, region, kateqoriya, bütün xüsusiyyətlər, satıcı adı, fərdi və ya mağaza, mağaza məlumatları, baxış sayı, VIP və premium statusu, yenilənmə tarixi, bütün şəkillər
- **Mağazalar**: mağaza profili (ünvan, telefonlar, iş saatları, koordinatlar); `https://tap.az/shops/mebel_evimiz` linki və ya sadəcə `mebel_evimiz` ilə elan sayı, bütün ID-lər və ya bütün elanlar
- **Oxşar elanlar**: `related` əmri
- **Dərin səhifələmə**: `--offset` ilə on minlərlə nəticə arasında istənilən yerə keçid
- **Canlı izləmə**: `watch` yeni elanları real vaxtda JSON Lines kimi axıdır
- **Arayış siyahıları**: bütün kateqoriyalar (127), regionlar (76), kateqoriya xüsusiyyətləri
- **REST API**: FastAPI üzərində, avtomatik Swagger sənədləri (`/docs`), istəyə görə API açarı
- **Çıxış formatları**: JSON, JSON Lines, CSV (Excel üçün)
- **Etibarlılıq**: 403, 429 və 5xx cavablarında avtomatik təkrar cəhd, sorğular arası gecikmə, proxy dəstəyi

## Quraşdırma

Python 3.9 və ya daha yeni versiya lazımdır.

```bash
git clone https://github.com/qiyascc/tap-az-scraper.git
cd tap-az-scraper
pip install ".[api]"
```

| Paket | Nə üçün |
|---|---|
| `pip install .` | Yalnız CLI və Python kitabxanası |
| `pip install ".[api]"` | REST API ilə birlikdə |
| `pip install ".[browser]"` və `playwright install chromium` | `mint-session` əmri üçün (istəyə görə) |

Quraşdırmadan sonra `tap-scraper` əmri hazırdır. Alternativ olaraq `python -m tap_scraper` də işləyir.

## Sürətli başlanğıc

```bash
tap-scraper get https://tap.az/elanlar/dasinmaz-emlak/menziller/47553617

tap-scraper get 47553617 --phones

tap-scraper newest -n 10

tap-scraper newest -n 20 -c real-estate -r baku -p -f csv -o emlak.csv

tap-scraper search -q "iphone 15" -c phones --price-max 1500 --sort price-asc -n 100

tap-scraper count -c avtomobiller -r baku

tap-scraper serve --port 8000
```

## CLI əmrləri

| Əmr | Təsvir |
|---|---|
| `get LINK_OR_ID ...` | Bir və ya bir neçə elanın tam məlumatı |
| `newest -n N` | Ən yeni N elan |
| `search` | Açar söz, filtr və sıralama ilə axtarış |
| `ids -n N` | Yalnız elan ID nömrələri (`-n 0` hamısı) |
| `count` | Filtrə uyğun aktiv elan sayı |
| `phones LINK_OR_ID ...` | Tam telefon nömrələri |
| `categories` | Bütün kateqoriyalar (ID, slug, yol) |
| `regions` | Region ID və adları |
| `properties KATEQORİYA` | Kateqoriyanın filtrlənə bilən xüsusiyyətləri |
| `shop LINK_VƏ_YA_SLUG` | Mağaza profili, bütün elan ID-ləri (`--ids`) və ya bütün elanları (`--ads`) |
| `shops` | Mağazaların siyahısı |
| `related LINK_OR_ID` | Oxşar elanlar |
| `watch` | Yeni elanları real vaxtda izləmək |
| `mint-session` | Brauzerlə `_tapaz_session` cookie almaq |
| `serve` | REST API serverini işə salmaq |

### Ümumi bayraqlar

Bu bayraqlar əmrdən **əvvəl** yazılır, məsələn `tap-scraper --delay 1 newest -n 50`.

| Bayraq | Təsvir | Standart |
|---|---|---|
| `--proxy URL` | HTTP(S) proxy, məsələn `http://user:pass@host:port` | `TAP_PROXY` |
| `--session COOKIE` | Telefon üçün `_tapaz_session` cookie | `TAP_SESSION` |
| `--timeout SAN` | Sorğu vaxt limiti | `30` |
| `--retries N` | 403, 429, 5xx zamanı təkrar cəhd sayı | `3` |
| `--delay SAN` | Sorğular arası minimum gecikmə | `0` |
| `-v`, `-vv` | Ətraflı log | |
| `-V` | Versiya | |

### Çıxış bayraqları

| Bayraq | Təsvir |
|---|---|
| `-f json\|jsonl\|csv` | Çıxış formatı (standart `json`) |
| `-o FAYL` | Nəticəni fayla yaz |
| `--compact` | JSON-u bir sətirdə yaz |

### `get`

```bash
tap-scraper get 47553617
tap-scraper get https://tap.az/elanlar/neqliyyat/avtomobiller/123456 47553617 -p
tap-scraper get -i linkler.txt -w 8 -f jsonl -o elanlar.jsonl
cat linkler.txt | tap-scraper get -i - -f csv > elanlar.csv
tap-scraper get 47553617 --raw
```

| Bayraq | Təsvir |
|---|---|
| `-p`, `--phones` | Tam telefon nömrələrini də gətir |
| `-i FAYL` | Link və ya ID siyahısını fayldan oxu (`-` stdin deməkdir) |
| `-w N` | Paralel sorğu sayı (standart 4) |
| `--raw` | tap.az API obyektini olduğu kimi çap et |

### `newest` və `search`

```bash
tap-scraper newest
tap-scraper newest -n 50 -c avtomobiller -r baku -p
tap-scraper search -q "playstation 5" --seller private -s price-asc -n 30
tap-scraper search -c real-estate --kind vip -n 100 -f csv -o vip.csv
tap-scraper search -c menziller --offset 5000 -n 1000 -f jsonl -o hisse2.jsonl
```

| Bayraq | Təsvir |
|---|---|
| `-n N` | Neçə elan (`newest` üçün 10, `search` üçün 50) |
| `-p` | Tam telefonlarla |
| `-s` | `newest`, `price-asc`, `price-desc`, `vip`, `random` (yalnız `search`) |
| `--offset N` | İlk N nəticəni ötür (yalnız `search` və `ids`) |

### `shop` və `related`

```bash
tap-scraper shop sumqayit_house
tap-scraper shop https://tap.az/shops/sumqayit_house -n 50 -f json -o magaza.json
tap-scraper shop https://tap.az/shops/mebel_evimiz --ids
tap-scraper shop mebel_evimiz --ads -f csv -o mebel.csv
tap-scraper shop mebel_evimiz --ids --price-max 1000
tap-scraper shops --search mebel
tap-scraper related 47553617 -n 20
```

### `watch`

Yeni elan çıxan kimi onu stdout-a JSON Lines kimi yazır. Telegram botları, bildirişlər və öz bazanızı doldurmaq üçün idealdır.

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
tap-scraper ids -n 0 -c menziller > butun_menzil_idleri.txt
tap-scraper count -q "iphone" -r baku
```

## Filtrlər

`newest`, `search`, `ids`, `count`, `watch` əmrlərində və REST API-də eyni filtrlər var.

| CLI bayrağı | API parametri | Təsvir |
|---|---|---|
| `-q`, `--keywords` | `q` | Açar söz |
| `-c`, `--category` | `category` | Kateqoriya ID, slug (`menziller`), yol, tap.az linki və ya ad (aşağıda) |
| `-r`, `--region` | `region` | Region ID və ya ad: `baku`, `ganja`, `sumqayit`, `xirdalan`, `mingachevir`, `lankaran`, `sheki`, `gabala`, `nakhchivan`, `shirvan` və ya istənilən region adı |
| `--price-min`, `--price-max` | `price_min`, `price_max` | Qiymət aralığı (AZN) |
| `--seller private\|shop` | `seller` | Yalnız fərdi satıcılar və ya yalnız mağazalar |
| `--kind vip\|premium\|bumped` | `kind` | Yalnız VIP, premium və ya irəli çəkilmiş elanlar |
| `--user ID` | `user_id` | Bir istifadəçinin elanları |
| `--prop ID=SEÇİM` | `prop` | Siyahı xüsusiyyəti, məsələn `740=3722` (Satılır) |
| `--range ID=MIN:MAX` | `range` | Aralıq xüsusiyyəti, məsələn `736=2:3` (2-3 otaq), `737=50:` (50 m² və yuxarı) |
| `--bool ID=yes\|no` | `bool` | Bəli/xeyr xüsusiyyəti |
| `--text ID=MƏTN` | `text` | Mətn xüsusiyyəti |

Kateqoriya adları: `real-estate`, `cars`, `transport`, `phones`, `electronics`, `home`, `appliances`, `services`, `jobs`, `animals`, `kids`, `personal`, `hobby`, `business`, `numbers`, `parts`. Bütün siyahı: `tap-scraper categories`.

**Xüsusiyyət filtrləri necə tapılır.** `tap-scraper properties menziller` hər xüsusiyyətin ID-sini və seçimlərini göstərir (qısa şəkildə):

```text
740  Elan növü      CollectionProperty   3722 Satılır, 3724 Kirayə verilir
747  Binanın tipi   CollectionProperty   3849 Yeni tikili, 3850 Köhnə tikili
737  Sahə, m²       RangeProperty
736  Otaq sayı      RangeProperty
```

Nümunə: Bakıda satılan, yeni tikili, 2-3 otaqlı, 60 m²-dən böyük mənzillər:

```bash
tap-scraper search -c menziller -r baku --prop 740=3722 --prop 747=3849 --range 736=2:3 --range 737=60:
```

## Telefon nömrələri və sessiya

tap.az elanda nömrəni gizlədir (`+994 •••`). `--phones` (və ya `phones` əmri) tam nömrəni tap.az-ın `createCall` mexanizmi ilə alır, yəni saytda "nömrəni göstər" düyməsinə basanda baş verən eyni sorğu ilə.

Əksər hallarda bu birbaşa işləyir. Çox sorğu göndərəndə tap.az anonim brauzer sessiyası tələb edə bilər. Bu halda:

```bash
pip install ".[browser]" && playwright install chromium
tap-scraper mint-session --save tap_session.txt
export TAP_SESSION_FILE=tap_session.txt
tap-scraper newest -n 100 -p
```

Vacib: cookie IP ünvanına bağlıdır. Proxy istifadə edirsinizsə, `mint-session` əmrini də eyni `--proxy` ilə işə salın və eyni (sticky) IP ilə davam edin. Araya TLS yoxlayan proxy (korporativ şəbəkə) qoyulubsa `mint-session --insecure` istifadə edin.

Mağaza elanlarında mağazanın açıq telefonları `shop.phones` sahəsində sessiyasız da gəlir.

## REST API

```bash
tap-scraper serve --host 0.0.0.0 --port 8000
```

Swagger sənədləri: `http://localhost:8000/docs`

| Metod | Yol | Təsvir |
|---|---|---|
| `GET` | `/health` | Server vəziyyəti |
| `GET` | `/ads/{id}` | ID ilə elan (`?phones=true`, `?raw=true`) |
| `GET` | `/ad?url=...` | tap.az linki ilə elan |
| `POST` | `/ads` | Toplu: `{"refs": ["47553617", "https://tap.az/elanlar/..."], "phones": false}`, 2000-ə qədər |
| `GET` | `/newest?limit=10` | Ən yeni elanlar (`phones` və filtrlər) |
| `GET` | `/newest/ids?limit=10` | Ən yeni elanların ID nömrələri |
| `GET` | `/search` | Axtarış (`q`, `sort`, `limit`, `offset`, `phones` və filtrlər) |
| `GET` | `/count` | Filtrə uyğun elan sayı |
| `GET` | `/phones/{id}` | Tam telefon nömrələri |
| `GET` | `/related/{id}` | Oxşar elanlar |
| `GET` | `/shop?ref=...` | Mağaza linki və ya slug ilə: mağaza məlumatı, elan sayı və bütün elan ID-ləri |
| `GET` | `/shops/{slug}` | Eyni, yolda slug ilə (filtrlər də işləyir) |
| `GET` | `/shops/{slug}/ads` | Mağazanın bütün elanları tam məlumatla (`phones`) |
| `GET` | `/shops?search=...` | Mağazaların siyahısı |
| `GET` | `/categories` | Kateqoriyalar (`?tree=true` ağac şəklində) |
| `GET` | `/categories/{kateqoriya}/properties` | Kateqoriya xüsusiyyətləri |
| `GET` | `/regions` | Regionlar |

Nümunələr:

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

**API açarı.** `TAP_API_KEY` mühit dəyişəni təyin olunarsa, bütün sorğular `X-API-Key` başlığı tələb edir (`/health` istisna):

```bash
TAP_API_KEY=gizli tap-scraper serve
curl -H "X-API-Key: gizli" "http://localhost:8000/newest?limit=5"
```

## Python kitabxanası kimi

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

## Çıxış nümunəsi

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

`seller_type`: `private` (fərdi satıcı) və ya `shop` (mağaza). Mağaza elanlarında `shop` sahəsi ad, slug, link, ünvan və telefonları saxlayır.

## Mühit dəyişənləri

| Dəyişən | Təsvir | Standart |
|---|---|---|
| `TAP_PROXY` | HTTP(S) proxy URL | boş |
| `TAP_SESSION` | `_tapaz_session` cookie | boş |
| `TAP_SESSION_FILE` | Cookie saxlanan fayl | boş |
| `TAP_API_KEY` | REST API açarı | boş (açarsız) |
| `TAP_TIMEOUT` | Sorğu vaxt limiti (saniyə) | `30` |
| `TAP_RETRIES` | Təkrar cəhd sayı | `3` |
| `TAP_DELAY` | Sorğular arası gecikmə (saniyə) | `0` |
| `TAP_WORKERS` | API daxilində paralel sorğu sayı | `4` |
| `TAP_MAX_LIMIT` | API-də maksimum `limit` | `500` |
| `TAP_USER_AGENT` | Xüsusi User-Agent | Chrome Android |

## Docker

```bash
docker build -t tap-az-scraper .
docker run -p 8000:8000 -e TAP_API_KEY=gizli tap-az-scraper
docker run --rm tap-az-scraper newest -n 5
```

## Testlər

```bash
pip install ".[dev]"
pytest
```

Testlər şəbəkəyə çıxmadan işləyir.

## Tez verilən suallar

**tap.az elanlarını necə yükləyim?**
`tap-scraper newest -n 1000 -f csv -o tap.csv` son 1000 elanı Excel ilə açıla bilən CSV faylına yazır. Bir kateqoriya üçün `-c` əlavə edin.

**tap.az linkindən məlumatı necə çıxarım?**
`tap-scraper get https://tap.az/elanlar/.../ID` və ya API ilə `GET /ad?url=...`.

**Gizli nömrəni (`•••`) necə görüm?**
`--phones` bayrağı ilə. Ətraflı: [Telefon nömrələri və sessiya](#telefon-nömrələri-və-sessiya).

**Yalnız daşınmaz əmlak, yalnız avtomobil?**
`-c real-estate`, `-c cars` və ya istənilən kateqoriya slug-ı (`menziller`, `heyet-evleri`, `avtomobiller`).

**Sayt dizaynı dəyişəndə işləməyi dayandıracaq?**
Xeyr. Scraper HTML yox, tap.az saytının öz GraphQL API-si ilə işləyir.

**Silinmiş elanları gətirə bilərmi?**
tap.az müddəti bitmiş elanları silir, ona görə yalnız saytda hələ mövcud olan elanlar əlçatandır. Tarixçə saxlamaq üçün `watch` əmri ilə öz bazanızı doldurun.

## Hüquqi qeyd

Bu layihə tap.az ilə əlaqəli deyil və onun tərəfindən dəstəklənmir. Alətdən məsuliyyətlə istifadə edin: saytın istifadə şərtlərinə və Azərbaycan Respublikasının fərdi məlumatlar haqqında qanunvericiliyinə əməl edin, serverə həddən artıq yük verməyin (`--delay`), telefon nömrələri kimi şəxsi məlumatları qanuni məqsəd olmadan yaymayın.

## Lisenziya

**tap-az-scraper Attribution License.** Pulsuz istifadə, dəyişdirmə və paylaşma olar, ancaq bir şərtlə: **müəllifə kredit vermək məcburidir.**

Bu kodu (tam və ya qismən, dəyişdirilmiş və ya olduğu kimi) hər hansı layihədə, məhsulda, saytda, tətbiqdə, API-də, botda, tədqiqatda və ya dərc olunan datasetdə istifadə edirsinizsə, görünən yerdə (README, sənədlər, "Haqqında" səhifəsi, saytın footer hissəsi və ya datasetin təsviri) müəllifi qeyd etməlisiniz:

```markdown
Powered by [tap-az-scraper](https://github.com/qiyascc/tap-az-scraper) by [qiyascc](https://github.com/qiyascc)
```

Kredit verilmədən istifadə **qadağandır** və lisenziya hüquqları avtomatik olaraq ləğv olunur. Kreditsiz istifadə üçün müəllifdən yazılı icazə lazımdır. Tam mətn: [LICENSE](LICENSE), hazır kredit nümunələri: [NOTICE](NOTICE).

---

**Açar sözlər:** tap.az scraper, tap az scraper, tap.az parser, tap.az API, tap az elanlar, scraper azerbaijan, azerbaijan classifieds scraper, tap.az telefon nömrəsi, Bakı elanları, avtomobil elanları, mənzil elanları, Python web scraping, REST API
