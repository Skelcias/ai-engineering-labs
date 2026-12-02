from pydantic import BaseModel, ConfigDict
from typing import Literal

Intent = Literal[
    "cancel_order",
    "track_order",
    "change_shipping_address",
    "get_refund",
    "complaint",
    "contact_human_agent",
]
Status = Literal["need_order_id", "order_not_found", "ok"]


class SupportResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: Intent | None = None
    order_id: int | None = None
    status: Status | None = None
    reply: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    latency_s: float = 0
    error: str | None = None
