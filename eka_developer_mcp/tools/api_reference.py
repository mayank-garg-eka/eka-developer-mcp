from fastmcp import FastMCP
from eka_developer_mcp.content.loader import load_index, fetch_page_content


def register_api_reference(mcp: FastMCP) -> None:

    @mcp.tool()
    async def get_api_reference(endpoint_or_topic: str) -> dict:
        """
        Get detailed API reference documentation for a specific Eka Care endpoint or topic.

        Searches within the API reference sections (authorization, appointments, patients,
        health-ai, etc.) and returns the full reference page content including HTTP method,
        path, request/response schemas, and examples.

        Args:
            endpoint_or_topic: Endpoint name or topic (e.g. "book appointment", "client login",
                               "create session", "upload voice", "medication search").

        Returns:
            Matching API reference pages with full content.
        """
        index = await load_index()
        q = endpoint_or_topic.lower()

        # Focus on api-reference pages first
        api_pages = [p for p in index.pages if "api-reference" in p.url or "integrations" in p.url]
        matches = [p for p in api_pages if q in p.title.lower() or q in p.url.lower()]

        # Fall back to broader search if nothing found in api-reference
        if not matches:
            matches = [p for p in index.pages if q in p.title.lower() or q in p.url.lower()]

        if not matches:
            return {
                "error": f"No API reference found for '{endpoint_or_topic}'. "
                         "Try search_docs to find what you're looking for."
            }

        results = []
        for page in matches[:5]:  # fetch up to 5 matching pages
            content = await fetch_page_content(page)
            results.append({
                "title": page.title,
                "url": page.url,
                "section": page.section,
                "content": content,
            })

        return {
            "query": endpoint_or_topic,
            "count": len(results),
            "pages": results,
        }

    @mcp.tool()
    async def get_code_example(topic: str) -> dict:
        """
        Get code examples for integrating a specific Eka Care API or feature.

        Fetches documentation pages related to the topic and extracts code blocks
        (curl, Python, TypeScript, Go, etc.). Great for getting started quickly
        with a specific API without reading all the docs.

        Args:
            topic: What you want a code example for (e.g. "book appointment", "authenticate",
                   "search medication", "upload lab report", "start assessment").

        Returns:
            Pages containing code examples for the topic, with full content so you
            can extract the relevant code blocks.
        """
        index = await load_index()
        q = topic.lower()

        # Prefer cookbook and getting-started pages for examples
        priority_pages = [
            p for p in index.pages
            if any(kw in p.url for kw in ["cookbook", "getting-started", "quickstart", "examples", "overview"])
            and (q in p.title.lower() or q in p.url.lower() or q in p.section.lower())
        ]

        # Also include direct API reference matches
        api_matches = [
            p for p in index.pages
            if q in p.title.lower() or q in p.url.lower()
        ]

        seen = set()
        candidates = []
        for p in priority_pages + api_matches:
            if p.url not in seen:
                seen.add(p.url)
                candidates.append(p)

        if not candidates:
            return {
                "error": f"No pages found for topic '{topic}'. "
                         "Try search_docs to explore what's available."
            }

        results = []
        for page in candidates[:4]:  # fetch up to 4 pages
            content = await fetch_page_content(page)
            # Only include pages that actually have code blocks
            if "```" in content:
                results.append({
                    "title": page.title,
                    "url": page.url,
                    "content": content,
                })

        if not results:
            # Fall back: return content even without explicit code blocks
            for page in candidates[:2]:
                content = await fetch_page_content(page)
                results.append({"title": page.title, "url": page.url, "content": content})

        return {
            "topic": topic,
            "count": len(results),
            "pages": results,
        }
