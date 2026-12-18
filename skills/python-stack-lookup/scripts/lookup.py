#!/usr/bin/env python3
"""Opslag i awesome-python-listen: README.md og kategori-intros ("How to choose").

Kun standardbiblioteket (Python 3.9+). Henter listen fra GitHub og cacher den lokalt.

Kommandoer:
  search <ord> [<ord> ...] [--top N]  Kategorier der matcher: "How to choose", projekter, introtekst
  show <kategori|gruppe>              Hele kategorien med hele introen (inkl. afsnit pr. projekt)
  where <projekt> [<projekt> ...]     Hvor står projektet, og hvad siger introen om det
  categories                          Alle grupper, kategorier og undergrupper

Flag: --refresh henter listen på ny. --offline bruger kun cachen.

Miljøvariabler:
  AWESOME_PYTHON_DIR    Lokal klon; bruges i stedet for netværket
  AWESOME_PYTHON_REPO   owner/repo (standard: jaolind/awesome-python)
  AWESOME_PYTHON_REF    branch, tag eller commit (standard: master)
  AWESOME_PYTHON_CACHE  cache-mappe (standard: ~/.cache/python-stack-lookup)
  AWESOME_PYTHON_TTL    cachens levetid i timer (standard: 24)
"""

from __future__ import annotations

import argparse
import difflib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = os.environ.get("AWESOME_PYTHON_REPO", "jaolind/awesome-python")
REF = os.environ.get("AWESOME_PYTHON_REF", "master")
LOCAL_DIR = os.environ.get("AWESOME_PYTHON_DIR")
CACHE_ROOT = Path(os.environ.get("AWESOME_PYTHON_CACHE") or Path.home() / ".cache" / "python-stack-lookup")
TTL_SECONDS = float(os.environ.get("AWESOME_PYTHON_TTL", "24")) * 3600
INTRO_DIR = "website/data/category_intros"
SLUG_RE = re.compile(r"^[a-z0-9-]+$")
USER_AGENT = "python-stack-lookup"
TIMEOUT = 30

LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
GROUP_RE = re.compile(r"^\*\*(?P<name>[^*]+)\*\*\s*$")
H2_RE = re.compile(r"^##\s+(?P<name>.+?)\s*$")
CAT_RE = re.compile(r"^###\s+(?P<name>.+?)\s*$")
ENTRY_RE = re.compile(r"^(?P<indent>\s*)- \[(?P<name>[^\]]+)\]\((?P<url>[^)\s]+)\)\s*(?:-\s*(?P<desc>.*))?$")
SUBGROUP_RE = re.compile(r"^- (?P<name>[^\[\s].*?)\s*$")

# Fyldord der ellers matcher næsten alt (engelsk og dansk).
# fmt: off
STOPWORDS = {
    "a", "an", "and", "or", "the", "to", "of", "in", "on", "for", "with", "by", "from",
    "python", "library", "libraries", "package", "packages", "tool", "tools", "lib", "libs",
    "til", "og", "i", "en", "et", "med", "af", "bibliotek", "biblioteker", "pakke", "pakker", "værktøj",
}
# fmt: on


# ---------------------------------------------------------------- hentning


