from fastmcp import FastMCP
from eka_developer_mcp.content.loader import load_index


def register_list_sections(mcp: FastMCP) -> None:

    @mcp.tool()
    async def list_sections() -> dict:
        """
        List all sections and pages available in the Eka Care developer documentation.

        Returns a structured overview of all API areas, guides, SDKs, and references
        available at developer.eka.care. Use this as your starting point to discover
        what Eka's APIs can do before drilling into specifics.

        Returns:
            A dict with 'sections', each containing a list of pages with title and URL.
        """
        index = await load_index()
        return {
            "total_pages": len(index.pages),
            "sections": {
                section: [{"title": p.title, "url": p.url, "description": p.description} for p in pages]
                for section, pages in index.sections.items()
            },
        }
