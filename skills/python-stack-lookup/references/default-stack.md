# Standardstak (øjebliksbillede)

Øjebliksbillede fra `jaolind/awesome-python@master` den 2026-12-18. Hvert valg er tjekket mod listens README og "How to choose" og verificeret live på PyPI: seneste version, udgivelsesdato og `requires_python`. Valg, hvor der er tvivl, er også tjekket med websøgning. Brug filen som tjekliste og som reserve, når opslaget ikke kan køre live. **Den live liste vinder altid ved uenighed.** Slå op med `lookup.py show "<Kategori>"` eller `lookup.py where <navn>`.

Sådan læses tabellerne: *Valg* er listens valg i den almindelige situation. *Alternativ* er listens valg i en anden situation, og hvornår den gælder. *Kategori* er stedet på listen, hvor du slår op. Valg markeret *(ikke på listen)* er egne vurderinger, fordi listen ikke dækker behovet. ⚠ betyder, at der ikke er kommet en udgivelse i over 18 måneder (listen beholder dem bevidst, men hold øje).

**Python-version:** Brug CPython 3.13 som standard (`uv python pin 3.13`). Alle valg herunder installerer på 3.13. På 3.14 mangler nogle stadig deklareret understøttelse, f.eks. crewai, crawl4ai og dele af AI-stakken, og ansible kræver mindst 3.13.

## 1. Fundament (i alle nye projekter)

| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| Projekt, afhængigheder, venv og Python-versioner | `uv` (`uv init`, `uv add`, `uv python pin`) | `poetry` kun i projekter, der allerede bruger Poetry; `conda` ved ikke-Python-biblioteker; `mise` + uv når repoet også låser andre sprogs runtimes | Package Management, Environment Management |
| Lint og formatering | `ruff` | `black` kun i kodebaser, der allerede er formateret med Black | Code Analysis |
| Sikkerhedslint af egen kode | `ruff` med `extend-select = ["S"]` (flake8-bandit-reglerne) | `bandit`, når du skal bruge baseline-rapporter eller severity-profiler | Code Analysis |
| Typetjek | `ty` (fra Ruffs udviklere; stabil 1.x siden december 2026) | `mypy` når koden bruger mypy-plugins, eller når du vil have den mest gennemprøvede; Pylance/Pyright i VS Code under alle omstændigheder | Code Analysis |
| Tjek ved hvert commit | `pre-commit` (kører ruff, ty og betterleaks) | `prek` (ikke på listen) som hurtigere drop-in | Code Analysis |
| Test | `pytest` + `hypothesis` | `tox` (med tox-uv) når et bibliotek skal testes på flere Python-versioner | Testing |
| Coverage | `coverage` | | Testing |
| Mocks i test | `unittest.mock`; `time-machine` til tid; `responses` til Requests; `vcrpy` til at optage og afspille HTTP, også fra httpx2 | `respx` kun til ældre kode på httpx, fordi respx ikke kan opsnappe httpx2 | Testing |
| Async-test | `anyio`'s pytest-plugin eller `pytest-asyncio` *(ikke på listen)* | | |
| Testdata | `faker`; `polyfactory` til typede klasser | `factory-boy` til ORM-modeller | Testing |
| Datamodeller og validering | `pydantic` | `msgspec` til hurtig, typet JSON; `dataclasses` (stdlib), når der ikke skal valideres | Data Validation, Serialization |
| Indstillinger fra miljø og `.env` | `pydantic-settings` (bringer selv python-dotenv med) | `dynaconf` ved mange filformater eller miljøsektioner | Configuration Files |
| Logging | `logging` (stdlib) | `structlog` til JSON-logs i deployede services; `loguru` til én færdig logger | Logging |
| Sårbare afhængigheder | `uv audit` (projekter med `uv.lock`; uv kalder den eksperimentel) + uv's cooldown på nye versioner mod ondsindede pakker | `pip-audit` til requirements-filer | Supply Chain Security |
| Hemmeligheder i git | `betterleaks` som pre-commit-hook | | Supply Chain Security |
| Projektskabelon | `copier`: lav én personlig skabelon med fundamentet ovenfor | `cookiecutter` til eksisterende skabeloner | CLI Tools |

## 2. Kernebyggeklodser (når behovet opstår)

| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| TOML / YAML | `tomllib` (stdlib) / `pyyaml` | `tomlkit` når kommentarer skal bevares ved skrivning | File Format Processing |
| JSON | `orjson` | `msgspec` til typede objekter | Serialization |
| Dato og tid | `zoneinfo` (stdlib) | `whenever` til DST-sikker aritmetik; `python-dateutil` til ukendte datoformater og "hver anden tirsdag" | Date and Time |
| Async | `asyncio` (stdlib) | `anyio` til struktureret samtidighed; `concurrent.futures` til CPU-tungt eller blokerende arbejde | Asynchronous Programming |
| Genforsøg | `tenacity` *(ikke på listen)* | `stamina` *(ikke på listen)* til fornuftige standarder. Pak ikke SDK'er ind, der selv laver genforsøg | Functional Programming |
| Iteratorer, småhjælpere | `functools`/`itertools` (stdlib), `more-itertools` | `boltons` til det, stdlib mangler | Functional Programming, Miscellaneous |
| Cache | `cachetools` (hukommelse) | `diskcache` (disk, på tværs af processer); `hishel` (HTTP-svar) | Caching |
| Stier, filovervågning, cloud-filer | `pathlib` (stdlib); `watchfiles` | `watchdog` til hændelser som flyt/åbn/luk; `fsspec` til S3/GCS | File Manipulation |
| Fuzzy matching, slugs, tegnsæt | `rapidfuzz`; `python-slugify`; `charset-normalizer` | `difflib` (stdlib) til små lister | Text Processing |

## 3. Tilvalg efter projekttype

### CLI og terminal
| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| CLI-app | `typer` | `cyclopts` hvis hjælpeteksten skal stå i docstrings; `click` til eksisterende Click-CLI'er; `argparse` til små scripts uden afhængigheder | CLI Development |
| Pænt output, progress | `rich`; `tqdm` | `textual` til en fuldskærms-TUI | CLI Development |

### HTTP, scraping og filer
| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| HTTP-klient | `requests` til synkrone scripts og CLI'er (brug `Session` og altid `timeout=`) | `httpx2` til async-kode, FastAPI, agent- og LLM-apps, HTTP/2 eller én API til sync og async; `aiohttp` til tusindvis af samtidige kald | HTTP Clients |
| Crawling | `scrapy` | `crawl4ai` når sider skal blive til Markdown til en LLM | Web Scraping |
| HTML-parsing | `beautifulsoup4` med `lxml` | `trafilatura` til en artikels hovedtekst | HTML Manipulation, Web Scraping |
| Browserautomatisering | `playwright` | `browser-use` når en AI-agent selv skal finde vej (isolér den, se Faldgruber) | Testing, Web Scraping |
| PDF-tekst, split og flet | `pypdf` | `pymupdf` til tabeller og rendering (AGPL); `docling` til komplekse layouts (tung, isolér den) | File Format Processing |
| Lav PDF'er | `reportlab` | `weasyprint` fra HTML/CSS-templates | File Format Processing |
| Office/PDF til Markdown (LLM) | `markitdown` | `docling` | File Format Processing |
| Excel, Word, PowerPoint | `openpyxl` ⚠; `python-docx` ⚠; `python-pptx` ⚠ | `xlsxwriter` til at skrive nye ark | File Format Processing |
| Markdown til HTML | `markdown-it-py` (kør `nh3` på resultatet ved bruger- eller LLM-tekst) | `mistune` til tekst, dine brugere skriver | File Format Processing |
| Én tabel mellem CSV, JSON og XLSX | `tablib` | `pandas` til egentlig analyse | File Format Processing |
| Billeder | `pillow` | `pyvips` til store billeder og batchjobs | Image Processing |
| Email | `aiosmtplib` fra async-kode | `yagmail` til et Gmail-script; `django-anymail` til Django på en email-tjeneste | Email |

