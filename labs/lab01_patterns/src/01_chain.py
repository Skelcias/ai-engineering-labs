import json
from tqdm import tqdm
from pathlib import Path
from typing import Literal, get_args
from pydantic import BaseModel, Field
from common.llm import complete, LLMResult
from openai import OpenAIError

""" Workflow n°1 : Chaining LLM -> Code -> LLM """
# Unit price per 1 token in USD (Standard tier <= 272k tokens)
INPUT_TOKEN_PRICE = 0.0000001  # or 1e-7 ($0.10 / 1M tokens)
OUTPUT_TOKEN_PRICE = 0.0000005  # or 5e-7 ($0.50 / 1M tokens)
REASONING_TOKEN_PRICE = 0.0000005  # or 5e-7 ($0.50 / 1M tokens)
PROVIDER = "openai"
EXTRACT_REASONING_EFFORT = "medium"
REPLY_REASONING_EFFORT = "low"
RUN_TAG = f"extract-{EXTRACT_REASONING_EFFORT}_reply-{REPLY_REASONING_EFFORT}"
Intent = Literal[
    "cancel_order",
    "track_order",
    "change_shipping_address",
    "get_refund",
    "complaint",
    "contact_human_agent",
]
INTENTS_NEEDING_ID = {
    "cancel_order",
    "track_order",
    "change_shipping_address",
    "get_refund",
}


MESSAGES_PATH = Path(__file__).parent.parent / "data" / "messages.json"
CARTS_PATH = Path(__file__).parent.parent / "data" / "carts.json"
EDGE_CASES_PATH = Path(__file__).parent.parent / "data" / "edge_cases.json"

DATA_MESSAGES = json.loads(MESSAGES_PATH.read_text(encoding="utf-8"))
CARTS = json.loads(CARTS_PATH.read_text(encoding="utf-8"))
EDGE_CASES = json.loads(EDGE_CASES_PATH.read_text(encoding="utf-8"))

CARTS_BY_ID = {c["id"]: c for c in CARTS}
DATASET = [
    x
    for intent in get_args(Intent)
    for x in [m for m in DATA_MESSAGES if m["intent"] == intent][:5]
]
COMPLETE_DATASET = DATASET + EDGE_CASES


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


def score(pred_intent, pred_order_id, row) -> dict:
    expected_intent = row["intent"]
    expected_order_id = row["expected"].get("order_id", None)
    intent_ok = pred_intent == expected_intent
    order_ok = expected_order_id == pred_order_id
    hallucination = expected_order_id is None and pred_order_id is not None

    return {
        "intent_ok": intent_ok,
        "order_ok": order_ok,
        "hallucination": hallucination,
    }


def check_reply(status: str, order: dict | None, reply: str) -> dict[str, bool]:
    pass