def _curl_get(url: str, allow_404: bool) -> bytes | None:
    if not shutil.which("curl"):
        raise RuntimeError("curl findes ikke")
    proc = subprocess.run(
        ["curl", "-sSL", "--max-time", str(TIMEOUT), "-A", USER_AGENT, "-w", "%{http_code}", "-o", "-", url],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace").strip() or f"curl fejlede ({proc.returncode})")
    body, code = proc.stdout[:-3], proc.stdout[-3:].decode("ascii", "replace")
    if code == "200":
        return body
    if code == "404" and allow_404:
        return None
    raise RuntimeError(f"HTTP {code} fra {url}")


def http_get(url: str, allow_404: bool = False) -> bytes | None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as err:
        if allow_404 and err.code == 404:
            return None
        raise RuntimeError(f"HTTP {err.code} fra {url}") from None
    except (urllib.error.URLError, OSError) as err:
        # Typisk certifikat- eller proxyproblemer i Pythons egen TLS; curl bruger systemets opsætning.
        try:
            return _curl_get(url, allow_404)
        except RuntimeError as curl_err:
            raise RuntimeError(f"{url}: {getattr(err, 'reason', err)}; curl: {curl_err}") from None


class Source:
    """README og intros fra en lokal klon, cachen eller GitHub (tarball, ellers rå filer)."""

    def __init__(self, refresh: bool = False, offline: bool = False) -> None:
        self.offline = offline
        if LOCAL_DIR:
            self.local = True
            self.root = Path(LOCAL_DIR).expanduser()
            if not (self.root / "README.md").is_file():
                sys.exit(f"AWESOME_PYTHON_DIR={LOCAL_DIR} indeholder ingen README.md")
            self.note = f"lokal klon {self.root}"
            return
        self.local = False
        self.root = CACHE_ROOT / REPO.replace("/", "__") / re.sub(r"[^A-Za-z0-9._-]", "_", REF)
        self.note = ""
        self._ensure(refresh)

    @property
    def _stamp(self) -> Path:
        return self.root / ".fetched"

    def _cache_note(self, stale: bool, why: str = "") -> str:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(self._stamp.stat().st_mtime))
        note = f"{REPO}@{REF}, cache fra {when}"
        if stale:
            note += " (FORÆLDET" + (f"; {why}" if why else "") + ")"
        return note

    def _ensure(self, refresh: bool) -> None:
        have = (self.root / "README.md").is_file() and self._stamp.is_file()
        stale = have and time.time() - self._stamp.stat().st_mtime >= TTL_SECONDS
        if have and (self.offline or (not refresh and not stale)):
            self.note = self._cache_note(stale)
            return
        if self.offline:
            sys.exit("Ingen cache, og --offline er sat. Kør uden --offline, eller sæt AWESOME_PYTHON_DIR.")
        try:
            how = self._download_tarball()
        except Exception as tar_err:  # noqa: BLE001 - alt der går galt her, prøves igen via rå filer
            try:
                how = self._download_readme()
            except Exception as raw_err:  # noqa: BLE001
                if have:
                    print(f"[advarsel] kunne ikke hente listen ({raw_err}); bruger cachen", file=sys.stderr)
                    self.note = self._cache_note(True, "netværk fejlede")
                    return
                sys.exit(f"Kunne ikke hente awesome-python fra GitHub.\n  tarball: {tar_err}\n  raw: {raw_err}\nSæt AWESOME_PYTHON_DIR til en lokal klon, eller prøv igen.")
        self.note = f"{REPO}@{REF}, hentet {time.strftime('%Y-%m-%d %H:%M')} ({how})"

    def _write(self, files: dict[str, str], complete: bool) -> None:
        intro_dir = self.root / "intros"
        intro_dir.mkdir(parents=True, exist_ok=True)
        for old in list(intro_dir.glob("*.md")) + list(intro_dir.glob("*.missing")):
            old.unlink()
        for rel, text in files.items():
            dest = self.root / "README.md" if rel == "README.md" else intro_dir / rel.rsplit("/", 1)[1]
            dest.write_text(text, encoding="utf-8")
        marker = self.root / ".complete"
        if complete:
            marker.write_text("1", encoding="utf-8")
        elif marker.exists():
            marker.unlink()
        self._stamp.write_text(time.strftime("%Y-%m-%dT%H:%M:%S"), encoding="utf-8")

    def _download_tarball(self) -> str:
        data = http_get(f"https://codeload.github.com/{REPO}/tar.gz/{REF}")
        files: dict[str, str] = {}
        with tarfile.open(fileobj=io.BytesIO(data or b""), mode="r:gz") as tar:
            for member in tar.getmembers():
                if not member.isfile():
                    continue
                parts = member.name.split("/", 1)
                if len(parts) != 2:
                    continue
                rel = parts[1]
                is_intro = rel.startswith(INTRO_DIR + "/") and rel.endswith(".md") and SLUG_RE.match(rel[len(INTRO_DIR) + 1 : -3])
                if rel == "README.md" or is_intro:
                    handle = tar.extractfile(member)  # læses i hukommelsen; intet pakkes ud på disken
                    if handle:
                        files[rel] = handle.read().decode("utf-8")
        if "README.md" not in files:
            raise RuntimeError("tarball uden README.md")
        self._write(files, complete=True)
        return "tarball"

    def _download_readme(self) -> str:
        data = http_get(f"https://raw.githubusercontent.com/{REPO}/{REF}/README.md")
        self._write({"README.md": (data or b"").decode("utf-8")}, complete=False)
        return "rå filer"

    def readme(self) -> str:
        return (self.root / "README.md").read_text(encoding="utf-8")

    @property
    def has_all_intros(self) -> bool:
        return self.local or (self.root / ".complete").is_file()

    def intro(self, slug: str) -> str | None:
        if not SLUG_RE.match(slug):
            return None
        if self.local:
            path = self.root / INTRO_DIR / f"{slug}.md"
            return path.read_text(encoding="utf-8") if path.is_file() else None
        path = self.root / "intros" / f"{slug}.md"
        if path.is_file():
            return path.read_text(encoding="utf-8")
        missing = path.with_suffix(".missing")
        if self.has_all_intros or self.offline or missing.exists():
            return None
        try:
            data = http_get(f"https://raw.githubusercontent.com/{REPO}/{REF}/{INTRO_DIR}/{slug}.md", allow_404=True)
        except RuntimeError:
            return None
        if data is None:
            missing.touch()
            return None
        text = data.decode("utf-8")
        path.write_text(text, encoding="utf-8")
        return text


