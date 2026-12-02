import json
from pathlib import Path
from pydantic import BaseModel, Field
from common.llm import complete, LLMResult
from openai import OpenAIError
from support.contract import Intent, SupportResult
from support.eval import load_eval_set, run_eval

""" Workflow n°1 : Chaining LLM -> Code -> LLM """

EXTRACT_REASONING_EFFORT = "medium"
N_PER_INTENT = None
REPLY_REASONING_EFFORT = "low"
PROVIDER = "openai"
CONFIG = {
    "provider": PROVIDER,
    "extract_reasoning_effort": EXTRACT_REASONING_EFFORT,
    "reply_reasoning_effort": REPLY_REASONING_EFFORT,
}
INTENTS_NEEDING_ID = {
    "cancel_order",
    "track_order",
    "change_shipping_address",
    "get_refund",
}
CARTS = json.loads(
    (Path(__file__).parent.parent / "data" / "carts.json").read_text(encoding="utf-8")
)
CARTS_BY_ID = {c["id"]: c for c in CARTS}


class CustomerRequest(BaseModel):
    intent: Intent
    order_id: int | None = Field(
        description="Order number if explicitly written in the message, else null"
    )
    summary: str


def extract(message, reasoning_effort: str = EXTRACT_REASONING_EFFORT) -> LLMResult:
    messages = [
        {
            "role": "system",
            "content": "You classify customer support messages for an online shop. Identify the intent, extract the order number only if it appears explicitly in the message (otherwise null, never guess), and summarize the request in one sentence.",
        },
        {"role": "user", "content": message},
    ]
    return complete(
        messages=messages,
        provider=PROVIDER,
        response_model=CustomerRequest,
        reasoning_effort=reasoning_effort,
    )


def check(
    customer_request: CustomerRequest, carts: dict[int, dict]
) -> tuple[str, dict | None]:
    intent = customer_request.intent
    order_id = customer_request.order_id

    if intent in INTENTS_NEEDING_ID and order_id is None:
        return ("need_order_id", None)
    if order_id is not None and order_id not in carts:
        return ("order_not_found", None)
    if order_id is not None:
        return ("ok", carts[order_id])
    return ("ok", None)


def draft_reply(
    client_instruction: str,
    customer_request: CustomerRequest,
    status: str,
    order: dict | None = None,
    reasoning_effort: str = REPLY_REASONING_EFFORT,
) -> LLMResult:

    user = {
        "role": "user",
        "content": f"""
                            Customer message: {client_instruction}
                            Intent: {customer_request.intent}
                            Status: {status}
                        """,
    }
    if order is not None:
        str_order = json.dumps(order)
        user["content"] += f"Order: {str_order}"
    messages = [
        {
            "role": "system",
            "content": """
            You are a customer support agent for an online shop.
            Write a short, polite reply to the customer, in the language of their message.

            Use only the facts given below. Never invent order details, dates, amounts or policies.
            You cannot perform any action yourself: never say that an order was cancelled,
            refunded, modified or shipped. Say that the request has been forwarded to the support team.

            Depending on the status:
            - need_order_id: ask the customer for their order number.
            - order_not_found: say you could not find this order number and ask them to double-check it.
            - ok: acknowledge the request in one sentence. If an order is given, mention its id
              and products. Say the request has been forwarded to the support team. Never ask for an order_id 
            """,
        },
        user,
    ]
    return complete(
        messages=messages,
        provider=PROVIDER,
        reasoning_effort=reasoning_effort,
    )


def run_chain(instruction: str, carts: dict[int, dict] = CARTS_BY_ID) -> SupportResult:
    try:
        extraction = extract(instruction)

        if extraction.parsed is not None:
            status, order = check(extraction.parsed, carts=carts)
            reply = draft_reply(
                instruction,
                customer_request=extraction.parsed,
                status=status,
                order=order,
            )
            total_input_tokens = extraction.input_tokens + reply.input_tokens
            total_output_tokens = extraction.output_tokens + reply.output_tokens
            total_reasoning_tokens = (
                extraction.reasoning_tokens + reply.reasoning_tokens
            )
            total_latency_s = extraction.latency_s + reply.latency_s
            return SupportResult(
                intent=extraction.parsed.intent,
                order_id=extraction.parsed.order_id,
                status=status,
                reply=reply.text,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                reasoning_tokens=total_reasoning_tokens,
                latency_s=total_latency_s,
                error=None,
            )
        else:
            return SupportResult(
                input_tokens=extraction.input_tokens,
                output_tokens=extraction.output_tokens,
                reasoning_tokens=extraction.reasoning_tokens,
                latency_s=extraction.latency_s,
                error="refusal",
            )
    except OpenAIError as e:
        return SupportResult(
            error=e.__class__.__name__,
        )


if __name__ == "__main__":
    dataset = load_eval_set(
        dataset_path=Path(__file__).parent.parent / "data" / "messages.json",
        edge_cases_path=Path(__file__).parent.parent / "data" / "edge_cases.json",
        n_per_intent=N_PER_INTENT,
    )
    run_tag = f"01_chain_{len(dataset)}_messages_provider_{PROVIDER}_extract-{EXTRACT_REASONING_EFFORT}_reply-{REPLY_REASONING_EFFORT}"
    summary = run_eval(
        run_chain,
        dataset,
        name=run_tag,
        config=CONFIG,
        results_dir=Path(__file__).parent.parent / "results",
    )
