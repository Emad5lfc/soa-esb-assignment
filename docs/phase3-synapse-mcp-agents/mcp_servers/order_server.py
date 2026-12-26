from mcp.server.fastmcp import FastMCP
import uuid

mcp = FastMCP("OrderMCP")
ORDERS = {}


@mcp.tool()
def create_order(customer_id: str, sku: str, quantity: int, total_eur: float) -> dict:
    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    record = {
        "order_id": order_id,
        "customer_id": customer_id,
        "sku": sku,
        "quantity": quantity,
        "total_eur": total_eur,
        "status": "CONFIRMED",
    }
    ORDERS[order_id] = record
    return record


if __name__ == "__main__":
    mcp.run()