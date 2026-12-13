# Project Challenges & Engineering Learnings

## Enterprise RAG Knowledge & Document Intelligence Platform

> A technical record of the challenges, debugging process, solutions, and engineering learnings encountered while building this project.

---

## 1. About This Document

This document records the real engineering challenges encountered during the development of the Enterprise RAG Knowledge & Document Intelligence Platform.

It focuses on:

- Technical problems encountered during development
- Root cause investigation
- Debugging and troubleshooting approaches
- Solutions implemented
- Lessons learned
- Challenges currently under investigation
- Deployment and validation improvements

This document is maintained as the project evolves.

## 2. Technical Challenges

### 2.1 Document Ingestion and Text Extraction

**Challenge:** Extracting useful information from PDF documents while preserving relevant content and metadata.

Areas investigated:

- PDF text extraction
- Document metadata preservation
- Page-level information
- Preparing extracted text for chunking

**Engineering learning:** The quality of extracted document content directly affects downstream chunking and retrieval.

**Status:** Implemented.

### 2.2 Chunking Strategy

**Challenge:** Splitting documents into meaningful chunks without losing important context.

Areas investigated:

- Chunk boundaries
- Context preservation
- Chunk metadata and identifiers
- The effect of chunk size on retrieval

**Engineering learning:** Poor chunk boundaries can separate important information and reduce retrieval effectiveness.

**Status:** Implemented.

### 2.3 Embedding Generation and Vector Storage

**Challenge:** Generating consistent vector embeddings and storing document chunks for semantic retrieval.

Technology used:

- Sentence Transformers
- `sentence-transformers/all-MiniLM-L6-v2`
- ChromaDB
- 384-dimensional embeddings

Areas investigated:

- Embedding dimensions
- Document and query embedding consistency
- Vector identifiers
- Metadata storage
- Similarity-based search

**Engineering learning:** Consistent embeddings and accurate metadata are essential for reliable vector search.

**Status:** Implemented.

### 2.4 Retrieval and Reranking

**Challenge:** Retrieving the most useful information from a collection containing semantically related but conceptually different content.

Current configuration:

- Top-K retrieval: 5
- Top-N reranking: 3
- Vector database: ChromaDB
- Reranker: `cross-encoder/ms-marco-MiniLM-L-6-v2`

**Observed difficulty:**

A retrieved chunk may be related to the question's topic without containing the exact information required to answer it.

Investigation included:

- Inspecting retrieved chunks.
- Comparing retrieval results with reranked results.
- Checking whether the required information was present in the final context.
- Evaluating retrieval independently from answer generation.

**Engineering learning:** Retrieval relevance and answer relevance are different. Both retrieval and reranking need independent evaluation.

**Status:** Implemented; quality improvements remain an ongoing engineering concern.

### 2.5 LLM Answer Generation

**Challenge:** Generating accurate answers from retrieved context, particularly when documents discuss multiple related concepts.

**Observed difficulties:**

- The smaller Llama 3.2:1B model struggled to consistently follow the required citation format.
- The generator sometimes selected the wrong concept even when relevant information was available in the retrieved context.
- Long and complex prompts increased inconsistency.

**Investigation and improvements:**

- Inspected retrieved and reranked context.
- Verified source chunk IDs in ChromaDB.
- Updated incorrect evaluation dataset chunk references.
- Improved the prompt builder with explicit source citation instructions.
- Added instructions to use only provided source IDs and avoid inventing citations.
- Added a fallback instruction for cases where the context does not contain the answer.
- Tested Qwen2.5:3B as the generator.

**Current configuration:**

- Generator: `qwen2.5:3b`
- Local inference: Ollama
- Citation validation: Enabled

**Engineering learning:** A RAG system can retrieve relevant information and still generate an incorrect answer. Model capability, context quality, and prompt design must be evaluated independently.

**Status:** Qwen2.5:3B selected and tested. D02 classification behavior remains a separate investigation.

### 2.6 LLM-as-a-Judge Evaluation