def run_chain(row, carts) -> dict:
    try:
        extraction = extract(row["instruction"])

        if extraction.parsed is not None:
            status, order = check(extraction.parsed, carts=carts)
            reply = draft_reply(
                row["instruction"],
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
            scores = score(
                extraction.parsed.intent, extraction.parsed.order_id, row=row
            )
            return {
                "instruction": row["instruction"],
                "expected_intent": row["intent"],
                "pred_intent": extraction.parsed.intent,
                "expected_order_id": row["expected"].get("order_id", None),
                "pred_order_id": extraction.parsed.order_id,
                "status": status,
                "reply": reply.text,
                "intent_ok": scores["intent_ok"],
                "order_ok": scores["order_ok"],
                "hallucination": scores["hallucination"],
                "error": None,
                "input_tokens": total_input_tokens,
                "output_tokens": total_output_tokens,
                "reasoning_tokens": total_reasoning_tokens,
                "latency_s": total_latency_s,
            }
        else:
            return {
                "instruction": row["instruction"],
                "expected_intent": row["intent"],
                "expected_order_id": row["expected"].get("order_id", None),
                "error": "refusal",
            }
    except OpenAIError as e:
        return {
            "instruction": row["instruction"],
            "expected_intent": row["intent"],
            "expected_order_id": row["expected"].get("order_id", None),
            "error": e.__class__.__name__,
        }


if __name__ == "__main__":
    # assert check(
    #     CustomerRequest(intent="cancel_order", order_id=7, summary="blablabla"),
    #     carts=CARTS_BY_ID,
    # ) == ("ok", CARTS_BY_ID[7])
    # assert check(
    #     CustomerRequest(intent="cancel_order", order_id=787, summary="blablabla"),
    #     carts=CARTS_BY_ID,
    # ) == ("order_not_found", None)
    # assert check(
    #     CustomerRequest(intent="cancel_order", order_id=None, summary="blablabla"),
    #     carts=CARTS_BY_ID,
    # ) == ("need_order_id", None)
    # assert check(
    #     CustomerRequest(intent="complaint", order_id=None, summary="blablabla"),
    #     carts=CARTS_BY_ID,
    # ) == ("ok", None)

    ouput_file = (
        Path(__file__).parent.parent
        / "results"
        / f"01_chain_{RUN_TAG}_{PROVIDER}_{len(COMPLETE_DATASET)}_examples.jsonl"
    )
    result_file = (
        Path(__file__).parent.parent
        / "results"
        / f"01_chain_results_{RUN_TAG}_{PROVIDER}_{len(COMPLETE_DATASET)}_examples.json"
    )
    metrics = {
        "intent_accuracy": 0,
        "order_accuracy": 0,
        "hallucinations": 0,
        "errors": 0,
    }
    kpis = {
        "input_tokens": 0,
        "output_tokens": 0,
        "reasoning_tokens": 0,
        "latency_s": 0,
        "total_cost": 0,
    }
    with ouput_file.open("w", encoding="utf-8") as f:
        for sample in tqdm(COMPLETE_DATASET, desc="Chaînage"):
            chain = run_chain(sample, carts=CARTS_BY_ID)
            if chain["error"] is None:
                metrics["intent_accuracy"] += chain["intent_ok"]
                metrics["order_accuracy"] += chain["order_ok"]
                metrics["hallucinations"] += chain["hallucination"]
                kpis["input_tokens"] += chain["input_tokens"]
                kpis["output_tokens"] += chain["output_tokens"]
                kpis["reasoning_tokens"] += chain["reasoning_tokens"]
                kpis["latency_s"] += chain["latency_s"]
            else:
                metrics["errors"] += 1
            f.write(json.dumps(chain) + "\n")
    metrics["intent_accuracy"] = (
        metrics["intent_accuracy"] / len(COMPLETE_DATASET)
    ) * 100
    metrics["order_accuracy"] = (
        metrics["order_accuracy"] / len(COMPLETE_DATASET)
    ) * 100
    nb_without_order_id = sum(
        1 for msg in COMPLETE_DATASET if msg["expected"].get("order_id") is None
    )

    metrics["hallucinations"] = (
        (metrics["hallucinations"] / nb_without_order_id) * 100
        if nb_without_order_id
        else None
    )
    kpis["output_tokens"] -= kpis[
        "reasoning_tokens"
    ]  # reasoning_tokens included also in output_tokens
    kpis["total_cost"] = (
        INPUT_TOKEN_PRICE * kpis["input_tokens"]
        + OUTPUT_TOKEN_PRICE * kpis["output_tokens"]
        + REASONING_TOKEN_PRICE * kpis["reasoning_tokens"]
    )
    kpis["latency_s"] /= len(COMPLETE_DATASET)

    overall_recap = {
        "provider": PROVIDER,
        "extract_reasoning_effort": EXTRACT_REASONING_EFFORT,
        "reply_reasoning_effort": REPLY_REASONING_EFFORT,
        "N_messages": len(COMPLETE_DATASET),
        **kpis,
        **metrics,
    }
    result_file.write_text(json.dumps(overall_recap, indent=4))
