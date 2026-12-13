# Enterprise RAG Knowledge & Document Intelligence Platform

An end-to-end **Retrieval-Augmented Generation (RAG) platform** for intelligent document processing, semantic search, and context-aware question answering using Large Language Models.

The platform combines document ingestion, text chunking, embedding generation, vector storage, semantic retrieval, reranking, LangGraph workflow orchestration, and LLM-based response generation. It also includes evaluation, monitoring, authentication, authorization, audit logging, and Docker-based deployment.

## Key Features

- **Document Intelligence:** Upload and process PDF, DOCX, and TXT documents.
- **Semantic Search:** Generate embeddings and store document chunks in ChromaDB.
- **RAG Pipeline:** Generate context-aware answers using retrieved document information.
- **Document Retrieval:** Retrieve relevant document chunks using vector similarity search.
- **Reranking:** Improve retrieval relevance using a CrossEncoder reranker.
- **LangGraph Workflow:** Orchestrate retrieval, reranking, context validation, and response generation.
- **LLM Integration:** Use Ollama for local LLM inference.
- **MCP Integration:** Support Model Context Protocol tools.
- **Retrieval Evaluation:** Evaluate retrieval quality using Precision@K, Recall@K, Hit Rate@K, and MRR.
- **LLM-based Evaluation:** Evaluate generated answers using Faithfulness, Answer Relevancy, Context Relevancy, and Answer Correctness.
- **LLM Judge:** Use Qwen2.5:3B for LLM-based evaluation.
- **Monitoring:** Track API and RAG pipeline metrics using Prometheus and Grafana.
- **Dockerization:** Deploy the API and monitoring services using Docker Compose.
- **CPU-Optimized Deployment:** Use CPU-only PyTorch dependencies to reduce Docker image size.
- **JWT Authentication:** Secure user authentication using JSON Web Tokens.
- **RBAC:** Enforce role-based permissions.
- **Document-Level Access Control:** Restrict document access based on user ownership and permissions.
- **Prompt Injection Protection:** Apply security controls against malicious prompt instructions.
- **Citation Validation:** Validate generated citations against source IDs available in retrieved context.
- **Audit Logging:** Record document upload, RAG query, document count, and login events.
- **MCP Security:** Apply access controls to MCP tool operations.

## Monitoring Dashboard

The platform includes Grafana dashboards for monitoring API performance and RAG pipeline execution.

![Grafana Monitoring Dashboard](docs/images/grafana-dashboard.png)

### API Documentation — Swagger UI

The platform provides interactive API documentation using FastAPI Swagger UI.

![Swagger API Documentation](swagger-authentication.png)

---

## System Architecture

The Enterprise RAG Platform follows a modular architecture combining document intelligence, secure API access, retrieval orchestration, LLM generation, evaluation, and monitoring.

### High-Level Architecture

```text
                         USER
                           |
                           v
                    FASTAPI BACKEND
                           |
                           v
                  SECURITY MIDDLEWARE
                           |
                 +---------+---------+
                 |         |         |
                JWT       RBAC      DLAC
           Authentication Authorization Document Access
                 |         |         |
                 +---------+---------+
                           |
              +------------+------------+
              |                         |
              v                         v
      DOCUMENT PROCESSING           RAG QUERY
              |                         |
              v                         v
       DOCUMENT INGESTION           LANGGRAPH
              |                         |
              v                         v
           CHUNKING                  RETRIEVAL
              |                         |
              v                         v
         EMBEDDINGS                 RERANKING
              |                         |
              v                         v
           CHROMADB               CONTEXT VALIDATION
              |                         |
              |                +--------+--------+
              |                |                 |
              |                v                 v
              |             GENERATE       INSUFFICIENT
              |                |              CONTEXT
              |                v
              |              OLLAMA
              |           QWEN2.5:3B
              |                |
              |                v
              |         GENERATED ANSWER
              |                |
              +----------------+
                               |
                               v
                       CITATION VALIDATION
                               |
                               v
                         FINAL RESPONSE

                  SECURITY & AUDIT LAYER
                           |
          +----------------+----------------+
          |                |                |
       AUDIT LOGGING   MCP SECURITY   PROMPT INJECTION
          |                |           PROTECTION
          |                |
          v                v
       SQLITE DB      MCP TOOL ACCESS

                  EVALUATION MODULE
                           |
                 +---------+---------+
                 |                   |
           RETRIEVAL EVAL       LLM EVALUATION
                 |                   |
           Precision@K           LLM JUDGE
           Recall@K              Qwen2.5:3B
           Hit Rate@K                |
           MRR                 Evaluation Metrics

              MONITORING & OBSERVABILITY
                           |
                     PROMETHEUS
                           |
                           v
                        GRAFANA

                  DEPLOYMENT LAYER
                           |
                     DOCKER COMPOSE
                           |
          +----------------+----------------+
          |                |                |
        FASTAPI         PROMETHEUS        GRAFANA
        CONTAINER       CONTAINER         CONTAINER
```

