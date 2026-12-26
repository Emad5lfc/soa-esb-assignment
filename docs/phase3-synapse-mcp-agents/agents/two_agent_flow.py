import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional
from urllib import request as urlrequest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT_DIR = Path(__file__).resolve().parent.parent
INVENTORY_SERVER = ROOT_DIR / "mcp_servers" / "inventory_server.py"
ORDER_SERVER = ROOT_DIR / "mcp_servers" / "order_server.py"


def call_llm_chat(system_prompt: str, user_prompt: str) -> Optional[str]:
    base_url = os.getenv("LLM_BASE_URL", "").rstrip("/")
    api_key = os.getenv("LLM_API_KEY", "")
    model = os.getenv("LLM_MODEL", "openai/gpt-4o-mini")
    if not base_url or not api_key:
        return None

    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }).encode("utf-8")

    req = urlrequest.Request(
        f"{base_url}/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlrequest.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]


async def call_mcp_tool(server_script: Path, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_script)],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments)
            text = result.content[0].text if result.content else "{}"
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"raw": text}


async def run_two_agent_flow(customer_id: str, sku: str, quantity: int, max_budget_eur: float = 300.0) -> None:
    print("=== [Agent A: Inventory & Quote] Checking InventoryMCP ===")
    stock_info = await call_mcp_tool(INVENTORY_SERVER, "check_stock", {"sku": sku, "quantity": quantity})
    print("Stock Result:", stock_info)

    if not stock_info.get("available"):
        print("Flow stopped: item unavailable or SKU not found.")
        return

    total_eur = float(stock_info["unit_price_eur"]) * quantity
    quote = {
        "customer_id": customer_id,
        "sku": sku,
        "quantity": quantity,
        "unit_price_eur": stock_info["unit_price_eur"],
        "total_eur": total_eur,
    }

    llm_note_a = call_llm_chat(
        "You are Agent A. Summarize the inventory quote concisely in one line.",
        json.dumps(quote),
    )
    print("Agent A Quote:", llm_note_a or f"[Fallback] Quote ready: {quote}")

    print("\n=== [Agent B: Order & Compliance] Validating & Calling OrderMCP ===")
    approved = total_eur <= max_budget_eur
    llm_decision = call_llm_chat(
        "You are Agent B. Reply only APPROVED or REJECTED based on budget.",
        f"total_eur={total_eur}, max_budget_eur={max_budget_eur}",
    )
    if llm_decision and "REJECTED" in llm_decision.upper():
        approved = False

    if not approved:
        print(f"Order rejected: total {total_eur} EUR exceeds budget {max_budget_eur} EUR.")
        return

    order_result = await call_mcp_tool(
        ORDER_SERVER,
        "create_order",
        {
            "customer_id": customer_id,
            "sku": sku,
            "quantity": quantity,
            "total_eur": total_eur,
        },
    )
    print("Confirmed Order:", order_result)


if __name__ == "__main__":
    asyncio.run(run_two_agent_flow(customer_id="CUST-101", sku="PERF-01", quantity=2))