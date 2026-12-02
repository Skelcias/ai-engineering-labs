from .contract import SupportResult, Intent
import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import get_args

from tqdm import tqdm


def score(result: SupportResult, row: dict) -> dict:
    if result.error is None:
        expected_intent = row["intent"]
        expected_order_id = row["expected"].get("order_id", None)
        pred_order_id = result.order_id
        intent_ok = result.intent == expected_intent
        order_ok = pred_order_id == expected_order_id
        hallucination = expected_order_id is None and pred_order_id is not None

        return {
            "intent_ok": intent_ok,
            "order_ok": order_ok,
            "hallucination": hallucination,
        }
    else:
        return {
            "intent_ok": False,
            "order_ok": False,
            "hallucination": False,
        }


def load_eval_set(
    dataset_path: Path, edge_cases_path: Path, n_per_intent: int | None = 5
) -> list[dict]:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    edge_cases = json.loads(edge_cases_path.read_text(encoding="utf-8"))
    dataset_filtered = [
        x
        for intent in get_args(Intent)
        for x in [m for m in dataset if m["intent"] == intent][:n_per_intent]
    ]
    return dataset_filtered + edge_cases


# Unit price per token in USD (Standard tier <= 272k tokens).
# Reasoning tokens are billed as output tokens and already counted in output_tokens.
INPUT_TOKEN_PRICE = 0.10 / 1_000_000
OUTPUT_TOKEN_PRICE = 0.50 / 1_000_000


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return round(ordered[rank - 1], 2)


def _rate(numerator: int, denominator: int) -> float | None:
    """Percentage, or None when there is nothing to measure."""
    return round(100 * numerator / denominator, 2) if denominator else None


def summarize(records: list[dict]) -> dict:
    """Aggregate scored records (one per message) into metrics and KPIs.

    Errors count as failures in every accuracy (their scores are all False).
    Hallucination rate is measured only on messages without an expected order id.
    """
    n = len(records)
    no_id = [r for r in records if r["expected_order_id"] is None]

    by_intent = {}
    for intent in sorted({r["expected_intent"] for r in records}):
        rows = [r for r in records if r["expected_intent"] == intent]
        by_intent[intent] = _rate(sum(r["intent_ok"] for r in rows), len(rows))

    input_tokens = sum(r["input_tokens"] for r in records)
    output_tokens = sum(r["output_tokens"] for r in records)
    latencies = [r["latency_s"] for r in records if r["error"] is None]

    return {
        "n_messages": n,
        "metrics": {
            "intent_accuracy": _rate(sum(r["intent_ok"] for r in records), n),
            "order_accuracy": _rate(sum(r["order_ok"] for r in records), n),
            "hallucination_rate": _rate(
                sum(r["hallucination"] for r in no_id), len(no_id)
            ),
            "error_rate": _rate(sum(r["error"] is not None for r in records), n),
            "intent_accuracy_by_intent": by_intent,
        },
        "kpis": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "reasoning_tokens": sum(r["reasoning_tokens"] for r in records),
            "total_cost_usd": round(
                input_tokens * INPUT_TOKEN_PRICE + output_tokens * OUTPUT_TOKEN_PRICE, 6
            ),
            "latency_p50_s": _percentile(latencies, 50),
            "latency_p95_s": _percentile(latencies, 95),
        },
    }


def run_eval(
    run_fn: Callable[[str], SupportResult],
    dataset: list[dict],
    name: str,
    config: dict,
    results_dir: Path,
) -> dict:
    """Run a pattern on every message, score it, and write the results."""
    results_dir.mkdir(parents=True, exist_ok=True)
    records = []
    with (results_dir / f"{name}.jsonl").open("w", encoding="utf-8") as f:
        for row in tqdm(dataset, desc=name):
            result = run_fn(row["instruction"])
            record = {
                "instruction": row["instruction"],
                "source": row.get("source", "bitext"),
                "expected_intent": row["intent"],
                "expected_order_id": row["expected"].get("order_id"),
                **result.model_dump(),
                **score(result, row),
            }
            records.append(record)
            f.write(json.dumps(record) + "\n")
            f.flush()

    summary = {"name": name, "config": config, **summarize(records)}
    (results_dir / f"{name}_summary.json").write_text(
        json.dumps(summary, indent=4), encoding="utf-8"
    )
    return summary