### Architecture Components

- **FastAPI Backend:** Exposes document processing, authentication, and RAG APIs.
- **Security Layer:** Implements JWT authentication, RBAC, and document-level access control.
- **Document Processing:** Handles ingestion, chunking, embeddings, and ChromaDB storage.
- **LangGraph Workflow:** Orchestrates retrieval, reranking, context validation, and generation.
- **Generation Layer:** Uses Ollama with the configured `qwen2.5:3b` generator model.
- **Security & Audit:** Implements audit logging, MCP security, prompt injection protection, and citation validation.
- **Evaluation Module:** Measures retrieval quality and generated answer quality.
- **Monitoring:** Uses Prometheus and Grafana.
- **Deployment:** Uses Docker Compose to manage application and monitoring services.

---

## Security Architecture

### 1. JWT Authentication

- Token-based user authentication.
- Secure access to protected API endpoints.
- Login success and failure audit events.

### 2. Role-Based Access Control (RBAC)

- Role-based authorization.
- Protected administrative operations.
- Access restrictions based on assigned user roles.

### 3. Document-Level Access Control (DLAC)

- Document ownership-based access restrictions.
- User-level document authorization.
- Controlled document retrieval.

### 4. Prompt Injection Protection

- Security checks against malicious prompt instructions.
- Protection for RAG input and context processing.

### 5. Citation Validation

- Validation of generated answer citations.
- Citation IDs must match source IDs supplied with retrieved context.
- Responses with missing or invalid source citations are rejected.

### 6. MCP Security

- Controlled access to MCP tool operations.
- Dedicated local STDIO service identity.
- Owner-based access filtering.

### 7. Audit Logging

Audit events are recorded for:

- Document upload — Success/Failure.
- RAG query — Success/Failure.
- Document count — Success/Failure.
- User login — Success/Failure.

Audit records are stored in SQLite with event details and timestamps.

**Security Stack:** JWT, RBAC, DLAC, SQLite Audit Logging, and MCP Access Controls.

---

## RAG Workflow

The platform uses a LangGraph-based workflow to manage question answering.

1. **Retrieve:** Fetch relevant document chunks from ChromaDB.
2. **Rerank:** Reorder retrieved chunks using a CrossEncoder model.
3. **Context Validation:** Check whether sufficient relevant context is available.
4. **Generate:** Generate a grounded response using the configured local LLM.
5. **Citation Validation:** Validate that cited source IDs exist in the selected context.
6. **Insufficient Context:** Return an appropriate response when retrieved context is insufficient.

### LangGraph Nodes

- `retrieve`
- `rerank`
- `check_context`
- `generate`
- `insufficient_context`

---

## Evaluation Module

The Evaluation Module measures retrieval performance and generated answer quality.

### 1. Retrieval Evaluation

| Metric | Description |
|---|---|
| Precision@K | Proportion of retrieved chunks that are relevant. |
| Recall@K | Proportion of relevant chunks successfully retrieved. |
| Hit Rate@K | Whether at least one relevant chunk appears in the top-K results. |
| MRR | Ranking position of the first relevant result. |

### 2. LLM-based Evaluation

An independent LLM Judge evaluates generated answers using four metrics.

| Metric | Description |
|---|---|
| Faithfulness | Measures whether generated claims are supported by retrieved context. |
| Answer Relevancy | Measures relevance to the user's question. |
| Context Relevancy | Evaluates relevance of retrieved context to the query. |
| Answer Correctness | Measures correctness against the expected answer. |

### LLM Model Configuration

| Component | Model |
|---|---|
| Generator Model | Ollama — `qwen2.5:3b` |
| LLM Judge | Ollama — `qwen2.5:3b` |
| Embedding Model | `sentence-transformers/all-MiniLM-L6-v2` |
| Reranker Model | `cross-encoder/ms-marco-MiniLM-L-6-v2` |

Generator and Judge configurations are independent. The current deployment uses Qwen2.5:3B for both.

