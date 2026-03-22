import argparse
import logging

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from eka_developer_mcp.tools.list_sections import register_list_sections
from eka_developer_mcp.tools.search import register_search
from eka_developer_mcp.tools.get_page import register_get_page
from eka_developer_mcp.tools.api_reference import register_api_reference

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_server() -> FastMCP:
    mcp = FastMCP(
        name="Eka Developer MCP",
        instructions="""
You are a guide for the Eka Care developer platform (developer.eka.care).

Use the available tools to help developers understand, navigate, and integrate
Eka's healthcare APIs. You can:
- List all available API sections and pages
- Search documentation by keyword
- Fetch full content of any documentation page
- Look up API reference details for specific endpoints
- Find code examples for common integration scenarios

Eka's APIs cover: EMR (appointments, patients, prescriptions, doctors/clinics),
Health AI (EkaScribe medical transcription, MedAssist, assessments),
Knowledge Base (medications, diagnoses, treatment protocols),
ABDM/Interoperability (ABHA, care contexts, consent management),
Lab Report parsing, and more.

Always start with list_sections or search_docs if you're unsure where to look.
        """,
    )

    @mcp.custom_route("/health", methods=["GET"])
    async def health_check(request: Request) -> PlainTextResponse:
        return PlainTextResponse("OK")

    register_list_sections(mcp)
    register_search(mcp)
    register_get_page(mcp)
    register_api_reference(mcp)

    return mcp


def main():
    parser = argparse.ArgumentParser(description="Eka Developer MCP Server")
    parser.add_argument("--transport", choices=["stdio", "http"], default="http")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    mcp = create_server()

    if args.transport == "http":
        logger.info(f"Starting HTTP server on {args.host}:{args.port}")
        mcp.run(transport="http", host=args.host, port=args.port)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