**Challenge:** Obtaining consistent and meaningful evaluation scores from a local LLM judge.

**Observed difficulty:**

The initial smaller judge model sometimes returned zero scores even when its explanations indicated that the generated answer was correct or semantically equivalent.

**Investigation and improvements:**

- Introduced structured Pydantic evaluation schemas.
- Used Ollama structured output.
- Improved scoring instructions.
- Tested Qwen2.5:3B as an alternative to Llama3.2:1B.
- Compared evaluation behavior with the expected answers.

**Current configuration:**

- Judge model: `qwen2.5:3b`
- Runtime: Ollama
- Output validation: Structured evaluation schema

**Engineering learning:** Valid JSON and structured output do not automatically guarantee correct evaluation. LLM Judge reliability must be independently tested.

**Status:** Qwen2.5:3B selected; further evaluation reliability validation remains important.

### 2.7 Evaluation Dataset and Ground-Truth Validation

**Challenge:** Ensuring that evaluation labels accurately represent the chunks stored in ChromaDB.

**D02 investigation:**

The original relevant chunk ID in the evaluation dataset could not be found in the current ChromaDB collection.

The investigation involved:

1. Inspecting the ChromaDB collection.
2. Checking the stored chunks.
3. Identifying the source document.
4. Searching stored chunks for the expected information.
5. Locating the relevant content in the source PDF.
6. Updating the D02 relevant chunk IDs.

**Engineering learning:** Incorrect ground-truth labels can distort retrieval evaluation. Dataset identifiers must be verified against the actual vector database.

**Status:** D02 labels updated; broader dataset validation remains important.

### 2.8 Question Ambiguity and Evaluation Design

**Challenge:** Designing questions that identify the intended concept without introducing ambiguity.

**Example:**

Original question:

"What are the two main types of data?"

More specific version:

"According to the section on statistical data classification, what are the two broad categories of statistical data?"

**Investigation:**

- Inspected the source document.
- Compared the original and revised questions.
- Checked whether the expected answer matched the source context.
- Observed how the generator interpreted the retrieved information.

**Engineering learning:** Evaluation questions should be specific and aligned with the intended source content. A correct retrieval result does not guarantee that the generator will interpret the question correctly.

**Status:** Ongoing improvement. D02 generation behavior is not yet considered fully resolved.

### 2.9 JSON Dataset Debugging

**Challenge:** A JSON decoding error occurred while modifying the evaluation dataset.

**Observed error:**

`JSONDecodeError: Expecting ',' delimiter`

**Troubleshooting:**

- Inspected the reported line number.
- Checked commas and object boundaries.
- Corrected the JSON structure.
- Re-ran the evaluation command.

**Engineering learning:** Dataset validation is an important part of reliable evaluation workflows.

**Status:** Resolved for the encountered issue.

### 2.10 Environment and Docker Configuration

**Challenge:** Configuring the application and supporting services for reliable containerized execution while reducing image size.

**Areas investigated:**

- Docker networking
- Host-to-container communication with Ollama
- Environment configuration
- Persistent storage
- Python dependency installation
- Docker Compose configuration
- CPU-only PyTorch installation
- Container health and API validation

**Major improvement: Docker image optimization**

The original API image was approximately 11.2 GB.

A CPU-only PyTorch installation was introduced to avoid unnecessary CUDA dependencies.

**Result:**

| Metric | Result |
|---|---:|
| Original image | 11.2 GB |
| Optimized image | 3.76 GB |
| Space reduction | Approximately 7.44 GB |
| Size reduction | Approximately 66.4% |
| PyTorch build | CPU-only |
| CUDA availability | False |

**Validation performed:**

- Built the optimized Docker image.
- Verified the installed CPU-only PyTorch build.
- Validated Docker Compose configuration.
- Started the API container.
- Verified API health.
- Tested admin and normal-user authentication.
- Verified role-based route access.
- Tested document upload.
- Performed RAG question-answering smoke tests with citations.

**Engineering learning:** Container optimization should be based on actual dependency requirements. CPU-only installation can significantly reduce image size when GPU execution is not required inside the application container.