# ---------------------------------------------------------------- parsing


def slugify(name: str) -> str:
    """Samme slug som website/readme_parser.py, så intro-filerne findes."""
    slug = re.sub(r"[^a-z0-9\s-]", "", name.lower())
    slug = re.sub(r"\s+", "-", slug.strip())
    return re.sub(r"-+", "-", slug)


def plain(text: str) -> str:
    return LINK_RE.sub(r"\1", text)


def key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def parse_readme(text: str) -> list[dict]:
    """Grupper (**Navn**) -> kategorier (### Navn) -> undergrupper (- Navn) -> projekter (- [navn](url) - beskrivelse)."""
    groups: list[dict] = []
    group: dict | None = None
    cat: dict | None = None
    sub: dict | None = None
    in_projects = False
    last_indent: int | None = None  # indrykning for forrige projekt; None efter en ny (under)gruppe

    def unnamed(category: dict) -> dict:
        if category["subgroups"] and category["subgroups"][-1]["name"] is None:
            return category["subgroups"][-1]
        fresh = {"name": None, "entries": []}
        category["subgroups"].append(fresh)
        return fresh

    for line in text.splitlines():
        h2 = H2_RE.match(line)
        if h2:
            name = h2.group("name").strip()
            if name == "Projects":
                in_projects = True
            elif in_projects and name in ("Resources", "Contributing"):
                break
            continue
        if not in_projects:
            continue
        g = GROUP_RE.match(line)
        if g:
            group = {"name": g.group("name").strip(), "categories": []}
            groups.append(group)
            cat = sub = None
            continue
        c = CAT_RE.match(line)
        if c:
            if group is None:
                group = {"name": "Other", "categories": []}
                groups.append(group)
            cat = {"name": c.group("name"), "group": group["name"], "description": "", "subgroups": []}
            group["categories"].append(cat)
            sub = None
            last_indent = None
            continue
        if cat is None:
            continue
        stripped = line.strip()
        if not cat["description"] and stripped.startswith("_") and stripped.endswith("_") and len(stripped) > 2:
            cat["description"] = plain(stripped.strip("_"))
            continue
        e = ENTRY_RE.match(line)
        if e:
            indent = len(e.group("indent").expandtabs(4))
            entry = {"name": e.group("name"), "url": e.group("url"), "desc": plain((e.group("desc") or "").strip()), "also": []}
            if last_indent is not None and indent > last_indent:  # "se også"-link under det forrige projekt
                if cat["subgroups"] and cat["subgroups"][-1]["entries"]:
                    cat["subgroups"][-1]["entries"][-1]["also"].append(entry["name"])
                continue
            if indent == 0:
                sub = None
            (sub or unnamed(cat))["entries"].append(entry)
            last_indent = indent
            continue
        s = SUBGROUP_RE.match(line)
        if s:
            sub = {"name": s.group("name"), "entries": []}
            cat["subgroups"].append(sub)
            last_indent = None
    return groups


def split_intro(text: str) -> tuple[str, dict[str, tuple[str, str]]]:
    """(indledning med "How to choose", {nøgle: (projektoverskrift, afsnit)})."""
    parts = re.split(r"(?m)^###\s+(.+?)\s*$", text)
    sections = {key(parts[i]): (parts[i], plain(parts[i + 1].strip())) for i in range(1, len(parts) - 1, 2)}
    return plain(parts[0]).strip(), sections


def categories(groups: list[dict]) -> list[dict]:
    return [cat for group in groups for cat in group["categories"]]


# ---------------------------------------------------------------- visning


