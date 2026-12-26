# Phase 3 — Synapse Lite, MCP Servers & Two-Agent Flow

این پوشه شامل هسته شبیه‌ساز معماری Synapse، دو سرور MCP (`InventoryMCP` و `OrderMCP`) و جریان هماهنگی دو Agent با پشتیبانی از API سازگار با OpenAI (مانند Avalai) است.

## ساختار پوشه
- `synapse_lite/engine.py` و `synapse_lite/sample_config.json`: شبیه‌ساز سبک Sequence، Mediator، Proxy و Endpoint.
- `mcp_servers/inventory_server.py`: ابزار `check_stock` برای استعلام موجودی و قیمت واحد.
- `mcp_servers/order_server.py`: ابزار `create_order` برای ثبت سفارش با شناسه یکتا.
- `agents/two_agent_flow.py`: تعامل Agent A و Agent B و تولید خلاصه با LLM.
- `requirements.txt`: وابستگی‌های پایتون (`mcp<2` برای سازگاری با کدهای سرور روی Python 3.12).

## اجرا (PowerShell)
```powershell
\$env:LLM_BASE_URL = "[https://api.avalai.ir/v1](https://api.avalai.ir/v1)"
\$env:LLM_API_KEY  = "<YOUR_AVALAI_API_KEY>"
\$env:LLM_MODEL    = "gpt-4o-mini"

python agents/two_agent_flow.py