**Status:** CPU-only Docker image built and validated. API health, authentication, document upload, and RAG smoke tests completed.

---

## 3. Current Investigation: D02

D02 is an important example of debugging multiple stages of a RAG pipeline.

| Investigation stage | Observation |
|---|---|
| Original question | Ambiguous |
| Original relevant chunk ID | Not found in ChromaDB |
| ChromaDB inspection | Correct source document was present |
| Ground-truth correction | Relevant chunk IDs updated |
| More specific question | Tested |
| Retrieval | Correct information appeared in retrieved context |
| Generation | Incorrect classification was still observed during investigation |

**Current focus:**

Understanding why the generator selects an incorrect classification even when retrieved context contains the expected answer.

The generator was subsequently changed to Qwen2.5:3B, but D02 should not be marked fully resolved without a dedicated retest.

No final resolution is claimed yet.

---

## 4. Engineering Problem-Solving Approach

The project follows a systematic troubleshooting process:

1. Observe the unexpected behavior.
2. Reproduce the issue.
3. Identify the affected pipeline component.
4. Inspect actual inputs and outputs.
5. Investigate the root cause.
6. Apply the smallest appropriate change.
7. Run focused tests.
8. Validate the result.
9. Document the learning.

This approach helps avoid unnecessary changes to components that are already working.

---

## 5. Key Engineering Learnings

- Successful pipeline execution does not guarantee answer correctness.
- Retrieval quality and generation quality must be evaluated separately.
- Ground-truth dataset labels must match actual stored chunk identifiers.
- Ambiguous questions can affect retrieval and generation.
- Smaller local models may struggle with complex context interpretation and strict output requirements.
- LLM-as-a-Judge evaluations require independent validation.
- Structured output validation ensures format consistency, not semantic correctness.
- Citation presence does not automatically guarantee claim-level factual support.
- Prompt design should consider the capabilities and limitations of the selected local model.
- CPU-only dependencies can significantly reduce Docker image size.
- Authentication, authorization, and document-level access control need separate validation.
- Debugging individual pipeline stages is more reliable than changing multiple components simultaneously.
- Focused tests help identify regressions before full evaluation.

---

## 6. Challenge Status Tracker

| Area | Current status |
|---|---|
| Document ingestion | Implemented |
| Text extraction | Implemented |
| Chunking | Implemented |
| Embedding generation | Implemented |
| ChromaDB integration | Implemented |
| Retrieval | Implemented; quality evaluation ongoing |
| Reranking | Implemented; quality evaluation ongoing |
| Answer generation | Qwen2.5:3B selected and tested |
| Citation validation | Implemented |
| D02 classification behavior | Further investigation required |
| LLM-as-a-Judge | Qwen2.5:3B selected; reliability validation ongoing |
| Evaluation dataset | D02 ground-truth IDs updated |
| JSON dataset issue | Resolved |
| JWT authentication | Implemented and tested |
| RBAC | Implemented and tested |
| Document-level access control | Implemented |
| Prompt-injection protection | Implemented |
| MCP security | Implemented |
| Audit logging | Implemented; selected events manually verified |
| Docker CPU optimization | Completed |
| Docker API health validation | Completed |
| Document upload smoke test | Completed |
| RAG smoke testing | Completed |
| Automated test suite | 195 tests passed |

---

## 7. Future Updates

This document will be maintained throughout the development lifecycle.

Future entries should capture:

- Newly discovered technical challenges
- Root cause analysis
- Experiments performed
- Changes implemented
- Before-and-after results
- Test evidence
- Remaining limitations
- New engineering lessons

---

## Conclusion

Building a reliable RAG platform involves more than connecting an LLM to a vector database.

It requires careful engineering across document processing, embeddings, retrieval, reranking, generation, evaluation, security, and deployment.

The challenges documented here represent the practical problem-solving journey behind building an enterprise-oriented RAG system.

The objective is not simply to generate answers, but to build a system that retrieves the right information, interprets it correctly, and produces reliable, verifiable responses.