### Web og API
| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| Rent API | `fastapi` (+ `uvicorn`) | `djangorestframework` i et Django-projekt, eller `django-ninja` med type hints og Pydantic; `litestar` | Web APIs |
| Fuld webapp med ORM, admin og login | `django` (+ `django-allauth`, `whitenoise`) | `flask` når du selv vil vælge hver del | Web Frameworks |
| Server | `uvicorn` (ASGI) | `gunicorn` (WSGI); `granian` til begge | Web Servers |
| Login via OAuth/OIDC; JWT | `authlib` (Flask/FastAPI); `pyjwt` | `django-allauth` i Django. Authlib dækker selv JWT, så pyjwt er unødvendig ved siden af | Authentication |
| Hashing af adgangskoder | `pwdlib` *(ikke på listen)* | `bcrypt` *(ikke på listen)*. Django har sin egen | |
| Admin-panel | `sqladmin` (FastAPI + SQLAlchemy) | `django-unfold` i Django | Admin Panels |
| Templates | `jinja2` | | Template Engines |
| WebSockets | `websockets` | `channels` i Django | WebSocket |
| UI i ren Python | `nicegui` (dashboard eller lille værktøj) | `streamlit` til dataapps; `reflex` til større apps. Vælg ét pr. projekt | GUI Development, Web Frameworks, Data Visualization |
| Sikkerhedsheaders; brugerskrevet HTML | `secure`; `nh3` | Djangos egen middleware i Django | Web Security |
| Blog/indholdssite; CMS | `pelican` (AGPL); `wagtail` | `nikola` til notebooks; `django-cms` | Static Site Generators, CMS |

### Data og baggrundsarbejde
| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| ORM | `sqlalchemy` (+ `alembic` til migrationer) | `sqlmodel` i en FastAPI-app med én klasse til tabel og API-skema; Django ORM i Django | ORM |
| PostgreSQL / SQLite / Redis | `psycopg`; `sqlite3` (stdlib); `redis` | `asyncpg` når rå hastighed i asyncio er afgørende | Database Drivers |
| Analyse-SQL på filer og dataframes | `duckdb` | | Database |
| Vektorer til RAG | `lancedb` | `pgvector` når data allerede ligger i PostgreSQL | Database, Database Drivers |
| Dataframes | `pandas` (udforskning, til statistik og ML) | `polars` til gentagelige pipelines og filer større end hukommelsen | Data Analysis |
| Validering af dataframes | `pandera` | | Data Validation |
| Grafer og dashboards | `matplotlib` (tryk); `plotly` (interaktivt) | `streamlit` til dashboards; `seaborn` til statistiske plots | Data Visualization |
| Notebooks | `notebook` (Jupyter) | `marimo` når notebooken skal gemmes som .py eller serveres som app | Interactive Interpreter |
| ETL ind i en database eller et warehouse | `dlt` | | Data Ingestion / ETL |
| Køer | `celery` | `huey` uden broker (SQLite), godt til soloprojekter; `rq` på eksisterende Redis; `taskiq` i asyncio | Task Queues |
| Planlagte job | `apscheduler` (i en app eller service) | `schedule` til et lille script | Job Schedulers |
| Orkestrering af flows | `prefect` (i sit eget miljø, se Faldgruber) | `dagster` når tabeller og modeller skal genbygges med lineage | Job Schedulers |
| Søgning | `meilisearch` | | Search |
| Parallelt arbejde | `joblib` (én maskine) | `dask` til skalering af pandas/NumPy; `ray` til ML | Distributed Computing |
| Numerik | `numpy` | `numba` når en løkke ikke kan vektoriseres | Science |

### AI og ML
| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| Agent-framework og LLM-kald | `pydantic-ai` (`pydantic-ai-slim[<udbyder>]` for et let install) | `langgraph` til eksplicit tilstand og lange forløb; `claude-agent-sdk` eller `openai-agents` når du er bundet til én leverandør | AI and Agents |
| Struktureret output uden værktøjer | `instructor` | Spring den over, når pydantic-ai er med: `output_type` dækker det samme | AI and Agents |
| RAG over egne data | `llama-index` | | AI and Agents |
| MCP-server | `fastmcp` | `mcp` til kontrol på protokolniveau | AI and Agents |
| Lokale modeller | `ollama` | `llama-cpp-python` til GGUF-filer; `mlx-lm` på Apple Silicon | AI and Agents |
| Embeddings og reranking | `sentence-transformers` | `transformers` til andre prætrænede modeller | AI and Agents |
| Langtidshukommelse for agenter | `mem0ai` | `openviking` | AI and Agents |
| Kør AI-skrevet kode uden container | `pydantic-monty` | En container, når koden skal bruge filer, netværk eller pakker | AI and Agents |
| Tracing og evaluering af LLM-apps | `logfire` | `mlflow` | Logging, Machine Learning |
| Prompt-optimering | `dspy` | | AI and Agents |
| Klassisk ML | `scikit-learn` | `lightgbm`/`xgboost`/`catboost` til boostede træer; `optuna` til tuning | Machine Learning |
| Deep learning | `torch` | `jax` | Deep Learning |
| NLP | `spacy` | `stanza` når nøjagtighed betyder mere end fart | Natural Language Processing |
| Computer vision; OCR | `opencv-python`; `pytesseract` ⚠ | `ultralytics` til egne modeller; `paddleocr` til støjende scanninger | Computer Vision |
| Tale til tekst | `faster-whisper` | | AI and Agents |

