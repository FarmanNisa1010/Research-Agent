"""Free web search (DuckDuckGo) packaged as a CrewAI tool."""

from typing import Callable

from crewai.tools import BaseTool
from ddgs import DDGS
from pydantic import BaseModel, Field, PrivateAttr


class SearchInput(BaseModel):
    query: str = Field(..., description="Short search query, for example 'solar energy Pakistan 2026'")


class WebSearchTool(BaseTool):
    name: str = "web_search"
    description: str = "Search the web. Returns titles, links and short summaries."
    args_schema: type[BaseModel] = SearchInput

    _max_results: int = PrivateAttr(default=5)
    _max_searches: int = PrivateAttr(default=3)
    _count: int = PrivateAttr(default=0)
    _sources: dict = PrivateAttr(default_factory=dict)
    _on_event: Callable = PrivateAttr(default=None)

    def __init__(self, max_results: int, max_searches: int, on_event: Callable, **kwargs):
        super().__init__(**kwargs)
        self._max_results = max_results
        self._max_searches = max_searches
        self._on_event = on_event

    @property
    def sources(self) -> dict:
        """Every link the search really returned: {url: title}."""
        return self._sources

    def _run(self, query: str) -> str:
        if self._count >= self._max_searches:
            return "Search limit reached. Write the report now using the results you have."
        self._count += 1
        self._on_event(f"🔎 Searching: {query}")

        results = []
        # Try DuckDuckGo first. If it is busy, let ddgs try other free engines.
        for backend in ("duckduckgo", "auto"):
            try:
                results = DDGS(timeout=15).text(query, max_results=self._max_results, backend=backend)
            except Exception:
                results = []
            if results:
                break

        if not results:
            self._on_event("⚠️ No results for that search")
            return "No results found. Try a shorter, different query."

        lines = []
        for item in results:
            url = item.get("href", "")
            title = item.get("title", "Untitled")
            if url.startswith(("http://", "https://")):
                self._sources[url] = title
                lines.append(f"Title: {title}\nLink: {url}\nSummary: {item.get('body', '')}")
        self._on_event(f"📚 Collected {len(self._sources)} sources so far")
        return "\n\n".join(lines) or "No usable results."