def format_category(cat: dict, src: Source, full: bool = False, highlight: set[str] | None = None, exact: set[str] | None = None) -> str:
    highlight = highlight or set()
    exact = exact or set()
    out = [f"## {cat['name']}   [gruppe: {cat['group']}]"]
    if cat["description"]:
        out.append(cat["description"])
    intro = src.intro(slugify(cat["name"]))
    sections: dict[str, tuple[str, str]] = {}
    out.append("")
    if intro:
        head, sections = split_intro(intro)
        out.append(head)
    else:
        out.append("(ingen intro-fil for denne kategori)")
    out += ["", "Projekter (pr. undergruppe: oplagte valg først efter downloads/måned; de sidste kan være udfordrere):"]
    for sub in cat["subgroups"]:
        pad = "  "
        if sub["name"]:
            out.append(f"- {sub['name']}")
            pad = "    "
        for i, entry in enumerate(sub["entries"], 1):
            line = f"{pad}{i}. {entry['name']} - {entry['desc']}"
            if full:
                line += f" <{entry['url']}>"
            if entry["also"]:
                line += f" (se også: {', '.join(entry['also'])})"
            if entry["name"] in highlight:
                line += "   <-- match"
            out.append(line)
    if full and sections:
        out += ["", "Introens afsnit pr. projekt:"]
        for heading, body in sections.values():
            out += ["", f"### {heading}", body]
    elif exact and sections:
        for name in sorted(exact):
            section = sections.get(key(name))
            if section:
                out += ["", f"Introen om {section[0]}:", section[1]]
    return "\n".join(out)


def term_regex(term: str) -> re.Pattern[str]:
    # Matcher fra ordstart, så "api" også finder "APIs" og "test" finder "testing".
    return re.compile(r"(?<![a-z0-9])" + re.escape(term.lower()))


def search(groups: list[dict], src: Source, raw_terms: list[str], top: int) -> str:
    terms = [t.lower() for t in raw_terms if t.lower() not in STOPWORDS] or [t.lower() for t in raw_terms]
    regexes = [(t, term_regex(t)) for t in terms]
    phrase = " ".join(terms)
    scored = []
    for cat in categories(groups):
        intro_text = (src.intro(slugify(cat["name"])) or "").lower() if src.has_all_intros else ""
        name, desc = cat["name"].lower(), cat["description"].lower()
        score, matched_terms, matched_entries, exact_entries = 0, set(), set(), set()
        for term, rx in regexes:
            hit = 0
            hit += 10 if rx.search(name) else 0
            hit += 4 if rx.search(desc) else 0
            for sub in cat["subgroups"]:
                if sub["name"] and rx.search(sub["name"].lower()):
                    hit += 6
                for entry in sub["entries"]:
                    if key(term) == key(entry["name"]):
                        hit += 12
                        matched_entries.add(entry["name"])
                        exact_entries.add(entry["name"])
                    elif rx.search(entry["name"].lower()) or rx.search(entry["desc"].lower()):
                        hit += 2
                        matched_entries.add(entry["name"])
            if intro_text:
                hit += min(len(rx.findall(intro_text)), 5)
            if hit:
                score += hit
                matched_terms.add(term)
        if len(terms) > 1 and phrase in f"{name} {desc} {intro_text}":
            score += 10
        if score:
            scored.append((score * len(matched_terms), cat, matched_entries, exact_entries))
    scored.sort(key=lambda item: -item[0])
    out = [f"Kilde: {src.note}", f"Søgning: {' '.join(raw_terms)}"]
    if not src.has_all_intros:
        out.append("(introerne er ikke hentet samlet, så der er kun søgt i README; introerne vises for de bedste træf)")
    if not scored:
        out.append("Ingen træf. Prøv andre engelske ord, eller kør 'categories' for at se alle kategorier.")
        return "\n".join(out)
    for _, cat, matched, exact in scored[:top]:
        out += ["", format_category(cat, src, highlight=matched, exact=exact)]
    rest = [f"{cat['name']} ({score})" for score, cat, _, _ in scored[top : top + 8]]
    if rest:
        out += ["", "Andre mulige kategorier (score): " + ", ".join(rest)]
    return "\n".join(out)


def find_category(groups: list[dict], query: str) -> tuple[str, dict] | None:
    q = query.strip().lower()
    for group in groups:
        if q in (group["name"].lower(), slugify(group["name"])):
            return ("group", group)
    cats = categories(groups)
    for cat in cats:
        if q in (cat["name"].lower(), slugify(cat["name"])):
            return ("cat", cat)
    partial = [cat for cat in cats if q in cat["name"].lower()]
    if len(partial) == 1:
        return ("cat", partial[0])
    names = [cat["name"] for cat in cats]
    close = difflib.get_close_matches(query, names, n=1, cutoff=0.6)
    if close:
        return ("cat", next(cat for cat in cats if cat["name"] == close[0]))
    return None


