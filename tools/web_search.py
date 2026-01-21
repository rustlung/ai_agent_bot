from langchain.tools import tool
from duckduckgo_search import DDGS
from duckduckgo_search.exceptions import RateLimitException

from logger import setup_logging

logger = setup_logging()


@tool("web_search")
def web_search(query: str) -> str:
    """Search the web with DuckDuckGo and return top results."""
    logger.info("Tool selected: web_search | query=%s", query)
    results = []
    try:
        with DDGS() as ddgs:
            try:
                for item in ddgs.text(query, max_results=5):
                    title = item.get("title", "No title")
                    href = item.get("href", "")
                    body = item.get("body", "")
                    results.append(f"- {title}\n  {href}\n  {body}")
            except RateLimitException:
                logger.warning("DuckDuckGo rate limit, retrying with lite backend")
                for item in ddgs.text(query, max_results=5, backend="lite"):
                    title = item.get("title", "No title")
                    href = item.get("href", "")
                    body = item.get("body", "")
                    results.append(f"- {title}\n  {href}\n  {body}")
    except RateLimitException:
        logger.warning("DuckDuckGo rate limit")
        return "Поиск DuckDuckGo временно ограничен (rate limit). Попробуйте повторить позже."
    except Exception as exc:  # noqa: BLE001
        logger.exception("DuckDuckGo search error")
        return f"Ошибка поиска: {exc}"
    if not results:
        return "No results found."
    return "\n".join(results)
