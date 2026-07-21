#!/usr/bin/env python3
"""Scrape the Official MTO Driver's Handbook into chapter markdown files."""

import hashlib
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, NavigableString, Tag
from markdownify import markdownify as html_to_md

BASE_URL = "https://www.ontario.ca"
HANDBOOK_PREFIX = "/document/official-mto-drivers-handbook"
OUTPUT_ROOT = Path(__file__).resolve().parents[1] / "handbook"
USER_AGENT = (
    "Mozilla/5.0 (compatible; MTOHandbookScraper/1.0; +local research)"
)

# One markdown file per official TOC item (no H2 splitting).
PAGES: list[dict] = [
    {
        "slug": "",
        "chapter": "00-introduction",
        "file": "00-introduction.md",
        "title": "Introduction",
    },
    {
        "slug": "getting-your-drivers-licence",
        "chapter": "01-getting-your-drivers-licence",
        "file": "00-getting-your-drivers-licence.md",
        "title": "Getting Your Driver’s Licence",
    },
    {
        "slug": "safe-and-responsible-driving",
        "chapter": "02-safe-and-responsible-driving",
        "file": "00-overview.md",
        "title": "Safe and Responsible Driving",
    },
    {
        "slug": "getting-ready-drive",
        "chapter": "02-safe-and-responsible-driving",
        "file": "01-getting-ready-to-drive.md",
        "title": "Getting ready to drive",
    },
    {
        "slug": "driving-along",
        "chapter": "02-safe-and-responsible-driving",
        "file": "02-driving-along.md",
        "title": "Driving along",
    },
    {
        "slug": "sharing-road-other-road-users",
        "chapter": "02-safe-and-responsible-driving",
        "file": "03-sharing-the-road-with-other-road-users.md",
        "title": "Sharing the road with other road users",
    },
    {
        "slug": "driving-through-intersections",
        "chapter": "02-safe-and-responsible-driving",
        "file": "04-driving-through-intersections.md",
        "title": "Driving through intersections",
    },
    {
        "slug": "stopping",
        "chapter": "02-safe-and-responsible-driving",
        "file": "05-stopping.md",
        "title": "Stopping",
    },
    {
        "slug": "changing-directions",
        "chapter": "02-safe-and-responsible-driving",
        "file": "06-changing-directions.md",
        "title": "Changing directions",
    },
    {
        "slug": "changing-positions",
        "chapter": "02-safe-and-responsible-driving",
        "file": "07-changing-positions.md",
        "title": "Changing positions",
    },
    {
        "slug": "parking-along-roadways",
        "chapter": "02-safe-and-responsible-driving",
        "file": "08-parking-along-roadways.md",
        "title": "Parking along roadways",
    },
    {
        "slug": "freeway-driving",
        "chapter": "02-safe-and-responsible-driving",
        "file": "09-freeway-driving.md",
        "title": "Freeway driving",
    },
    {
        "slug": "dealing-particular-situations",
        "chapter": "02-safe-and-responsible-driving",
        "file": "10-dealing-with-particular-situations.md",
        "title": "Dealing with particular situations",
    },
    {
        "slug": "driving-night-and-bad-weather",
        "chapter": "02-safe-and-responsible-driving",
        "file": "11-driving-at-night-and-in-bad-weather.md",
        "title": "Driving at night and in bad weather",
    },
    {
        "slug": "dealing-emergencies",
        "chapter": "02-safe-and-responsible-driving",
        "file": "12-dealing-with-emergencies.md",
        "title": "Dealing with emergencies",
    },
    {
        "slug": "driving-efficiently",
        "chapter": "02-safe-and-responsible-driving",
        "file": "13-driving-efficiently.md",
        "title": "Driving efficiently",
    },
    {
        "slug": "traffic-signs-and-lights",
        "chapter": "03-traffic-signs-and-lights",
        "file": "00-overview.md",
        "title": "Traffic Signs and Lights",
    },
    {
        "slug": "signs",
        "chapter": "03-traffic-signs-and-lights",
        "file": "01-signs.md",
        "title": "Signs",
    },
    {
        "slug": "traffic-lights",
        "chapter": "03-traffic-signs-and-lights",
        "file": "02-traffic-lights.md",
        "title": "Traffic lights",
    },
    {
        "slug": "pedestrian-signals",
        "chapter": "03-traffic-signs-and-lights",
        "file": "03-pedestrian-signals.md",
        "title": "Pedestrian signals",
    },
    {
        "slug": "pavement-markings",
        "chapter": "03-traffic-signs-and-lights",
        "file": "04-pavement-markings.md",
        "title": "Pavement markings",
    },
    {
        "slug": "keeping-your-drivers-licence",
        "chapter": "04-keeping-your-drivers-licence",
        "file": "00-keeping-your-drivers-licence.md",
        "title": "Keeping Your Driver’s Licence",
    },
    {
        "slug": "other-ways-lose-your-licence",
        "chapter": "04-keeping-your-drivers-licence",
        "file": "01-other-ways-to-lose-your-licence.md",
        "title": "Other ways to lose your licence",
    },
    {
        "slug": "your-vehicle",
        "chapter": "05-your-vehicle",
        "file": "00-overview.md",
        "title": "Your Vehicle",
    },
    {
        "slug": "maintaining-your-vehicle",
        "chapter": "05-your-vehicle",
        "file": "01-maintaining-your-vehicle.md",
        "title": "Maintaining your vehicle",
    },
    {
        "slug": "vehicle-insurance-and-registration",
        "chapter": "05-your-vehicle",
        "file": "02-vehicle-insurance-and-registration.md",
        "title": "Vehicle insurance and registration",
    },
    {
        "slug": "towing",
        "chapter": "05-your-vehicle",
        "file": "03-towing.md",
        "title": "Towing",
    },
    {
        "slug": "test-yourself-sample-knowledge-test-questions",
        "chapter": "05-your-vehicle",
        "file": "04-test-yourself-sample-knowledge-test-questions.md",
        "title": "Test yourself - Sample knowledge test questions",
    },
    {
        "slug": "level-two-road-test",
        "chapter": "06-level-two-road-test",
        "file": "00-level-two-road-test.md",
        "title": "The Level Two Road Test",
    },
    {
        "slug": "off-road-vehicles-snowmobiles",
        "chapter": "07-off-road-vehicles-and-snowmobiles",
        "file": "00-off-road-vehicles-and-snowmobiles.md",
        "title": "Off-road Vehicles & Snowmobiles",
    },
]

