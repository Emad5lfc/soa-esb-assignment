from mcp.server.fastmcp import FastMCP

mcp = FastMCP("InventoryMCP")

STOCK = {
    "PERF-01": {"name": "Amber Noir", "qty": 12, "unit_price_eur": 45.0},
    "PERF-02": {"name": "Citrus Mist", "qty": 0, "unit_price_eur": 32.0},
}


@mcp.tool()
def check_stock(sku: str, quantity: int) -> dict:
    item = STOCK.get(sku)
    if not item:
        return {"available": False, "reason": "SKU_NOT_FOUND"}
    available = item["qty"] >= quantity
    return {
        "sku": sku,
        "name": item["name"],
        "available": available,
        "remaining_qty": item["qty"],
        "unit_price_eur": item["unit_price_eur"],
    }


if __name__ == "__main__":
    mcp.run()