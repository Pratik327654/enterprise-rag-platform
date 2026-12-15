# Enterprise RAG Knowledge & Document Intelligence Platform

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-API-087F73) ![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_store-6244BB) ![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-2759A5) ![Docker CPU](https://img.shields.io/badge/Docker-CPU-1466AF)

Ask questions about PDF, DOCX and TXT files and trace answers back to their sources. This FastAPI service searches a user's documents, reranks the most relevant passages and sends the selected context to a local language model through Ollama.

**[Architecture](#architecture) · [Evaluation](#evaluation) · [Run locally](#run-locally) · [API guide](#api-guide) · [Monitoring](#monitoring) · [Tests](#tests-and-reproducibility)**

## From question to evidence

> How many annual leave days does a full-time employee receive?

In [recorded case E01](app/evaluation/results/latest_results.json), the model answered **20 days per calendar year**. The reference passage ranked first both before and after reranking. The API returns the answer, model name and source records so the caller can check the evidence.

The [API walkthrough](#api-guide) shows how to try this question with a one-sentence policy on a fresh installation.

## Architecture

```mermaid
flowchart TD
    U["Upload a document"] --> C["Extract text and split into chunks"]
    C --> E["Embed chunks with MiniLM"]
    E --> V[("ChromaDB")]
    Q["Ask a question"] --> S["Apply user scope and embed question"]
    S --> R["Retrieve up to 5 candidates"]
    V --> R
    R --> X["Cross-encoder selects up to 3 passages"]
    X --> L["Ollama generates an answer"]
    L --> A["Answer, sources and model"]
```

The diagram uses the default query limits. [POST /query](app/api/routes.py) calls [RAGPipeline.ask](app/pipeline/rag_pipeline.py) directly. The [LangGraph workflow](app/graph/_workflow.py) provides a separate path that checks context after reranking and can return an insufficient-context response.

| Stage | Implementation | What to inspect |
| --- | --- | --- |
| Ingestion | [Loaders](app/ingestion/loader_registry.py) and [splitter](app/chunking/text_splitter.py) | The splitter defaults to 800 characters with 150 characters of overlap. It preserves source metadata. |
| Search | [Retriever](app/retrieval/retriever.py) and [ChromaDB](app/vectorstore/chroma_store.py) | The retriever embeds the question and performs vector similarity search with a metadata filter. |
| Selection | [Reranker](app/reranking/reranker.py) | A cross-encoder scores question–passage pairs before generation. |
| Generation | [Generator](app/generation/generator.py) and [prompt builder](app/generation/prompt_builder.py) | Inspect the context passed to Ollama and how the generator returns source references. |

<details>
<summary><strong>Identity, document ownership and audit events</strong></summary>

[Authentication routes](app/api/auth_routes.py) handle registration and login. The [request dependency](app/security/dependencies.py) resolves the signed-in user. Uploads carry an owner ID, and the pipeline filters retrieval by owner for regular users. Administrators can query across owners. The chunk count follows the same scope.

**Grounding and citation checks.** The prompt labels document excerpts as untrusted context and asks the model to use only the supplied source IDs. The generator checks for missing or unknown citation IDs. A valid ID alone cannot establish that a passage supports a particular claim.

The [audit module](app/security/audit.py) records application events. The default SQLite database lives under the API data directory. The [MCP tools](app/mcp/tools.py) support questions, document search and chunk counts through a local STDIO service identity. Configure `MCP_SERVICE_USER_ID` for an active, non-admin service user. The tools scope document access to that user.

</details>

<details>
<summary><strong>Technology stack and repository map</strong></summary>

| Area | Components |
| --- | --- |
| [API](app/api/) and [configuration](app/core/config.py) | Python 3.11+, FastAPI, Pydantic, python-dotenv |
| [Ingestion](app/ingestion/) and [embeddings](app/embeddings/) | LangChain text splitting, `sentence-transformers/all-MiniLM-L6-v2` |
| [Vector store](app/vectorstore/) and [reranking](app/reranking/) | ChromaDB, `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| [Generation](app/generation/) and [workflow](app/graph/) | LangChain, Ollama, LangGraph |
| [Access and audit](app/security/) | JWT, role-based permissions, document ownership, SQLite |
| [Operations](monitoring/) and [tests](tests/) | CPU PyTorch, Docker Compose, Prometheus, Grafana, pytest |

The separate [LangGraph example](run_langgraph_integration.py) follows `retrieve` → `rerank` → `check_context`. It routes to `generate` when sufficient evidence is available and to `insufficient_context` otherwise.

</details>

## Evaluation

**30 questions · 5 retrieved passages · 3 retained passages**

The [dataset](app/evaluation/dataset.json) covers employee policy (E01–E10), data understanding (D01–D10) and sampling (S01–S10), with ten questions in each group.

The [saved judge report](app/evaluation/results/llm_eval_results.json) records a run with `llama3.2:1b` generating answers and `qwen2.5:3b` judging them. All 30 evaluations completed. **24 of 30 answers (80%)** scored at least 0.70 on every judge metric.

| Stage | Precision | Recall | Mean reciprocal rank |
| --- | ---: | ---: | ---: |
| Retrieval at 5 | 0.140 | 0.700 | 0.650 |
| Reranking at 3 | 0.217 | 0.650 | 0.625 |

The [retrieval report](app/evaluation/results/latest_results.json) also records **nDCG@3 of 0.632** after reranking. Precision measures the relevant share of the returned passages. Recall measures how much of the reference evidence the search found. Reciprocal rank rewards finding a relevant passage early.

**What changed after reranking?** The shorter list had higher average precision and lower recall. In [case D07](app/evaluation/results/latest_results.json), the reference passage ranked second among the five retrieved passages, then dropped out of the final three. A useful next experiment is to compare both rankings at the same cutoff to separate the effect of reranking from the smaller context budget.

<details>
<summary><strong>Judge scores and interpretation</strong></summary>

| Metric | Mean score |
| --- | ---: |
| Faithfulness | 0.9167 |
| Answer relevance | 0.8667 |
| Context relevance | 0.9167 |
| Answer correctness | 0.9667 |
| Overall | 0.9167 |

Faithfulness checks whether the context supports the claims. Answer relevance measures how directly the response addresses the question. Context relevance measures whether the passages help answer it. Correctness compares the response with the reference answer.

The mean score measures average quality across metrics. The pass rate counts answers that met every threshold. These model judgments apply to the recorded configuration and small curated dataset. Changing the model or corpus calls for a fresh evaluation.

</details>

[Dataset](app/evaluation/dataset.json) · [Retrieval results](app/evaluation/results/latest_results.json) · [Scoring code](app/evaluation/llm_metrics.py) · [Evaluation guide](app/evaluation/README.md)

## Run locally

Use Git, Docker Desktop with Compose, and Ollama running on the host. The commands below target PowerShell. Use Python 3.11 or later for local unit tests.

### 1. Prepare a fresh checkout

```powershell
git clone https://github.com/Pratik327654/enterprise-rag-platform.git
Set-Location enterprise-rag-platform
Copy-Item .env.example .env
```

In the local `.env`, add `JWT_SECRET_KEY` with a locally generated random value. The [token module](app/security/token.py) requires this setting and the example file omits it. Keep the file private. Preserve any existing local configuration.

### 2. Configure Ollama

The documented local deployment uses Qwen for both generation and judging. Set these values in `.env` after copying the template, then download the model.

```env
LLM_MODEL=qwen2.5:3b
JUDGE_MODEL=qwen2.5:3b
```

```powershell
ollama pull qwen2.5:3b
```

The [example configuration](.env.example) uses `llama3.2:1b` for generation. To match the historical model pair, keep that generator and also run `ollama pull llama3.2:1b`. The recorded scores do not measure the Qwen-only setup.

Keep Ollama running on the host. Compose supplies `OLLAMA_BASE_URL=http://host.docker.internal:11434` to the API container.

### 3. Build the CPU image and start the services

The [Compose file](docker-compose.yml) expects a prebuilt image with the tag below. Allow time for the first model downloads.

```powershell
docker build -t enterprise-rag-platform-api:cpu-test .
docker compose up -d
docker compose ps
Invoke-RestMethod http://localhost:8000/health
```

Look for `status` equal to `healthy`, then open [Swagger UI](http://localhost:8000/docs). The health response checks the service. Try a document query to check the full model path.

<details>
<summary><strong>CPU image size and rebuilds</strong></summary>

The [Dockerfile](Dockerfile) installs CPU-only PyTorch. The project recorded a decrease from approximately 11.2 GB to 3.76 GB, about 66.4%. Image size can vary by build. Compose references an image tag, so build it with the command above and recreate only the API service after rebuilding.

```powershell
docker compose up -d --no-deps --force-recreate api
```

</details>

## API guide

| Method and route | Purpose |
| --- | --- |
| `GET /health` | Check service status, project and version. |
| `POST /auth/register` | Create a local account with username, email and password. |
| `POST /auth/login` | Submit `username_or_email` and password to obtain a bearer token. |
| `POST /documents/upload` | Submit one PDF, DOCX or TXT file as multipart field `file`. |
| `GET /documents/count` | Read `total_chunks` for the current scope. A single document can produce many chunks. |
| `POST /query` | Receive `answer`, `sources` and `model`. |

### Try a question in Swagger UI

1. Register and log in. Use **Authorize** with your local bearer token.
2. Create a text file containing the sentence “Full-time employees receive 20 days of annual leave per calendar year.” Upload it and check `chunks_stored`.
3. Open **POST /query**, choose **Try it out** and submit the request below.

```json
{
  "question": "How many annual leave days does a full-time employee receive?",
  "top_k": 5,
  "top_n": 3
}
```

Compare the returned answer with the uploaded sentence. Inspect each source's `source_id` and `source`. Page numbers and chunk IDs can be absent.

[Request and response schemas](app/api/schemas.py) · [Swagger screenshot](docs/images/swagger-api.png)

<details>
<summary><strong>View Swagger authentication screenshot</strong></summary>

![Swagger authentication interface](swagger-authentication.png)

</details>

## Monitoring

| Service | Container | Port |
|---|---|---:|
| FastAPI | enterprise-rag-api | 8000 |
| Prometheus | rag-prometheus | 9090 |
| Grafana | rag-grafana | 3000 |

The API exports request counts, durations and errors. Stage timers cover document loading, chunking, embedding, vector storage, retrieval, reranking and generation.

![Grafana dashboard showing RAG service metrics](docs/images/grafana-dashboard.png)

If answers slow down, compare retrieval, reranking and generation timings in the [pipeline](app/pipeline/rag_pipeline.py). Inspect the matching time window in [Grafana](http://localhost:3000). [Prometheus](http://localhost:9090) collects metrics from the [API metrics endpoint](http://localhost:8000/metrics).

Compose mounts `./chroma_db` for the vector store and `./data_cpu` for application data. Keep both local. Stop the stack with `docker compose down` when finished.

## Tests and reproducibility

**Previously reported validation** · 190 unit tests passed. The full suite recorded 195 passes and zero failures. The full-suite count includes the unit tests. These figures describe an earlier run.

<details>
<summary><strong>Functional checks and audit coverage</strong></summary>

The project recorded a healthy API after container recreation, successful administrator and regular-user sign-ins, document storage, and answers with source citations. Tests cover loaders, chunking, storage, search, reranking, generation, graph routing, evaluation, monitoring, MCP and audit events.

The database checks covered successful and failed uploads, successful queries, document counts and sign-ins. The project reports that failed-login logging is implemented but still needs manual database verification.

</details>

From the repository root in a Python 3.11+ virtual environment, install the development dependencies and run the [unit suite](tests/unit).

```powershell
python -m pip install -e ".[dev]"
python -m pytest tests/unit -q
# Full suite
python -m pytest -q
```

The API tests use test doubles. To exercise real services, run the upload and query walkthrough above. For a new evaluation, prepare the matching corpus and check the reference chunk IDs against your local index before comparing scores. Keep a copy of the existing reports before running the evaluation scripts.

<details>
<summary><strong>Run the LLM evaluation and retain the reports</strong></summary>

Use an evaluation index populated with the matching documents and make sure both configured models are available. The runner writes into the container. Copy the output to a fresh local directory before recreating the container.

```powershell
docker compose exec api python -m app.evaluation.llm_eval_runner
docker compose cp api:/app/app/evaluation/results ./evaluation-export
```

Review `llm_eval_results.json` for individual judgments and `llm_eval_results.csv` for row-by-row comparisons. The [retrieval metrics](app/evaluation/metrics.py) and [judge implementation](app/evaluation/llm_evaluator.py) measure different stages.

</details>

[Retrieval runner](app/evaluation/evaluation_runner.py) · [Judge runner](app/evaluation/llm_eval_runner.py) · [LangGraph example](run_langgraph_integration.py)

## Engineering notes

[Project foundation](docs/PROJECT_FOUNDATION.md) · [Challenges and lessons learned](PROJECT_CHALLENGES_AND_LEARNINGS.md) · [Monitoring configuration](monitoring/)

<details>
<summary><strong>Planned work</strong></summary>

- Compare retrieval settings, rerankers and larger language models on the same corpus.
- Explore agent workflows and multi-agent coordination for document analysis.
- Improve remote MCP identity propagation and add a searchable audit dashboard with security alerts.
- Extend tracing and alerting, then evaluate deployment options for larger workloads.

</details>

**Pratik Nichal** · [GitHub](https://github.com/Pratik327654) · [LinkedIn](https://www.linkedin.com/in/pratik-nichal/)

