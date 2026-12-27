# Multi-Source Oncology Record Synthesis and Verification Agent

A multi-agent pipeline (LangGraph) that assembles clinical data, mutations, imaging metadata and radiology reports for 18 lung adenocarcinoma patients, writes a source-attributed summary of each record, then verifies that summary against the original data.

## Architecture

    GDC (TCGA) + TCIA + IU X-Ray --> Collector --> data/cases/*.json
                                                       |
                                   Normalizer (+ NCIt codes via EBI OLS4)
                                                       v
                                                 Neo4j (graph)
                                                       |
                              Writer (LLM) <-----------+
                                    | summary
                                    v
                     Verifier (rules + LLM judge) --> errors? one correction max

| Agent | Role | LLM |
|---|---|---|
| Collector | Calls the GDC and TCIA APIs, reads IU X-Ray reports, writes one JSON record per patient | No |
| Normalizer | Standardizes stage, smoking status, mutations and MeSH terms; attaches NCIt codes; loads Neo4j | No |
| Writer | Writes the summary from the graph facts, one source tag per sentence | Yes |
| Verifier | 7 deterministic rules + an LLM that judges each claim | Partly |

LangGraph wires the four steps together (`src/graph/pipeline.py`). If the Verifier finds an error, the Writer rewrites once; otherwise the record is marked `flagged`.

## Data sources (all public)

- **TCGA-LUAD via GDC**: clinical data and somatic mutations (13 lung driver genes).
- **TCIA** (TCGA-LUAD collection): study and series metadata. Images are not downloaded.
- **IU X-Ray (Open-i, NLM)**: radiology reports, used instead of MIMIC-CXR (which requires PhysioNet credentialed access).

**Composite records.** TCGA and TCIA describe the same patient. The IU report comes from a different patient and is attached by a rule (lesion side first, then mass before nodule, one distinct report per patient). It does not describe the patient's own tumor.

## Installation

Requirements: Python 3.11, Docker Desktop, a Groq API key.

    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    docker compose up -d

Create a `.env` file (not versioned):

    GROQ_API_KEY=...
    GROQ_MODEL=openai/gpt-oss-120b
    NEO4J_URI=bolt://localhost:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=oncopassword123

## Usage

    python scripts\save_iu.py              # download IU reports locally (data/raw/iu_reports.jsonl)
    python -m src.agents.collector         # 18 records in data/cases/
    python -m src.agents.kg_loader         # normalize and load Neo4j
    python main.py TCGA-50-5051            # run the pipeline on one patient
    python -m scripts.run_all              # run all 18 patients (--resume to continue)

Evaluations (the first two make no LLM calls):

    python -m scripts.eval_rules           # injected errors: stage, T, N, side, citation
    python -m scripts.eval_rules2          # injected errors: mutation, vital status, days
    python -m scripts.eval_judge           # injected errors scored by the LLM judge
    python -m scripts.compare_retrieval    # report selection: rule vs embeddings

One-off diagnostic scripts are kept in `scripts/archive/`.

## Results

Pipeline on 18 patients (`openai/gpt-oss-120b`): 15 `verified`, 2 `corrected`, 1 `flagged`.

| Evaluation | Result |
|---|---|
| Rules, injected errors (stage, T, N, side, mutation, vital status, days, citation) | 140 / 140 detected |
| LLM judge, injected errors (mutation, vital status, follow-up, masked word) | 46 / 49 detected, no false claim validated |
| Persistent real Writer error | TCGA-50-6591: "death occurred 119 days after the last follow-up" while both delays are equal |

Injected errors are written by us: these numbers show that the checks work as designed, not general performance. The LLM judge result comes from an earlier run.

## Limitations

- Composite records: the radiology report does not describe the patient's tumor.
- 18 patients; the LLM judge test covers 14 patients.
- Partial ontology coverage: 16 of 18 diagnoses get the generic "Lung Adenocarcinoma" code; 9 of 25 radiology terms have an NCIt code; the Writer and Verifier do not use these codes.
- No RAG in the pipeline: retrieval is done with graph queries. An embeddings index (bge-small) exists and was compared with the report selection rule, which was kept. A judge with embedding-based retrieval (`VERIFIER_RAG=1`) was tested on one patient: more costly and two unconfirmed alerts. It is disabled by default.
- The Writer is not deterministic: the number of claims varies between runs.
- Research prototype, no clinical validation.
