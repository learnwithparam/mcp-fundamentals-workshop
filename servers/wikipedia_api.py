"""A small Wikipedia client. It calls the public Wikipedia API over HTTP."""

import httpx

API = "https://en.wikipedia.org/w/api.php"
# Wikipedia asks every program to say who it is.
HEADERS = {
    "User-Agent": "mcp-fundamentals-workshop/0.2 (https://github.com/learnwithparam/mcp-fundamentals-workshop)"
}


def _ask(**params) -> dict:
    params |= {"format": "json", "formatversion": 2}
    response = httpx.get(API, params=params, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return response.json()


def search(topic: str, limit: int = 5) -> list[str]:
    """The titles of the pages that best match a topic."""
    found = _ask(action="query", list="search", srsearch=topic, srlimit=limit)
    return [hit["title"] for hit in found["query"]["search"]]


def page(title: str) -> dict | None:
    """The title, link, summary and text of one page, or None when there is no such page."""
    found = _ask(
        action="query", prop="extracts|info", inprop="url", explaintext=1, redirects=1, titles=title
    )
    pages = found["query"].get("pages", [])
    if not pages or pages[0].get("missing") or "extract" not in pages[0]:
        return None
    text = pages[0]["extract"]
    return {
        "title": pages[0]["title"],
        "url": pages[0]["fullurl"],
        "summary": text.split("\n==")[0].strip(),
        "text": text,
    }
