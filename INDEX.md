# Index

Every exercise and lab, filed by domain ID (DD.SS).
`concepts/` = one notion per folder · `labs/` = cross-cutting projects.

## Concepts

| ID | Concept | Code | Status | Key result |
|---|---|---|---|---|
| 04.1 | Neurons & networks (forward pass) | [04.1](concepts/04-deep-learning/04.1-neural-network) | ✅ | NumPy MLP 784-16-16-10, He init, 13,002 params checked |
| 04.2 | Cost functions | [04.2](concepts/04-deep-learning/04.2-cost-function) | ✅ | Softmax + SSE on MLP output, stable softmax, cost bounded in [0, 2] |
| 04.3 | Gradient descent | [04.3](concepts/04-deep-learning/04.3-gradient-descent) | ✅ | 1D GD on (x − 3)², 4 learning rates: converges iff 0 < η < 1 |
| 04.4 | Backpropagation | — | ⏳ | |

## Labs

| Lab | Topic | IDs | Status |
|---|---|---|---|
| [lab01_patterns](labs/lab01_patterns) | Workflow patterns | 06.2, 07.1 | 🚧 |


## Domain IDs

**Foundations**
- **01 Math for AI**: 01.1 Linear algebra · 01.2 Probability & stats · 01.3 Derivatives, optimization
- **02 Programming & tooling**: 02.1 Advanced Python · 02.2 Algorithms, data structures · 02.3 Git, Linux, shell · 02.4 Testing & quality · 02.5 AI-assisted dev
- **03 Data & databases**: 03.1 SQL, Postgres · 03.2 pandas, Polars · 03.3 Ingestion, PDF parsing/OCR · 03.4 Vector databases · 03.5 Datasets, synthetic data

**Understand**
- **04 Deep learning**: 04.1 Neurons & networks · 04.2 Cost functions · 04.3 Gradient descent · 04.4 Backpropagation · 04.5 Training in practice · 04.6 PyTorch · 04.7 Other architectures (CNN, RNN) · 04.9 Classical ML
- **05 LLM theory**: 05.1 Tokenization · 05.2 Embeddings · 05.3 Attention · 05.4 Transformer architecture · 05.5 Pre- & post-training · 05.6 Decoding, sampling · 05.7 Fine-tuning, quantization

**Build**
- **06 LLM applications**: 06.1 Prompt & context engineering · 06.2 Structured outputs · 06.3 Tool calling · 06.4 RAG · 06.5 Multimodal
- **07 Agentic systems**: 07.1 Workflows · 07.2 Autonomous agents · 07.3 Tools & MCP · 07.4 Memory · 07.5 Multi-agent · 07.6 Frameworks

**Make it reliable**
- **08 Evaluation & observability**: 08.1 Error analysis · 08.2 Eval datasets · 08.3 Metrics, LLM-as-judge · 08.4 Tracing · 08.5 Regression tests
- **09 Security & governance**: 09.1 Prompt injection · 09.2 Guardrails · 09.3 Personal data, GDPR · 09.4 AI Act · 09.5 Hallucinations, bias

**Ship**
- **10 Architecture & backend**: 10.1 APIs (FastAPI) · 10.2 Async, streaming · 10.3 Caching, retry, fallback · 10.4 AI system design · 10.5 Cost & latency
- **11 Deployment & LLMOps**: 11.1 Docker · 11.2 CI/CD · 11.3 Cloud (Azure AI Foundry) · 11.4 Serving, inference · 11.5 Production monitoring

**Deliver value**
- **12 Product, consulting & business**: 12.1 Use-case scoping · 12.2 ROI, estimation · 12.3 AI UX · 12.4 Pitch, communication · 12.5 Tech watch