### Evaluation Dataset

The evaluation dataset contains 30 questions distributed across three categories.

| Category | Question IDs | Count |
|---|---|---:|
| Employee Policy | E01–E10 | 10 |
| Data Understanding | D01–D10 | 10 |
| Sampling | S01–S10 | 10 |
| **Total** | | **30** |

### Recorded LLM Evaluation Results

The following scores are from the previously recorded evaluation run.

| Metric | Average Score |
|---|---:|
| Faithfulness | 91.67% |
| Answer Relevancy | 86.67% |
| Context Relevancy | 91.67% |
| Answer Correctness | 96.67% |
| Overall Score | 91.67% |

| Execution Metric | Result |
|---|---:|
| Total Questions | 30 |
| Successful Executions | 30 |
| Failed Executions | 0 |
| Overall Pass Rate | 80% |

**Recorded evaluation environment:**
- Generator in that recorded run: `llama3.2:1b`.
- Judge: `qwen2.5:3b`.
- Evaluation reports: JSON and CSV.

The current configured generator has since changed to `qwen2.5:3b`. The scores above are historical results and are not a new benchmark run with the current generator.

### Evaluation Implementation

- `app/evaluation/evaluation_runner.py` — Retrieval evaluation execution.
- `app/evaluation/metrics.py` — Retrieval metric calculations.
- `app/evaluation/llm_evaluator.py` — LLM Judge and structured evaluation.
- `app/evaluation/llm_metrics.py` — LLM evaluation metric aggregation.
- `app/evaluation/llm_eval_runner.py` — End-to-end LLM evaluation execution.
- `app/evaluation/dataset.json` — Evaluation dataset.

Evaluation reports are stored in JSON and CSV formats under `app/evaluation/results/`.

---

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.11 |
| Backend API | FastAPI |
| LLM Runtime | Ollama |
| Generator Model | `qwen2.5:3b` |
| LLM Judge Model | `qwen2.5:3b` |
| Embedding Model | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector Database | ChromaDB |
| Reranking | CrossEncoder |
| Workflow Orchestration | LangGraph |
| LLM Framework | LangChain |
| Structured Evaluation | Pydantic |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Containerization | Docker |
| Container Management | Docker Compose |
| Testing | Pytest |
| Environment Configuration | python-dotenv |

---

## Project Structure

```text
enterprise-rag-platform/
│
├── app/
│   ├── api/
│   ├── chunking/
│   ├── core/
│   ├── embeddings/
│   ├── evaluation/
│   ├── generation/
│   ├── graph/
│   ├── ingestion/
│   ├── mcp/
│   ├── monitoring/
│   ├── pipeline/
│   ├── reranking/
│   ├── retrieval/
│   ├── security/
│   └── vectorstore/
│
├── data/
│   └── raw/
│
├── docs/
│   ├── images/
│   └── PROJECT_FOUNDATION.md
│
├── monitoring/
│   ├── grafana/
│   └── prometheus.yml
│
├── scripts/
│
├── tests/
│   └── unit/
│
├── .dockerignore
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── docker-compose.monitoring.yml
├── pyproject.toml
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11 or higher.
- Docker Desktop.
- Ollama.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/Pratik327654/enterprise-rag-platform.git
cd enterprise-rag-platform
```

### 2. Configure Environment

Create your local `.env` file using the example configuration.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

Configure the model settings:

```env
LLM_MODEL=qwen2.5:3b
JUDGE_MODEL=qwen2.5:3b
```

Configure all other required values from `.env.example` and your local deployment setup.

**Never commit `.env` or expose credentials and secrets on GitHub.**

### 3. Configure Ollama

Install Ollama and download the required model:

```bash
ollama pull qwen2.5:3b
```

Ensure Ollama is running and accessible from the Docker environment.

The API container connects to host Ollama using:

```env
OLLAMA_BASE_URL=http://host.docker.internal:11434
```

### 4. Build the CPU-Optimized API Image

The API Dockerfile installs CPU-only PyTorch dependencies.

```bash
docker build -t enterprise-rag-platform-api:cpu-test .
```

The latest verified CPU image was approximately **3.76 GB**, compared with approximately **11.2 GB** for the earlier image — about **66.4% smaller**.

The current Compose API service references this prebuilt image. Therefore, `docker compose build api` may report that there are no services to build.

### 5. Start the Application

```bash
docker compose up -d
```

If you rebuild the API image later, recreate the API service:

```bash
docker compose up -d --no-deps --force-recreate api
```

Check container status:

```bash
docker compose ps
```

Check API health:

```bash
curl http://localhost:8000/health
```

### Application Access

| Service | URL |
|---|---|
| FastAPI | http://localhost:8000 |
| Swagger API Documentation | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Metrics Endpoint | http://localhost:8000/metrics |

---

## Monitoring and Observability

The platform uses Prometheus to collect application metrics and Grafana to visualize them.

### Monitoring Capabilities

- API request counts.
- API request duration.
- API error metrics.
- RAG pipeline stage duration.

### RAG Pipeline Stages

- Document Loading.
- Chunking.
- Embedding.
- Vector Storage.
- Retrieval.
- Reranking.
- Generation.

Grafana dashboards provide visibility into application performance, request latency, traffic, errors, and available pipeline-stage observations.

---

## Testing and Validation

The platform includes unit testing and functional verification across its major components.

### Test Coverage

- API health checks.
- Document upload and ingestion.
- RAG question-answering workflow.
- LangGraph workflow execution.
- Retrieval and reranking validation.
- Retrieval evaluation metrics.
- LLM-based evaluation.
- Authentication and authorization.
- Audit logging.
- ChromaDB persistence.
- Docker container health checks.
- Prometheus and Grafana monitoring.

### Latest Test Results

| Test Suite | Result |
|---|---:|
| Unit tests | 190 passed |
| Full pytest suite | **195 passed** |
| Failed tests in full suite | **0** |

Run the full test suite:

```bash
python -m pytest -q
```

Run only unit tests:

```bash
python -m pytest tests/unit -q
```

### Functional Verification

The following checks were reported during final project validation:

- API health endpoint returned `Healthy` after Docker container recreation.
- Admin and normal-user login were verified.
- Document upload completed successfully and stored chunks.
- Multiple different RAG questions returned generated answers with source citations.
- Citation validation remained enabled and rejects missing or invalid source IDs.

**Citation verification note:** These smoke tests confirm answer generation and citation presence. Claim-level verification that each cited passage fully supports every answer statement remains a separate evaluation task.

### Audit Logging Verification

The following audit events were checked in the SQLite database:

- Document upload — Success and Failure.
- RAG query — Success.
- Document count — Success.
- Login — Success.

The login failure audit implementation is present but has not been manually verified against the database.

### Running LLM-based Evaluation

The evaluation runner can be executed inside the API container:

```bash
docker compose exec api python -m app.evaluation.llm_eval_runner
```

Evaluation reports are generated in:

```text
app/evaluation/results/
```

- `llm_eval_results.json`
- `llm_eval_results.csv`

Evaluation execution requires the configured Ollama models to be available and Ollama to be accessible from the API container.

---

## Docker Services

| Service | Container | Port |
|---|---|---:|
| FastAPI | enterprise-rag-api | 8000 |
| Prometheus | rag-prometheus | 9090 |
| Grafana | rag-grafana | 3000 |

The current API image is `enterprise-rag-platform-api:cpu-test`.

The local CPU deployment mounts `./data_cpu` at `/app/data` for its security database. This runtime data directory should remain local and must not be committed.

Persistent Docker volumes and mounted directories are used to retain application and monitoring data.

---

## Engineering Documentation

Additional project documentation is available in the `docs/` directory.

- `docs/PROJECT_FOUNDATION.md` — Project foundation, architecture, implementation details, and evaluation documentation.

---

## Future Enhancements

- **Advanced Agentic AI:** Introduce autonomous AI agents for complex document workflows.
- **Multi-Agent Orchestration:** Coordinate specialized agents for retrieval, analysis, and response generation.
- **Advanced Security Monitoring:** Add suspicious activity detection and security alerts.
- **Audit Dashboard:** Provide searchable audit history and administrative monitoring.
- **Remote MCP Authentication:** Improve identity propagation and authentication for remote multi-user MCP environments.
- **RAG Optimization:** Improve retrieval quality, reranking, and response generation.
- **LLM Optimization:** Explore larger and more capable models.
- **Scalability:** Improve deployment architecture and production readiness.
- **Advanced Observability:** Expand monitoring, tracing, and alerting capabilities.

---

## Author

**Pratik Nichalk**

AI Engineering | Generative AI | Machine Learning | RAG | LangGraph

GitHub: [Pratik327654](https://github.com/Pratik327654)

---

If you find this project useful, feel free to explore the repository and its implementation.