### Levering og drift
| Behov | Valg | Alternativ, og hvornår | Kategori |
|---|---|---|---|
| Fejl fra produktion | `sentry-sdk` | `logfire` | DevOps Tools |
| Serveropsætning og deploy | `ansible` (kræver mindst Python 3.13) | `pyinfra` i Python til både opsætning og deploy; `fabric` til SSH-kommandoer | DevOps Tools |
| Kryptering og signering | `cryptography` (Fernet) | `pynacl` til public-key; `itsdangerous` til signerede links og cookies | Cryptography |
| Backup | `borgbackup` (gem en kopi af nøglen) | | DevOps Tools |
| Selvstændig exe | `pyinstaller` (GPL med bundling-undtagelse) | `nuitka` til kompileret kode (AGPL) | Distribution |
| Desktop-GUI | `PySide6` | `tkinter` uden installation; `nicegui` i browseren | GUI Development |
| Dokumentationssite | `zensical` | `sphinx` til API-reference; `mkdocs-material` til eksisterende MkDocs; `pdoc` til en ren API-reference | Documentation |
| Privat pakkeindeks | `pypiserver` | `devpi-server` som offline-cache eller staging-indeks | Package Repositories |

## Faldgruber ved kombinationer (verificeret 2026-12-18)

- **httpx og httpx2 havner begge i miljøet** i FastAPI- og AI-stakke. F.eks. kræver openai, anthropic, mcp og pydantic-ai-slim httpx2, mens ollama, instructor og llama-index stadig kræver httpx. Det er ikke en konflikt, men proxy-, retry- og mock-opsætning skal dække begge.
- **FastAPI er tungere, end den ser ud.** `fastapi[standard]` trækker OpenTelemetry, FastAPI Cloud CLI og begge HTTP-klienter med. Til et let install: ekstraen `standard-no-fastapi-cloud-cli`, eller `uvicorn[standard]` plus det, du bruger.
- **Prefect låser FastAPI** (`fastapi<0.166`). Kør Prefect i sit eget miljø eller som en separat service.
- **Fuld `pydantic-ai` låser fastmcp** gennem mcp-ekstraen (`fastmcp-slim<4.2.6`). I en MCP-server: brug `pydantic-ai-slim[<udbyder>]` uden mcp.
- **dspy[anthropic] og pydantic-ai[anthropic]** kræver hver sin anthropic-version og kan ikke dele miljø. Brug dspy's LiteLLM-rute.
- **Docling og browser-use** låser kernepakker (typer, pydantic, pydantic-ai). Installer dem som `uv tool` eller i et separat miljø.
- **OpenCV:** `opencv-python` og `opencv-python-headless` overskriver hinanden. Vælg én variant pr. miljø (headless på servere).
- **Licenser før distribution:** PyMuPDF (AGPL eller kommerciel), Pelican og Nuitka (AGPL), PyInstaller (GPL med bundling-undtagelse).
- **Dobbelt op:** `python-dotenv` følger allerede med pydantic-settings og uvicorn[standard]. Authlib dækker JWT. Pak ikke `tenacity` om SDK'er med egne genforsøg.
- **Markdown-sikkerhed:** markdown-it-py's standard-preset lader rå HTML passere. Kør `nh3` på output fra brugere og LLM'er.
- **Listen modsiger sig selv to steder:** tox/nox (Testing) mod Hatch (Package Management) til multi-version-test, og JustHTML mod nh3 til rensning af HTML. Brug tox med tox-uv og nh3, konsekvent.
