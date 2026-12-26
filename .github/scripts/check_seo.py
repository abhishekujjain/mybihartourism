"""Validate this static site's search-discovery configuration without network access."""
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://" + (ROOT / "CNAME").read_text(encoding="utf-8").strip() + "/"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
errors = []


def require(condition, message):
    if not condition:
        errors.append(message)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.h1 = []
        self.meta = {}
        self.canonicals = []
        self.ids = set()
        self.links = []
        self.card_links = {}
        self.assets = []
        self.jsonld = []
        self.visible_dates = set()
        self.capture = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "title":
            self.capture = "title"
            self.title.append("")
        elif tag == "h1":
            self.capture = "h1"
            self.h1.append("")
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.capture = "jsonld"
            self.jsonld.append("")
        elif tag == "time" and a.get("datetime"):
            self.visible_dates.add(a["datetime"])
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta.setdefault(key, []).append(a.get("content", ""))
        elif tag == "link" and "canonical" in a.get("rel", "").split():
            self.canonicals.append(a.get("href", ""))
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
            for card_class in ("destination-card", "circuit-card"):
                if card_class in a.get("class", "").split():
                    self.card_links.setdefault(card_class, []).append(a["href"])
        elif tag == "img" and a.get("src"):
            self.assets.append(a["src"])
        elif tag == "link" and a.get("rel") == "preload" and a.get("as") == "image":
            self.assets.append(a.get("href", ""))

    def handle_endtag(self, tag):
        if tag == self.capture or (tag == "script" and self.capture == "jsonld"):
            self.capture = None

    def handle_data(self, data):
        if self.capture:
            getattr(self, self.capture)[-1] += data


def canonical(path):
    return SITE if path.name == "index.html" else SITE + path.name


def one(values):
    return len(values) == 1 and bool(values[0].strip())


pages = {canonical(p): Page(p.read_text(encoding="utf-8"))
         for p in sorted(ROOT.glob("*.html"))}
require(SITE in pages, "Missing index.html")

tree = ET.parse(ROOT / "sitemap.xml").getroot()
require(tree.tag == NS + "urlset", "Incorrect sitemap XML namespace")
locations = [u.findtext(NS + "loc", default="") for u in tree.findall(NS + "url")]
require(len(locations) == len(set(locations)), "Duplicate sitemap URLs")
require(set(locations) == set(pages), "Sitemap must list every canonical HTML page exactly once")
robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
require(re.search(r"(?im)^Sitemap:\s*" + re.escape(SITE + "sitemap.xml") + r"\s*$", robots),
        "robots.txt sitemap reference is not canonical")
require(not re.search(r"(?im)^Disallow:\s*\S", robots),
        "Unexpected robots.txt exclusion; verify intended public-page access")

titles, descriptions, headings = [], [], []
reachable = {SITE}
edges = {}
for url, page in pages.items():
    require(page.canonicals == [url], f"{url}: expected one self-canonical URL")
    require(page.meta.get("og:url") == [url], f"{url}: og:url differs from canonical")
    for name, values, seen in (
        ("title", page.title, titles),
        ("description", page.meta.get("description", []), descriptions),
        ("h1", page.h1, headings),
    ):
        require(one(values), f"{url}: expected one nonempty {name}")
        if one(values):
            seen.append(values[0].strip().casefold())
    directive = ",".join(page.meta.get("robots", []) + page.meta.get("googlebot", []))
    require(not re.search(r"\b(?:noindex|none)\b", directive, re.I),
            f"{url}: page is marked non-indexable")

    require(bool(page.jsonld), f"{url}: missing JSON-LD")
    for raw in page.jsonld:
        try:
            json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"{url}: invalid JSON-LD: {exc}")

    edges[url] = set()
    for href in page.links:
        target = urlsplit(urljoin(url, href))
        if target.netloc != urlsplit(SITE).netloc or target.scheme not in ("https", "http"):
            continue
        require(target.scheme == "https", f"{url}: insecure internal URL {href}")
        resolved = SITE.rstrip("/") + target.path
        require(target.path != "/index.html", f"{url}: noncanonical homepage link {href}")
        require(resolved in pages, f"{url}: missing internal page {href}")
        if resolved in pages:
            edges[url].add(resolved)
            if target.fragment:
                require(unquote(target.fragment) in pages[resolved].ids,
                        f"{url}: missing anchor {href}")
    for asset in page.assets:
        target = urlsplit(urljoin(url, asset))
        if target.netloc == urlsplit(SITE).netloc:
            require((ROOT / unquote(target.path.lstrip("/"))).is_file(),
                    f"{url}: missing image {asset}")

