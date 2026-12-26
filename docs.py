"""Two tools backed by a local copy of Lanchain's documentation"""

import re
from pathlib import Path

import httpx
from fastmcp import FastMCP

DOCS_URL = "https://docs.langchain.com/llms-full.txt"
CACHE_FILE = Path(__file__).with_name(name="llms-full.txt")
DOWNLOAD_TIMEOUT_SECONS = 60


def load_docs() -> dict[str, str]:
    """Download the export once and index each page by it's source URL."""
    if CACHE_FILE.exists():
        text = CACHE_FILE.read_text(encoding="utf-8")
    else:
        response = httpx.get(url=DOCS_URL, timeout=DOWNLOAD_TIMEOUT_SECONS)
        response.raise_for_status()
        text = response.text

    pages = {}
    for section in re.split(pattern=r"\n# .+\nSource: ", string=text)[1:]:
        url, _, content = section.partition("\n")
        pages[url.strip()] = content.strip()

    if not pages:
        raise ValueError("No documentation pages found. Check the export format.")
    if not CACHE_FILE.exists():
        CACHE_FILE.write_text(data=text, encoding="utf-8")
    return pages

docs = load_docs()

server = FastMCP(name="mydocs")

@server.tool
def search_docs(query: str) -> list[str]:
    """Find exact documentation URLs by keyword or path, such as 'python/langchain/mcp'.

    Return one URL string from this result list to read_doc.
    """
    return [url for url in docs if query.lower() in url.lower()]

@server.tool
def read_doc(url: str) -> str:
    """Read a page using an exact URL returned by search_docs."""
    return docs.get(url, "Page not found.")


if __name__== "__main__":
    server.run(transport="stdio")