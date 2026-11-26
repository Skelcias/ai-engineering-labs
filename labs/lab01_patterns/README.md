# Lab 01 · Workflow patterns

Hand-coded implementations of the workflow patterns from Anthropic's
[Building Effective Agents](https://www.anthropic.com/research/building-effective-agents),
all applied to one use case: **customer support for an online shop**.
Each pattern is scored against the same ground truth, so they can be compared on accuracy, cost and latency.

> Status: 🚧 in progress. Pattern 01 runs end to end; the others are not started yet.

## Use case

A customer writes a message. The system must:
1. understand the request (intent) and extract the order number, **only if it is written in the message**;
2. check in code that the order exists;
3. draft a short reply that never claims an action it cannot perform (cancel, refund, ship).

Design rule: **the LLM extracts and writes; the code decides.**

## Data

| File | Content | Source |
|---|---|---|
| `data/messages.json` | 120 customer messages, 6 intents × 20, with ground truth (`order_id` for 39 rows, `refund_amount` for 3) | [Bitext customer support dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) |
| `data/carts.json` | 208 carts used as "orders" | [DummyJSON](https://dummyjson.com/docs/carts) |

Preparation scripts are in `scripts/` (`prepare_messages.py`, `fetch_carts.py`).

## Patterns

| Script | Pattern | Status |
|---|---|---|
| `src/00_hello.py` | Structured output sanity check | ✅ |
| `src/01_chain.py` | Prompt chaining: LLM (extract) → code (check) → LLM (reply) | 🚧 |
| `src/02_router.py` | Routing | ⏳ |
| `src/03`–`05` | Parallelization, orchestrator-workers, evaluator-optimizer | ⏳ |
| `src/06_agent.py` | Agent (tool-calling loop) | ⏳ |

## Metrics

The same metrics for every pattern, per message and then aggregated:

- `intent_ok`: predicted intent equals the expected one;
- `order_ok`: predicted `order_id` equals the expected one (`None` for `None` counts as correct);
- `hallucination`: an id is predicted when none is written in the message (rate over messages without an id);
- `parse_failed`: the structured output could not be used;
- input, output and reasoning tokens, latency, estimated cost.

Each run writes `results/<script>_<reasoning_effort>_<provider>.jsonl` (one line per message)
and a JSON summary `results/<script>_results_<reasoning_effort>_<provider>.json`.

## Results

First run of `01_chain` (OpenAI, `reasoning_effort="medium"` on both LLM steps, 10 messages):

| Intent acc. | Order id acc. | Hallucination | Parse failures | Avg latency | Cost (10 msgs) |
|---|---|---|---|---|---|
| 100 % | 100 % | n/a | 0 | 2.8 s | $0.0011 |

⚠️ Not meaningful yet: the 10-message sample contains a single intent (`cancel_order`),
because the dataset is sorted by intent. Next run: a stratified sample covering all 6 intents.

## Run it

```bash
uv sync
uv run python labs/lab01_patterns/src/01_chain.py   # 20 API calls (10 messages × 2 steps)
```

Requires an `OPENAI_API_KEY` in a `.env` file at the repo root.
