# Lab 01 · Support copilot, built pattern by pattern

A customer support copilot for an online shop, grown one workflow pattern at a time from Anthropic's
[Building Effective Agents](https://www.anthropic.com/research/building-effective-agents).
Each version adds a pattern **and** the capability or data that justifies it,
and every version is scored by the same eval harness, so progress (or regression) is measured, not claimed.

> Status: 🚧 v1 (prompt chaining) done and evaluated. v2 (routing) next.

## Use case

A customer writes a message. The copilot must:
1. understand the request (intent) and extract the order number, **only if it is written in the message**;
2. check in code that the order exists;
3. draft a short reply that never claims an action it cannot perform (cancel, refund, ship).

Design rule: **the LLM extracts and writes; the code decides.**

## Roadmap

| Version | Pattern | What it adds to the copilot | Status |
|---|---|---|---|
| v1 | Prompt chaining | extract → check order → reply | ✅ |
| v2 | Routing | a real handler per intent (e.g. human handoff without any LLM call) | ⏳ |
| v3 | Parallelization | guardrails running alongside the main flow | ⏳ |
| v4 | Orchestrator-workers | messages containing several requests | ⏳ |
| v5 | Evaluator-optimizer | LLM-as-judge scoring and rewriting replies | ⏳ |
| v6 | Agent | tool-calling loop + simple RAG over a refund policy | ⏳ |

The data grows with the patterns: delivery status on orders, a refund policy, and hand-validated
synthetic messages (ambiguous, multi-request) are added only when a version needs them.
Out of scope for this lab: multi-agent, memory, deployment.

## Data

| File | Content | Source |
|---|---|---|
| `data/messages.json` | 120 customer messages, 6 intents × 20, with ground truth (`order_id` for 39 rows, `refund_amount` for 3) | [Bitext customer support dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) |
| `data/edge_cases.json` | 7 handcrafted cases: missing id, unknown id, numeric distractors (prices, dates, phone number, street number) | handwritten |
| `data/carts.json` | 208 carts used as "orders" | [DummyJSON](https://dummyjson.com/docs/carts) |

Preparation scripts are in `scripts/` (`prepare_messages.py`, `fetch_carts.py`).

## Evaluation harness

Three layers, so that a new pattern only has to implement one function:

- **dataset**: `load_eval_set()` returns messages with their expected intent and order id;
- **contract**: every pattern returns a `SupportResult` (Pydantic, `extra="forbid"`): predictions, reply, tokens, latency, error.
  Fields are only ever added, never removed, so older versions stay comparable;
- **eval**: `run_eval(run_fn, dataset, ...)` scores each message, writes one JSONL line per message and a JSON summary.

Code: `src/support/contract.py`, `src/support/eval.py`.

### Metrics

- `intent_accuracy`, overall and per intent;
- `order_accuracy`: predicted `order_id` equals the expected one (`None` for `None` counts as correct);
- `hallucination_rate`: an id is predicted when none is written in the message (over messages without an id);
- `error_rate`: refusal or SDK exception (`openai.OpenAIError` is caught; bugs in my own code still crash);
- tokens (input, output, reasoning), p50 / p95 latency, estimated cost.

## Results

### v1 · Prompt chaining

LLM (extract, `reasoning_effort="medium"`) → code (check order) → LLM (reply, `reasoning_effort="low"`).
OpenAI, 127 messages (6 × 20 Bitext + 7 edge cases), 254 API calls.

| Intent acc. | Order id acc. | Hallucination | Errors | p50 latency | p95 latency | Cost |
|---|---|---|---|---|---|---|
| 98.4 % | 100 % | 0 % | 0 | 2.92 s | 4.19 s | $0.011 |

Findings:
- **No hallucinated order ids**, including on messages full of numbers that are not order ids.
- **Both failures share one cause**: the two "compensation" messages are labelled `get_refund` but classified as `complaint`.
  The label itself is debatable: this is a ground-truth ambiguity as much as a model error.
- **Errors propagate through the chain**: a wrong intent at step 1 gives status `ok` instead of `need_order_id`,
  so the reply never asks for the order number.
- **Context beats instructions**: sending `Order: none` to the reply step made the model ask for an order id despite
  an explicit "never ask" rule. Removing the line fixed it (0 occurrences out of 127).
- `reasoning_effort="low"` on the reply step barely changes anything on such a simple task.

### Limits

- **The baseline is near the ceiling** on Bitext messages: later versions need harder data
  (ambiguous and multi-request messages) to show what each pattern adds. This is planned in the roadmap.
- **Reply quality is not scored yet**: only intent and order id are checked. An LLM-as-judge comes with v5.
- `refund_amount` is in the ground truth but not evaluated.
- Single runs: latency varies a lot between runs, and on 127 messages one error moves accuracy by 0.8 points.

## Run it

```bash
uv sync
uv run python labs/lab01_patterns/src/01_chain.py   # 254 API calls (127 messages × 2 steps), ~$0.01
```

Set `N_PER_INTENT = 1` in `01_chain.py` for a 13-message smoke test first.
Requires an `OPENAI_API_KEY` in a `.env` file at the repo root.
Only reference runs (full dataset) are committed in `results/`.