CHAPTER_TITLES = {
    "00-introduction": "Introduction",
    "01-getting-your-drivers-licence": "Getting Your Driver’s Licence",
    "02-safe-and-responsible-driving": "Safe and Responsible Driving",
    "03-traffic-signs-and-lights": "Traffic Signs and Lights",
    "04-keeping-your-drivers-licence": "Keeping Your Driver’s Licence",
    "05-your-vehicle": "Your Vehicle",
    "06-level-two-road-test": "The Level Two Road Test",
    "07-off-road-vehicles-and-snowmobiles": "Off-road Vehicles & Snowmobiles",
}

SLUG_TO_CHAPTER_FILE: dict[str, tuple[str, str]] = {
    (page["slug"] or "index"): (page["chapter"], page["file"]) for page in PAGES
}


def slugify(text: str) -> str:
    text = text.lower().strip()
    # Strip apostrophes so "driver's" -> "drivers", not "driver-s".
    text = re.sub(r"[\u0027\u2018\u2019\u201a\u201b\u2032\u2035`]", "", text)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:80] or "section"


def page_url(slug: str) -> str:
    if not slug:
        return f"{BASE_URL}{HANDBOOK_PREFIX}"
    return f"{BASE_URL}{HANDBOOK_PREFIX}/{slug}"


def fetch(session: requests.Session, url: str) -> BeautifulSoup:
    for attempt in range(3):
        resp = session.get(url, timeout=60)
        if resp.status_code == 200:
            return BeautifulSoup(resp.text, "lxml")
        time.sleep(1 + attempt)
    resp.raise_for_status()
    raise RuntimeError(f"Failed to fetch {url}")


def get_main_body(soup: BeautifulSoup) -> Tag:
    main = soup.select_one(".main-content .body-field")
    if main:
        return main
    bodies = soup.select(".body-field")
    if not bodies:
        raise RuntimeError("No .body-field found")
    return max(bodies, key=lambda el: len(el.get_text()))


def download_image(
    session: requests.Session,
    src: str,
    images_dir: Path,
    used_names: dict[str, str],
) -> str:
    abs_url = urljoin(BASE_URL, src)
    if abs_url in used_names:
        return used_names[abs_url]

    parsed = urlparse(abs_url)
    name = Path(parsed.path).name or "image"
    stem = Path(name).stem
    suffix = Path(name).suffix or ".jpg"
    # Keep original filenames when unique; otherwise hash-disambiguate.
    candidate = f"{stem}{suffix}"
    if (images_dir / candidate).exists() and used_names.get(abs_url) != candidate:
        digest = hashlib.sha1(abs_url.encode()).hexdigest()[:8]
        candidate = f"{stem}-{digest}{suffix}"

    dest = images_dir / candidate
    if not dest.exists():
        r = session.get(abs_url, timeout=60)
        r.raise_for_status()
        dest.write_bytes(r.content)
        print(f"  saved image {candidate} ({len(r.content)} bytes)")

    used_names[abs_url] = candidate
    return candidate


def rewrite_links_and_images(
    body: Tag,
    session: requests.Session,
    images_dir: Path,
    used_names: dict[str, str],
) -> None:
    for img in body.find_all("img"):
        src = img.get("src")
        if not src:
            continue
        local_name = download_image(session, src, images_dir, used_names)
        img["src"] = f"images/{local_name}"

    for a in body.find_all("a", href=True):
        href = a["href"]
        # Keep mailto/tel/anchors as-is.
        if href.startswith(("mailto:", "tel:", "#")):
            continue
        abs_href = urljoin(BASE_URL, href)
        parsed = urlparse(abs_href)
        path = parsed.path.rstrip("/")
        if path == HANDBOOK_PREFIX:
            a["href"] = "../00-introduction/00-introduction.md"
            continue
        if path.startswith(HANDBOOK_PREFIX + "/"):
            slug = path[len(HANDBOOK_PREFIX) + 1 :]
            mapped = SLUG_TO_CHAPTER_FILE.get(slug)
            if mapped:
                chapter, filename = mapped
                # Relative from current chapter — rewritten later per file write.
                a["href"] = f"handbook://{chapter}/{filename}"
            else:
                a["href"] = abs_href
            continue
        # Prefer absolute URLs for other ontario.ca / external links.
        a["href"] = abs_href


