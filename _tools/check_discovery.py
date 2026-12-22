"""Check generated Sphinx output locally or the public documentation after rollout."""

import argparse
import concurrent.futures
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
from urllib.parse import unquote, urlparse
from urllib.request import urlopen
from xml.etree import ElementTree

ORIGIN = "https://docs.blazium.app"
REFERENCE = json.loads((Path(__file__).resolve().parents[1] / "class-reference.json").read_text(encoding="utf-8"))


class PageHead(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.open_graph = []
        self.json_ld = []
        self.collect = False
        self.markdown = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("property") == "og:url":
            self.open_graph.append(values.get("content"))
        if tag == "link" and values.get("rel") == "canonical":
            self.canonical.append(values.get("href"))
        if tag == "link" and values.get("type") == "text/markdown" and values.get("rel") == "alternate":
            self.markdown.append(values["href"])
        if tag == "script" and values.get("type") == "application/ld+json":
            self.collect = True

    def handle_data(self, text):
        if self.collect:
            self.json_ld.append(json.loads(text))

    def handle_endtag(self, tag):
        if tag == "script":
            self.collect = False


def check(directory=None):
    def read(url):
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != "docs.blazium.app" or ".." in unquote(parsed.path):
            raise ValueError(f"Unexpected URL in docs index: {url}")
        if directory:
            path = directory / (unquote(parsed.path).lstrip("/") or "index.html")
            return path.read_text(encoding="utf-8")
        for attempt in range(3):
            try:
                with urlopen(url, timeout=25) as response:
                    if response.status != 200 or urlparse(response.url).netloc != parsed.netloc:
                        raise ValueError(f"Unexpected response for {url}")
                    return response.read().decode("utf-8")
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)

    if f"sitemap: {ORIGIN}/sitemap.xml" not in read(ORIGIN + "/robots.txt").lower():
        raise ValueError("Missing sitemap in robots.txt")
    version = REFERENCE["blazium"]
    if f"Blazium {version}" not in read(ORIGIN + "/llms.txt"):
        raise ValueError("Incorrect reference version in llms.txt")
    full = read(ORIGIN + "/llms-full.txt")
    sitemap = ElementTree.fromstring(read(ORIGIN + "/sitemap.xml"))
    urls = [element.text for element in sitemap.findall(".//{*}loc")]
    if ORIGIN + "/" not in urls or ORIGIN + "/classes/index.html" not in urls or len(set(urls)) != len(urls):
        raise ValueError("Missing or duplicate sitemap entries")
    indexed = set(re.findall(r"\]\((https://docs\.blazium\.app/[^)]*)\)", full))
    if set(urls) != indexed:
        raise ValueError("Sitemap and complete index differ")

    def verify_page(url):
        head = read(url).split("</head>", 1)[0]
        if re.search(r"https?://(?:localhost|127\.0\.0\.1)\b", head):
            raise ValueError(f"Local URL in metadata for {url}")
        parsed = PageHead()
        parsed.feed(head)
        if parsed.canonical != [url]:
            raise ValueError(f"Wrong canonical for {url}: {parsed.canonical}")
        if parsed.open_graph and parsed.open_graph != [url]:
            raise ValueError(f"Wrong Open Graph URL for {url}: {parsed.open_graph}")
        if not any(item.get("url") == url and item.get("version") == version for item in parsed.json_ld):
            raise ValueError(f"Missing or outdated structured data for {url}")
        for path in parsed.markdown:
            body = read(path)
            if not body.strip() or "<html" in body[:300].lower():
                raise ValueError(f"Bad Markdown alternate {path}")
        if not directory:
            time.sleep(0.35)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(verify_page, urls))
    print(f"Verified {len(urls)} documentation pages, canonical links, JSON-LD, robots and indexes for {version}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, help="Local HTML output, otherwise use production")
    options = parser.parse_args()
    check(options.directory)
