# dabidabi — SQLite engine for KutAI

> **Standalone.** Split from the [KutAI](https://github.com/msakirc/kutai) monorepo (`packages/db/`), where it is developed. It does not need the KutAI app; its test suite passes with only its declared dependencies installed.

> Named in the house style (Yaşar Usta, Fatih Hoca, …). `dabidabi` is the layer
> nobody thinks about until the writes stop landing.

[English](#english) · [Türkçe](#türkçe)

<a id="english"></a>

## Purpose

dabidabi owns KutAI's SQLite layer: one long-lived aiosqlite connection (WAL,
autocommit), per-mission transaction-lock sharding so one mission's slow write does not
block another's, schema creation and migrations (`init_db`), and the shared query
helpers that every package and the app use to read and write the database.

It used to live inside the app as `src/infra/db.py`, so every package that touched the
DB had to `import src.infra.db`, and none of them could be installed without the app.
Moving the engine into its own package removed that reach-back: a package depends on
`dabidabi`, not on `src/`.

It does NOT own every domain's schema forever. Domain tables (the model registry, cost
ledger, …) move into their owning packages over time and plug in through
`register_schema`. dabidabi keeps the connection, lock and migration machinery and the
generic query layer.

## Install

```bash
pip install "dabidabi @ git+https://github.com/msakirc/dabidabi.git"
```

Requires Python 3.10+. Sibling KutAI packages are installed from their own repositories.

## Quick start

`DB_PATH` must be an absolute path, from the environment, a `.env` file, or
`configure()`.

```python
import asyncio

import dabidabi


async def main():
    # DB_PATH (absolute) comes from the environment / .env, or set it explicitly:
    # dabidabi.configure("/abs/path/kutai.db")
    await dabidabi.init_db()                    # create schema + run migrations
    db = await dabidabi.get_db()                # shared aiosqlite connection (WAL)
    async with db.execute("PRAGMA journal_mode") as cur:
        print((await cur.fetchone())[0])        # wal
    async with db.execute("SELECT count(*) FROM sqlite_master WHERE type='table'") as cur:
        print((await cur.fetchone())[0], "tables")
    await dabidabi.close_db()


asyncio.run(main())
```

## Public API (selected)

```python
from dabidabi import configure, init_db, get_db, close_db, register_schema, connect_aux
```

| symbol | what it does |
|---|---|
| `configure(db_path)` | override the active DB path at runtime (app startup or an embedding host) |
| `await init_db()` | create the core schema, run migrations, then every callback registered with `register_schema` |
| `await get_db()` | the singleton aiosqlite connection (WAL, `isolation_level=None`) |
| `await close_db(checkpoint=True)` | close it on shutdown, optionally checkpointing the WAL |
| `register_schema(name, fn)` | let a package add its own `async fn(db)` DDL to `init_db()` |
| `connect_aux(db_path)` | async context manager for a second connection with the same WAL pragmas and 60 s busy timeout |

Besides these, the module carries the mission/task/cost query helpers the app uses
(`add_mission`, `add_task`, `get_ready_tasks`, `update_task`, …), kept as a
back-compat surface while domains move out. `dabidabi.times` has the DB timestamp
helpers (`db_now`, `to_db`, `DB_FMT`).

## Gotchas

- `DB_PATH` must be absolute; a relative path raises at import. Without the env var it
  falls back to `data/kutai.db` under the repo checkout, which only makes sense in the
  monorepo.
- Installing the package registers a pytest plugin (`pytest11` entry point) that closes
  the shared connection and stops leftover aiosqlite worker threads at session end.
  Without it the interpreter can hang on exit after a test run.
- `pyproject.toml` still declares `fatih_hoca` and `yalayut` because `init_db` calls
  their schema code. That is tracked layering debt (`tests/test_package_layering.py` in
  the monorepo), and it means installing dabidabi pulls in most of the KutAI package set.

## Tests

```powershell
python -m pytest packages/db/tests
```

## In KutAI