# Keep the two main search landing pages distinct and prevent drift between
# visible destination cards, canonical metadata and structured data.
for path, phrase, card_class in (
    ("", "bihar tourism", "destination-card"),
    ("places-to-visit-in-bihar.html", "best places to visit in bihar", "circuit-card"),
):
    url = SITE + path
    require(url in pages, f"{url}: missing search landing page")
    if url not in pages:
        continue
    page = pages[url]
    require(phrase in " ".join(page.title).casefold(), f"{url}: missing primary search topic in title")
    require(phrase in " ".join(page.h1).casefold(), f"{url}: missing primary search topic in H1")
    for field in ("og:title", "twitter:title"):
        require(page.meta.get(field) == page.title, f"{url}: {field} differs from title")
    for field in ("og:description", "twitter:description"):
        require(page.meta.get(field) == page.meta.get("description"), f"{url}: {field} differs from description")

    nodes = []
    for raw in page.jsonld:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue  # Already reported above.
        if isinstance(data, dict):
            nodes.extend(data.get("@graph", [data]))
    lists = [node for node in nodes if node.get("@type") == "ItemList"]
    require(len(lists) == 1, f"{url}: expected one destination ItemList")
    if len(lists) == 1:
        items = lists[0].get("itemListElement", [])
        expected = [urljoin(url, href) for href in page.card_links.get(card_class, [])]
        require(len(expected) == len(set(expected)) == lists[0].get("numberOfItems") == len(items) == 13,
                f"{url}: destination list count or uniqueness differs from the 13 visible cards")
        require([item.get("url") for item in items] == expected,
                f"{url}: structured destinations do not match visible cards in order")
        require([item.get("position") for item in items] == list(range(1, len(items) + 1)),
                f"{url}: destination list positions are not sequential")
        require(any(node.get("mainEntity") == {"@id": lists[0].get("@id")} for node in nodes),
                f"{url}: page must reference its destination ItemList")

# A travel-blog article must have matching social metadata and visible dates.
# If it describes an event, keep its public date range and canonical URL in sync.
for url, page in pages.items():
    nodes = []
    for raw in page.jsonld:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue  # Already reported above.
        if isinstance(data, dict):
            nodes.extend(data.get("@graph", [data]))
    articles = [node for node in nodes if node.get("@type") == "BlogPosting"]
    if not articles:
        continue
    require(len(articles) == 1, f"{url}: expected one BlogPosting")
    article = articles[0]
    require(article.get("headline") in page.h1, f"{url}: BlogPosting headline differs from H1")
    require(article.get("url") == url and article.get("mainEntityOfPage") == url,
            f"{url}: BlogPosting URL differs from canonical")
    require([article.get("description")] == page.meta.get("description"),
            f"{url}: BlogPosting description differs from metadata")
    for field in ("og:title", "twitter:title"):
        require(page.meta.get(field) == page.title, f"{url}: {field} differs from title")
    for field in ("og:description", "twitter:description"):
        require(page.meta.get(field) == page.meta.get("description"), f"{url}: {field} differs from description")
    for field in ("datePublished", "dateModified"):
        require(article.get(field) in page.visible_dates, f"{url}: {field} is not visible in the article")
    for event in (node for node in nodes if node.get("@type") == "Event"):
        require(event.get("url") == url, f"{url}: Event URL differs from canonical")
        require(article.get("about") == {"@id": event.get("@id")},
                f"{url}: BlogPosting does not reference the event")
        start, end = event.get("startDate"), event.get("endDate")
        require(start in page.visible_dates and end in page.visible_dates,
                f"{url}: Event date range is not visible")
        try:
            require(date.fromisoformat(start) <= date.fromisoformat(end),
                    f"{url}: Event is scheduled to end before it starts")
        except (ValueError, TypeError):
            errors.append(f"{url}: invalid Event date range")
        require(bool(event.get("location", {}).get("address", {}).get("addressLocality")),
                f"{url}: Event is missing its location")

# Ensure the Prakash Parv article remains discoverable from the relevant guides.
parv = SITE + "patna-sahib-360th-prakash-parv-2027.html"
require(parv in pages, "Missing Prakash Parv blog article")
for source in ("", "destination-harmandir.html", "circuit-sikh.html",
               "experience-see.html", "places-to-visit-in-bihar.html"):
    require(parv in edges.get(SITE + source, set()),
            f"{SITE + source}: missing link to the Prakash Parv article")

for label, values in (("title", titles), ("description", descriptions), ("h1", headings)):
    for value, count in Counter(values).items():
        require(count == 1, f"Duplicate {label}: {value}")

pending = [SITE]
while pending:
    for linked in edges.get(pending.pop(), set()) - reachable:
        reachable.add(linked)
        pending.append(linked)
require(set(pages) <= reachable, "Pages unreachable from homepage: " + ", ".join(sorted(set(pages) - reachable)))

if errors:
    raise SystemExit("\n".join(errors))
print(f"SEO checks passed for {len(pages)} pages and {len(locations)} sitemap URLs.")
