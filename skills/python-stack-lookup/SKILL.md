---
name: python-stack-lookup
description: Slår op i brugerens awesome-python-fork (jaolind/awesome-python) og vælger Python-biblioteker ud fra listens aktuelle førstevalg, før der skrives kode. Brug den hver gang der skal bygges noget nyt i Python (nyt projekt, app, API, CLI, script, bot, agent, dataværktøj, prototype eller en feature, der kræver nye afhængigheder), og hver gang et Python-bibliotek, framework eller værktøj skal vælges, sammenlignes, tilføjes eller udskiftes (pip install, uv add, requirements.txt, pyproject.toml, "hvad skal jeg bruge til X", "which library for X", "set up a new Python project"). Brug den, også når brugeren ikke nævner listen, og før der scaffoldes. Giver en kort stak-brief med behov, listens valg, begrundelse og alternativ.
---

# Python-stak-opslag i awesome-python

Brugeren vedligeholder en fork af awesome-python (`jaolind/awesome-python`). Det er en kortliste, der for hvert behov kun rummer de oplagte valg plus højst to udfordrere, og den revideres løbende mod live data som downloads, aktivitet og arkivstatus. Formålet med skill'en er, at biblioteksvalg i brugerens projekter bygger på listens aktuelle vurdering og ikke på din hukommelse. Træningsdata halter. I december 2026 anbefalede listen f.eks. `httpx2` frem for `httpx` til ny async-kode, og den slags ved du ikke uden at slå op.

Opslaget gælder *valget* af biblioteker. Når stakken er valgt, skriver og tester du koden, som du plejer: skill'en kræver ikke, at du efterprøver bibliotekernes API'er i deres kildekode.

## Hvor meget opslag opgaven kræver

Tilpas indsatsen til opgaven, så opslaget hjælper i stedet for at forsinke:

| Situation | Gør dette |
|---|---|
| Nyt projekt, ny app eller service, større feature | Fuld stak-brief (format nedenfor), før den første kodelinje |
| Lille script i én fil | Kort opslag og en kort brief med kun scriptets egne biblioteker. Skriv ét script med afhængighederne øverst (inline-metadata efter PEP 723), så det kører med `uv run script.py`. Fundamentet fra standardstakken (pyproject, test, lint, pre-commit) hører til projekter, ikke til enkelte scripts |
| Én ny afhængighed i et eksisterende projekt | Kort opslag (`where`/`search`) og én linje i svaret om valget og hvorfor |
| Eksisterende projekt med etablerede valg | Behold projektets valg, og slå kun op for nye behov. Er et eksisterende valg afløst eller frarådet på listen, så nævn det i én linje, men skift ikke uopfordret |
| Brugeren har selv valgt et bibliotek | Brug det. Tjek med `where`, og sig kun noget, hvis listen fraråder det eller har en klar afløser |
| Ikke Python, eller ren forklaring uden afhængigheder | Spring skill'en over |

## Fremgangsmåde

1. **Find behovene.** Hvilke lag rører opgaven: værktøjskæde, kernebiblioteker, I/O, web, data, AI eller levering? Brug `references/default-stack.md` som tjekliste, så du ikke glemmer f.eks. test, lint eller konfiguration.

2. **Slå op i den live liste.** Scriptet ligger i skill-mappen (mappen med denne SKILL.md) og bruger kun Pythons standardbibliotek:

   ```bash
   python3 <skill-mappe>/scripts/lookup.py search <engelske nøgleord>   # fx: search pdf tables
   python3 <skill-mappe>/scripts/lookup.py where <pypi-navn> [...]      # fx: where httpx typer
   python3 <skill-mappe>/scripts/lookup.py show "<Kategori>"            # hele kategorien inkl. introafsnit
   python3 <skill-mappe>/scripts/lookup.py categories                   # alle kategorier
   ```

   Scriptet ændrer intet i projektet. Det henter listens README og kategori-intros fra GitHub og gemmer dem i `~/.cache/python-stack-lookup`.

   Søg med engelske ord, fordi listen er på engelsk. Hvis det første søgeord giver tynde træf, så prøv et synonym ("dashboard", "data app", "streamlit") eller se `categories`. Samle gerne flere behov i få kald: ét `where` med alle kandidaterne er hurtigere end ét kald pr. navn.