Every package that touches the database imports dabidabi directly. The app's old
`src/infra/db.py` is now a `sys.modules` alias of `dabidabi` (the same module object),
so existing `src.infra.db` imports keep working.
Source: [`packages/db/`](https://github.com/msakirc/kutai/tree/main/packages/db) in the
[KutAI monorepo](https://github.com/msakirc/kutai), where this package is developed.

## Status and limitations

- Standalone: it does not import the KutAI app, and its tests pass with only its declared dependencies.
- Version 0.1.0, part of a personal research project. Developed and tested on Windows 11 with Python 3.10; other platforms are untested.
- The core schema is KutAI's (missions, tasks, events, …). It is a reusable engine
  pattern more than a general-purpose ORM.

## License

[PolyForm Strict License 1.0.0](https://github.com/msakirc/kutai/blob/main/LICENSE). Individuals may use it for personal, noncommercial purposes, and so may charities, schools, public research bodies and government institutions. **Companies need written permission**, and nobody may change or redistribute it. For a license, [contact me on GitHub](https://github.com/msakirc).

---
<a id="türkçe"></a>

## Türkçe

> Ev geleneğindeki gibi isimlendirildi (Yaşar Usta, Fatih Hoca, …). Yazımlar durana
> kadar kimsenin aklına gelmeyen katman.

### Amaç

dabidabi KutAI'nin SQLite katmanını yönetir: tek uzun ömürlü aiosqlite bağlantısı
(WAL, autocommit), bir görevin yavaş yazımı diğerini bloklamasın diye görev bazlı
(per-mission) transaction kilidi paylaştırması, şema oluşturma ve migration'lar
(`init_db`) ve tüm paketlerin ve uygulamanın kullandığı ortak sorgu yardımcıları.

Eskiden uygulamanın içinde `src/infra/db.py` olarak duruyordu; DB'ye dokunan her paket
`import src.infra.db` yapmak zorundaydı ve hiçbiri uygulama olmadan kurulamıyordu.
Motoru kendi paketine taşımak bu geri bağımlılığı kaldırdı: bir paket `src/`'ye değil
`dabidabi`'ye bağımlıdır.

Her alanın şemasına sonsuza dek sahip OLMAZ. Alana özgü tablolar (model kaydı, maliyet
defteri, …) zamanla kendi paketlerine taşınır ve `register_schema` ile bağlanır.
dabidabi bağlantı, kilit ve migration mekanizmasını ve genel sorgu katmanını tutar.

### Kurulum

```bash
pip install "dabidabi @ git+https://github.com/msakirc/dabidabi.git"
```

Python 3.10+ gerekir. Kardeş KutAI paketleri kendi depolarından kurulur.

### Hızlı başlangıç

`DB_PATH` mutlak bir yol olmalıdır: ortam değişkeni, `.env` dosyası ya da `configure()`.

```python
import asyncio

import dabidabi


async def main():
    # DB_PATH (absolute) comes from the environment / .env, or set it explicitly:
    # dabidabi.configure("/abs/path/kutai.db")
    await dabidabi.init_db()                    # create schema + run migrations
    db = await dabidabi.get_db()                # shared aiosqlite connection (WAL)
    async with db.execute("PRAGMA journal_mode") as cur:
        print((await cur.fetchone())[0])        # wal
    async with db.execute("SELECT count(*) FROM sqlite_master WHERE type='table'") as cur:
        print((await cur.fetchone())[0], "tables")
    await dabidabi.close_db()


asyncio.run(main())
```

### Genel API (seçme)

```python
from dabidabi import configure, init_db, get_db, close_db, register_schema, connect_aux
```

| sembol | ne yapar |
|---|---|
| `configure(db_path)` | etkin DB yolunu çalışma anında değiştirir (uygulama açılışı ya da gömen bir host) |
| `await init_db()` | çekirdek şemayı kurar, migration'ları çalıştırır, ardından `register_schema` ile kaydedilen her callback'i |
| `await get_db()` | tekil aiosqlite bağlantısı (WAL, `isolation_level=None`) |
| `await close_db(checkpoint=True)` | kapanışta kapatır, isteğe bağlı WAL checkpoint'i yapar |
| `register_schema(name, fn)` | bir paketin kendi `async fn(db)` DDL'ini `init_db()`'ye eklemesini sağlar |
| `connect_aux(db_path)` | aynı WAL ayarları ve 60 sn busy timeout ile ikinci bir bağlantı için async context manager |

Bunların yanında modül, uygulamanın kullandığı mission/task/maliyet sorgu
yardımcılarını (`add_mission`, `add_task`, `get_ready_tasks`, `update_task`, …) alanlar
taşınırken geriye uyumluluk yüzeyi olarak taşır. `dabidabi.times` DB zaman damgası
yardımcılarını (`db_now`, `to_db`, `DB_FMT`) içerir.

### Dikkat Edilecekler

- `DB_PATH` mutlak olmalıdır; göreli bir yol import sırasında hata verir. Ortam
  değişkeni yoksa depo kopyası altındaki `data/kutai.db`'ye düşer; bu yalnızca
  monorepo içinde anlamlıdır.
- Paket kurulunca bir pytest eklentisi (`pytest11` giriş noktası) kaydedilir; oturum
  sonunda paylaşılan bağlantıyı kapatır ve artakalan aiosqlite iş parçacıklarını durdurur.
  O olmadan yorumlayıcı test sonrası çıkışta asılı kalabilir.
- `pyproject.toml` hâlâ `fatih_hoca` ve `yalayut`'u bildiriyor, çünkü `init_db` onların
  şema kodunu çağırıyor. Bu kayıtlı bir katman borcu (monorepo'da
  `tests/test_package_layering.py`) ve dabidabi'yi kurmak KutAI paketlerinin çoğunu getirir.

### Testler

```powershell
python -m pytest packages/db/tests
```

### KutAI içindeki yeri

Veritabanına dokunan her paket dabidabi'yi doğrudan import eder. Uygulamanın eski
`src/infra/db.py` dosyası artık `dabidabi`'nin bir `sys.modules` takma adıdır (aynı
modül nesnesi); mevcut `src.infra.db` import'ları çalışmaya devam eder. Kaynak: [KutAI monorepo](https://github.com/msakirc/kutai)
içinde [`packages/db/`](https://github.com/msakirc/kutai/tree/main/packages/db); paket orada geliştirilir.

### Durum ve sınırlamalar

- Bağımsız: KutAI uygulamasını import etmez; testleri yalnızca bildirilen bağımlılıklarla geçer.
- Sürüm 0.1.0, kişisel bir araştırma projesinin parçası. Windows 11 ve Python 3.10 üzerinde geliştirilip test edildi; diğer platformlar denenmedi.
- Çekirdek şema KutAI'nindir (mission'lar, task'lar, olaylar, …). Genel amaçlı bir ORM'den
  çok yeniden kullanılabilir bir motor kalıbıdır.

### Lisans

[PolyForm Strict License 1.0.0](https://github.com/msakirc/kutai/blob/main/LICENSE). Kişiler bu paketi kişisel ve ticari olmayan amaçlarla kullanabilir. Hayır kurumları, okullar, kamu araştırma kurumları ve devlet kurumları da kullanabilir. **Şirketlerin yazılı izin alması gerekir.** Kimse kodu değiştiremez ya da başkasına dağıtamaz. İzin için [GitHub üzerinden bana ulaşın](https://github.com/msakirc).
