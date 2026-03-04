"""
MCP Client — Swiggy Dineout only (for now).
Reads OAuth token directly from ~/.mcp-auth/mcp-remote-0.1.36/
"""

import json
import logging
from pathlib import Path
from typing import Any

from mcp import ClientSession
from mcp.client.sse import sse_client
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

MCP_AUTH_DIR = Path.home() / ".mcp-auth" / "mcp-remote-0.1.36"


def get_token() -> str | None:
    """
    Read access_token from any *_tokens.json file in mcp-remote's auth dir.
    Prints all keys found so we can debug the structure.
    """
    token_files = list(MCP_AUTH_DIR.glob("*_tokens.json"))
    if not token_files:
        logger.warning(f"No token files found in {MCP_AUTH_DIR}")
        return None

    for f in token_files:
        data = json.loads(f.read_text())
        logger.info(f"Token file {f.name} keys: {list(data.keys())}")
        # Try common key names
        for key in ("access_token", "accessToken", "token", "id_token"):
            if key in data:
                logger.info(f"Found token under key '{key}'")
                return data[key]

    logger.warning("No access token found in any token file")
    return None


async def get_all_tools() -> list[dict]:
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        async with sse_client(settings.swiggy_dineout_url, headers=headers) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                tools = [
                    {
                        "name": f"dineout__{t.name}",
                        "description": f"[DINEOUT] {t.description}",
                        "input_schema": t.inputSchema,
                    }
                    for t in result.tools
                ]
                logger.info(f"Loaded {len(tools)} dineout tools: {[t['name'] for t in tools]}")
                return tools
    except Exception as e:
        logger.error(f"Failed to load dineout tools: {e}")
        return []


async def call_tool(tool_name: str, tool_input: dict) -> Any:
    _, actual_tool = tool_name.split("__", 1)
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        async with sse_client(settings.swiggy_dineout_url, headers=headers) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(actual_tool, tool_input)
                if result.content:
                    return "\n".join(
                        b.text for b in result.content if hasattr(b, "text")
                    )
                return "No result returned."
    except Exception as e:
        logger.error(f"Tool call failed [{tool_name}]: {e}")
        return f"Error: {str(e)}"