def resolve_handbook_links(md: str, current_chapter: str) -> str:
    def repl(match: re.Match[str]) -> str:
        chapter, filename = match.group(1), match.group(2)
        if chapter == current_chapter:
            return f"]({filename})"
        return f"](../{chapter}/{filename})"

    return re.sub(
        r"\]\(handbook://([^/]+)/([^)]+)\)",
        repl,
        md,
    )


def clean_markdown(md: str) -> str:
    md = md.replace("\xa0", " ")
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip() + "\n"


def body_to_markdown(body: Tag) -> str:
    # Prefer figcaption under images.
    return clean_markdown(
        html_to_md(
            str(body),
            heading_style="ATX",
            bullets="-",
            strip=["script", "style"],
        )
    )


def split_by_h2(body: Tag) -> list[tuple[str, Tag]]:
    """Split body into (title, fragment) sections on top-level H2s."""
    sections: list[tuple[str, list]] = []
    current_title = "overview"
    current_nodes: list = []

    for child in list(body.children):
        if isinstance(child, Tag) and child.name == "h2":
            if current_nodes or current_title != "overview":
                sections.append((current_title, current_nodes))
            current_title = child.get_text(" ", strip=True)
            current_nodes = [child]
        else:
            # Skip empty leading whitespace-only text nodes.
            if (
                current_title == "overview"
                and not current_nodes
                and isinstance(child, NavigableString)
                and not str(child).strip()
            ):
                continue
            current_nodes.append(child)

    if current_nodes:
        sections.append((current_title, current_nodes))

    result: list[tuple[str, Tag]] = []
    for title, nodes in sections:
        wrapper = BeautifulSoup("<div></div>", "lxml").div
        assert wrapper is not None
        for node in nodes:
            wrapper.append(node)
        # Drop empty overview sections.
        if title == "overview" and not wrapper.get_text(strip=True):
            continue
        result.append((title, wrapper))
    return result


def write_markdown(
    path: Path,
    title: str,
    source_url: str,
    body_md: str,
    chapter: str,
) -> None:
    body_md = resolve_handbook_links(body_md, chapter)
    front = (
        f"# {title}\n\n"
        f"> Source: [{source_url}]({source_url})\n\n"
        f"{body_md}"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(front, encoding="utf-8")
    print(f"  wrote {path.relative_to(OUTPUT_ROOT)}")


def process_page(
    session: requests.Session,
    page: dict,
    chapter_index: dict[str, list[tuple[str, str]]],
) -> None:
    slug = page["slug"] or ""
    chapter = str(page["chapter"])
    filename = str(page["file"])
    url = page_url(str(slug))
    print(f"Fetching {url}")
    soup = fetch(session, url)
    h1 = soup.find("h1")
    page_title = (
        h1.get_text(" ", strip=True)
        if h1
        else str(page["title"])
    )
    body = get_main_body(soup)

    chapter_dir = OUTPUT_ROOT / chapter
    images_dir = chapter_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    used_names: dict[str, str] = {}

    rewrite_links_and_images(body, session, images_dir, used_names)

    md = body_to_markdown(body)
    out = chapter_dir / filename
    write_markdown(out, page_title, url, md, chapter)
    chapter_index.setdefault(chapter, []).append((filename, page_title))

    # Remove empty images dirs.
    if images_dir.exists() and not any(images_dir.iterdir()):
        images_dir.rmdir()


def write_toc(chapter_index: dict[str, list[tuple[str, str]]]) -> None:
    lines = [
        "# Official MTO Driver’s Handbook (Ontario)",
        "",
        "Markdown conversion of selected chapters from the "
        "[Official Ministry of Transportation (MTO) Driver’s Handbook]"
        f"({BASE_URL}{HANDBOOK_PREFIX}).",
        "",
        "> This handbook is only a guide. For official purposes, refer to the "
        "Highway Traffic Act and related Ontario legislation.",
        "",
        "## Table of contents",
        "",
    ]

    chapter_titles = CHAPTER_TITLES

    for chapter, title in chapter_titles.items():
        lines.append(f"### {title}")
        lines.append("")
        for filename, section_title in chapter_index.get(chapter, []):
            lines.append(f"- [{section_title}]({chapter}/{filename})")
        lines.append("")

    (OUTPUT_ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUTPUT_ROOT / 'README.md'}")


def main() -> None:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    chapter_index: dict[str, list[tuple[str, str]]] = {}
    for page in PAGES:
        process_page(session, page, chapter_index)
        time.sleep(0.4)

    write_toc(chapter_index)
    print("Done.")


if __name__ == "__main__":
    main()