def show(groups: list[dict], src: Source, query: str) -> str:
    found = find_category(groups, query)
    if not found:
        names = ", ".join(cat["name"] for cat in categories(groups))
        return f"Ingen kategori eller gruppe matcher '{query}'. Kategorier: {names}"
    kind, item = found
    out = [f"Kilde: {src.note}", ""]
    if kind == "group":
        intro = src.intro(slugify(item["name"]))
        out.append(f"# Gruppe: {item['name']}")
        if intro:
            out += ["", plain(intro).strip()]
        out += ["", "Kategorier:"]
        out += [f"- {cat['name']}: {cat['description']}" for cat in item["categories"]]
        return "\n".join(out)
    out.append(format_category(item, src, full=True))
    return "\n".join(out)


def names_pick(bullet: str, name: str) -> bool:
    """Nævner en "How to choose"-linje projektet som valg (delen efter kolon), ikke kun i situationen?"""
    picks = bullet.split(": ", 1)[1] if ": " in bullet else bullet
    k = key(name)
    if len(k) > 3:
        return k in key(picks)
    return re.search(rf"(?<![a-z0-9]){re.escape(name.lower())}(?![a-z0-9])", picks.lower()) is not None


def where(groups: list[dict], src: Source, names: list[str]) -> str:
    out = [f"Kilde: {src.note}"]
    all_entries = [(cat, sub, i, entry) for cat in categories(groups) for sub in cat["subgroups"] for i, entry in enumerate(sub["entries"], 1)]
    for name in names:
        hits = [h for h in all_entries if key(h[3]["name"]) == key(name)]
        out += ["", f"# {name}"]
        if not hits:
            close = difflib.get_close_matches(name.lower(), sorted({h[3]["name"].lower() for h in all_entries}), n=5, cutoff=0.6)
            out.append("Ikke på listen." + (f" Lignende navne: {', '.join(close)}" if close else ""))
            continue
        for cat, sub, pos, entry in hits:
            where_in = f"{cat['name']}" + (f" > {sub['name']}" if sub["name"] else "")
            out.append(f"- {where_in}: nr. {pos} af {len(sub['entries'])} ({cat['group']})")
            out.append(f"  {entry['desc']} <{entry['url']}>")
            others = [e["name"] for e in sub["entries"] if e is not entry]
            if others:
                out.append(f"  Øvrige i samme undergruppe, i listens rækkefølge: {', '.join(others)}")
            intro = src.intro(slugify(cat["name"]))
            if not intro:
                continue
            head, sections = split_intro(intro)
            k = key(entry["name"])
            bullets = [ln.strip() for ln in head.splitlines() if ln.strip().startswith("- ") and names_pick(ln, entry["name"])]
            for bullet in bullets:
                out.append(f"  How to choose: {bullet[2:]}")
            section = sections.get(k)
            if section:
                out.append(f"  Introen: {section[1]}")
    return "\n".join(out)


def list_categories(groups: list[dict], src: Source) -> str:
    out = [f"Kilde: {src.note}"]
    for group in groups:
        out += ["", f"{group['name']}"]
        for cat in group["categories"]:
            subs = [s["name"] for s in cat["subgroups"] if s["name"]]
            count = sum(len(s["entries"]) for s in cat["subgroups"])
            out.append(f"  - {cat['name']} ({count})" + (f": {', '.join(subs)}" if subs else ""))
    return "\n".join(out)


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")  # Windows-konsoller er ellers ikke altid UTF-8
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--refresh", action="store_true", help="hent listen på ny")
    common.add_argument("--offline", action="store_true", help="brug kun cachen")
    parser = argparse.ArgumentParser(description="Opslag i awesome-python-listen.", parents=[common])
    cmds = parser.add_subparsers(dest="cmd", required=True)
    p_search = cmds.add_parser("search", parents=[common], help="find kategorier og projekter")
    p_search.add_argument("terms", nargs="+")
    p_search.add_argument("--top", type=int, default=3)
    p_show = cmds.add_parser("show", parents=[common], help="vis en hel kategori eller gruppe")
    p_show.add_argument("name", nargs="+")
    p_where = cmds.add_parser("where", parents=[common], help="find et projekt på listen")
    p_where.add_argument("names", nargs="+")
    cmds.add_parser("categories", parents=[common], help="list alle kategorier")
    args = parser.parse_args(argv)

    src = Source(refresh=args.refresh, offline=args.offline)
    groups = parse_readme(src.readme())
    if not groups:
        sys.exit("Fandt ingen kategorier i README.md (er formatet ændret?)")
    if args.cmd == "search":
        print(search(groups, src, args.terms, max(1, args.top)))
    elif args.cmd == "show":
        print(show(groups, src, " ".join(args.name)))
    elif args.cmd == "where":
        print(where(groups, src, args.names))
    else:
        print(list_categories(groups, src))
    return 0


if __name__ == "__main__":
    sys.exit(main())
