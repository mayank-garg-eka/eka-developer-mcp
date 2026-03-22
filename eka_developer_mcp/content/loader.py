"""
Fetches and caches documentation from developer.eka.care.

On startup: reads llms.txt to build a page index.
On demand: fetches individual page .md content and caches it.
"""

import os
import re
import logging
from dataclasses import dataclass, field
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# Override via EKA_LLMS_TXT_URL env var for local testing:
#   EKA_LLMS_TXT_URL=http://localhost:8001/llms.txt
LLMS_TXT_URL = os.environ.get("EKA_LLMS_TXT_URL", "https://developer.eka.care/llms.txt")
BASE_DOCS_URL = "https://developer.eka.care"
FETCH_TIMEOUT = 15.0


@dataclass
class DocPage:
    title: str
    url: str
    section: str
    description: str = ""
    content: Optional[str] = None  # fetched on demand


@dataclass
class DocIndex:
    pages: list[DocPage] = field(default_factory=list)
    # section name -> list of pages in that section
    sections: dict[str, list[DocPage]] = field(default_factory=dict)

    def find_by_path(self, query: str) -> list[DocPage]:
        """Find pages whose URL path or title contains the query string (case-insensitive)."""
        q = query.lower()
        return [p for p in self.pages if q in p.url.lower() or q in p.title.lower()]


_index: Optional[DocIndex] = None


def _parse_llms_txt(content: str) -> DocIndex:
    """
    Parse llms.txt format:
      # Section heading (optional)
      - [Title](url): description
      or plain URLs on lines
    """
    index = DocIndex()
    current_section = "General"

    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue

        # Section heading: ## Section Name or # Section Name
        if line.startswith("#"):
            current_section = line.lstrip("#").strip()
            continue

        # Markdown link format: - [Title](url): description  OR  [Title](url)
        md_link = re.match(r"-?\s*\[([^\]]+)\]\(([^)]+)\)(?::\s*(.*))?", line)
        if md_link:
            title, url, description = md_link.group(1), md_link.group(2), md_link.group(3) or ""
            page = DocPage(title=title.strip(), url=url.strip(), section=current_section, description=description.strip())
            index.pages.append(page)
            index.sections.setdefault(current_section, []).append(page)
            continue

        # Plain URL format
        if line.startswith("http"):
            url = line.split()[0]
            title = url.rstrip("/").split("/")[-1].replace("-", " ").replace(".md", "").title()
            page = DocPage(title=title, url=url, section=current_section)
            index.pages.append(page)
            index.sections.setdefault(current_section, []).append(page)

    return index


async def load_index() -> DocIndex:
    """Fetch llms.txt and build the doc index. Cached after first call."""
    global _index
    if _index is not None:
        return _index

    logger.info(f"Fetching doc index from {LLMS_TXT_URL}")
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        response = await client.get(LLMS_TXT_URL)
        response.raise_for_status()

    _index = _parse_llms_txt(response.text)
    logger.info(f"Loaded {len(_index.pages)} pages across {len(_index.sections)} sections")
    return _index


async def fetch_page_content(page: DocPage) -> str:
    """Fetch and cache the markdown content of a doc page.

    Mintlify serves markdown at <page_url>.md — we append the suffix so we get
    plain markdown back instead of the full HTML page.
    """
    if page.content is not None:
        return page.content

    url = page.url
    # Append .md for Mintlify sites to get markdown instead of HTML.
    # Skip if the URL already has an extension or is not on developer.eka.care.
    if BASE_DOCS_URL in url and not url.endswith(".md"):
        url = url + ".md"

    logger.debug(f"Fetching page content: {url}")
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()

    page.content = response.text
    return page.content


def invalidate_cache() -> None:
    """Clear the in-memory index and page content cache."""
    global _index
    _index = None
    logger.info("Doc index cache cleared")
