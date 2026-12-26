from dataclasses import dataclass, field
from typing import Callable, Dict, List, Any


@dataclass
class MessageContext:
    transport: str
    headers: Dict[str, str] = field(default_factory=dict)
    payload: Dict[str, Any] = field(default_factory=dict)
    properties: Dict[str, Any] = field(default_factory=dict)


Mediator = Callable[[MessageContext], MessageContext]


class SynapseLiteEngine:
    def __init__(self) -> None:
        self.sequences: Dict[str, List[Mediator]] = {}
        self.endpoints: Dict[str, Callable[[MessageContext], Dict[str, Any]]] = {}
        self.proxies: Dict[str, Dict[str, Any]] = {}

    def register_sequence(self, name: str, mediators: List[Mediator]) -> None:
        self.sequences[name] = mediators

    def register_endpoint(self, name: str, handler: Callable[[MessageContext], Dict[str, Any]]) -> None:
        self.endpoints[name] = handler

    def register_proxy(self, name: str, in_seq: str, endpoint: str, out_seq: str) -> None:
        self.proxies[name] = {"in_seq": in_seq, "endpoint": endpoint, "out_seq": out_seq}

    def mediate(self, proxy_name: str, msg: MessageContext) -> Dict[str, Any]:
        proxy = self.proxies[proxy_name]
        for m in self.sequences[proxy["in_seq"]]:
            msg = m(msg)

        raw_response = self.endpoints[proxy["endpoint"]](msg)
        msg.properties["endpoint_response"] = raw_response

        for m in self.sequences[proxy["out_seq"]]:
            msg = m(msg)

        return msg.properties["endpoint_response"]


def log_mediator(stage: str) -> Mediator:
    def _med(ctx: MessageContext) -> MessageContext:
        print(f"[Synapse-{stage}] transport={ctx.transport} payload={ctx.payload}")
        return ctx
    return _med


def enrich_mediator(ctx: MessageContext) -> MessageContext:
    ctx.headers["X-ESB-Routed-By"] = "SynapseLite"
    ctx.payload["currency"] = ctx.payload.get("currency", "EUR")
    return ctx


if __name__ == "__main__":
    engine = SynapseLiteEngine()
    engine.register_sequence("in_main", [log_mediator("IN"), enrich_mediator])
    engine.register_endpoint("order_ep", lambda ctx: {"status": "ACCEPTED", "item": ctx.payload.get("item")})
    engine.register_sequence("out_main", [log_mediator("OUT")])
    engine.register_proxy("OrderProxy", "in_main", "order_ep", "out_main")

    sample = MessageContext(transport="HTTP", payload={"item": "Perfume-A", "qty": 2})
    result = engine.mediate("OrderProxy", sample)
    print("Final Result:", result)