3. **Vælg ud fra situationen.** Introens "How to choose"-linjer kobler en situation til et valg ("A new standalone API: FastAPI"). Vælg den linje, der passer til projektet. Inden for hver undergruppe står de oplagte valg først, sorteret efter downloads, og de sidste kan være udfordrere. Den første post er altså den mest brugte, men ikke nødvendigvis den rigtige til netop denne situation.

4. **Sammenlign med standardstakken.** `references/default-stack.md` er et dateret øjebliksbillede. Afviger den live liste fra det, f.eks. fordi et valg er fjernet, afløst eller har fået et nyt førstevalg, så følg listen og nævn ændringen i briefen. Læs filens afsnit "Faldgruber", når stakken kombinerer tunge pakker som FastAPI, AI-frameworks, Prefect eller Docling. Det beskriver kendte versionslåse, licenser og pakker, der bør ligge i deres eget miljø.

5. **Nævn kendte forbehold ved valget**, også når det er listens førstevalg: en restriktiv licens (f.eks. AGPL for PyMuPDF), tunge afhængigheder (f.eks. Docling, der trækker PyTorch med) eller versionslåse. Brugeren skal vide det, før pakken havner i projektet, og afsnittet "Faldgruber" i standardstakken samler de kendte tilfælde.

6. **Hvis listen ikke dækker behovet**, så sig det, vælg selv, og marker valget som *egen vurdering*.

7. **Tjek på PyPI kun når det betyder noget**, f.eks. når projektet er låst til en bestemt Python-version, eller et valg virker forældet. Hent `https://pypi.org/pypi/<navn>/json` og se seneste version, udgivelsesdato og `requires_python`.

## Stak-brief

Skriv på brugerens sprog, og tag kun de lag med, som opgaven rører:

```markdown
**Stak-opslag** (awesome-python, <kilde-linjen fra scriptet>)

| Behov | Valg | Hvorfor (listen) | Alternativ, og hvornår |
|---|---|---|---|
| Web-API | fastapi | "A new standalone API: FastAPI" | djangorestframework (eller django-ninja), hvis det er et Django-projekt |
| ... | ... | ... | ... |

Afvigelser fra standardstakken: ingen / <hvad og hvorfor>
Ikke på listen: <behov> (egen vurdering: <valg>)
```

Fortsæt derefter med at bygge. Stop og stil ét kort spørgsmål, kun hvis et valg reelt afhænger af brugerens præference, og listens guide peger i to retninger. Et eksempel: "fuld webapp med admin" (Django) eller "rent API" (FastAPI), når kravene ikke afgør det.

## Når opslaget fejler

- Scriptet bruger cachen (`~/.cache/python-stack-lookup`, 24 timer) og falder tilbage til forældet cache, hvis netværket fejler. `--offline` bruger kun cachen, og `--refresh` henter på ny.
- `AWESOME_PYTHON_DIR=<sti>` peger på en lokal klon. `AWESOME_PYTHON_REPO` og `AWESOME_PYTHON_REF` skifter repo og branch.
- Uden net og uden cache: brug `references/default-stack.md`, og skriv i briefen, at opslaget ikke var live, samt øjebliksbilledets dato.

## Hvorfor listen og ikke hukommelsen

Hver post har bestået en optagelsestest, og hver sektion revideres med friske tal. Positionen i listen er også et signal. Det gør listen mere aktuel end din træning. Listen er dog ikke ufejlbarlig: kræver projektet noget, listen ikke vejer, f.eks. offline-drift, en bestemt licens, eller at kode skal dele stak med eksisterende kode, så afvig og forklar hvorfor i briefen.
