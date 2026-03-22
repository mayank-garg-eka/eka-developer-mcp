from fastmcp import FastMCP
from eka_developer_mcp.content.loader import load_index, fetch_page_content


def register_get_page(mcp: FastMCP) -> None:

    @mcp.tool()
    async def get_page(query: str) -> dict:
        """
        Fetch the full markdown content of a specific Eka Care documentation page.

        Matches by page title or URL path substring. Returns the raw markdown content
        of the first matching page. Use list_sections or search_docs first to find
        the exact title or path you need.

        Args:
            query: Page title or partial URL path (e.g. "client-login", "authentication",
                   "book-appointment-slot").

        Returns:
            Page title, URL, section, and full markdown content.
        """
        index = await load_index()
        q = query.lower()

        matches = [
            p for p in index.pages
            if q in p.title.lower() or q in p.url.lower()
        ]

        if not matches:
            return {
                "error": f"No page found matching '{query}'. "
                         "Try list_sections to browse all available pages."
            }

        page = matches[0]
        content = await fetch_page_content(page)

        return {
            "title": page.title,
            "url": page.url,
            "section": page.section,
            "content": content,
        }
