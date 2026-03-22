from fastmcp import FastMCP
from eka_developer_mcp.content.loader import load_index, fetch_page_content


def register_search(mcp: FastMCP) -> None:

    @mcp.tool()
    async def search_docs(query: str, fetch_content: bool = False) -> dict:
        """
        Search across Eka Care developer documentation by keyword or phrase.

        Searches page titles, URLs, and descriptions. Set fetch_content=True to
        also search within the actual page text (slower — fetches matching pages).

        Args:
            query: The keyword or phrase to search for (e.g. "appointment", "ABHA", "authentication").
            fetch_content: If True, fetches and searches within page content too. Default False.

        Returns:
            A list of matching pages with title, URL, section, and optional content excerpts.
        """
        index = await load_index()
        q = query.lower()

        # First pass: search titles, URLs, descriptions
        matches = [
            p for p in index.pages
            if q in p.title.lower() or q in p.url.lower() or q in p.description.lower()
        ]

        if fetch_content and not matches:
            # Broader search: fetch pages from likely sections and search content
            candidate_sections = [s for s in index.sections if q in s.lower()]
            candidates = []
            for section in candidate_sections:
                candidates.extend(index.sections[section])

            for page in candidates[:10]:  # limit to 10 fetches
                content = await fetch_page_content(page)
                if q in content.lower():
                    matches.append(page)

        results = []
        for page in matches[:20]:  # cap results at 20
            result = {
                "title": page.title,
                "url": page.url,
                "section": page.section,
                "description": page.description,
            }
            if fetch_content and page.content:
                # Return a short excerpt around the first match
                idx = page.content.lower().find(q)
                if idx >= 0:
                    start = max(0, idx - 100)
                    end = min(len(page.content), idx + 300)
                    result["excerpt"] = page.content[start:end].strip()
            results.append(result)

        return {
            "query": query,
            "count": len(results),
            "results": results,
        }
