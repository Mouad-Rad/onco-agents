# Multi-Source Oncology Record Synthesis and Verification Agent

A multi-agent pipeline that brings together clinical data, mutations, imaging metadata and radiology reports for lung adenocarcinoma patients, writes a source-attributed summary of each record, and verifies that summary against the original data.

Built with **LangGraph**, **Neo4j** and an LLM (Groq). Data from **TCGA**, **TCIA** and **IU X-Ray**.

## How it works

    GDC (TCGA) + TCIA + IU X-Ray --> Collector --> data/cases/*.json
                                                       |
                                   Normalizer (+ NCIt codes via EBI OLS4)
                                                       v
                                                 Neo4j (graph)
                                                       |
                              Writer (LLM) <-----------+
                                    | summary
                                    v
                     Verifier (rules + LLM judge) --> errors? one correction, else flagged

| Agent | What it does | LLM |
|---|---|---|
| Collector | Pulls clinical data and mutations (GDC), imaging studies (TCIA) and a radiology report (IU X-Ray) into one JSON record per patient | No |
| Normalizer | Standardizes stage, smoking status, mutations and findings, attaches NCIt codes, loads the Neo4j graph | No |
| Writer | Writes the summary from graph facts, with a source tag on every sentence | Yes |
| Verifier | 7 deterministic rules plus an LLM judge that checks each claim against the facts | Partly |

LangGraph orchestrates the four steps in `src/graph/pipeline.py`. Each record ends as `verified`, `corrected` (fixed after one rewrite) or `flagged` (error still present).

## Data

| Source | Used for |
|---|---|
| TCGA-LUAD (GDC API) | Clinical data, 13 lung driver gene mutations |
| TCIA (TCGA-LUAD collection) | Imaging study and series metadata |
| IU X-Ray (Open-i, NLM) | Radiology reports |

Each record is a composite: TCGA and TCIA describe the same patient, while the radiology report comes from a different patient and is matched by rule.

## Setup

Requirements: Python, Docker Desktop, a Groq API key.

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    docker compose up -d

Create a `.env` file:

    GROQ_API_KEY=your_key
    GROQ_MODEL=openai/gpt-oss-120b
    NEO4J_URI=bolt://localhost:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=oncopassword123

## Run

    python scripts\save_iu.py              # download the IU reports locally
    python -m src.agents.collector         # build the patient records
    python -m src.agents.kg_loader         # normalize and load Neo4j
    python main.py TCGA-50-5051            # run the pipeline on one patient
    python -m scripts.run_all              # run all 18 patients (--resume to continue)

## Evaluation

    python -m scripts.eval_rules           # injected errors: stage, T, N, side, citation
    python -m scripts.eval_rules2          # injected errors: mutation, vital status, days
    python -m scripts.eval_judge           # injected errors scored by the LLM judge

| Run on 18 patients | Result |
|---|---|
| Final status | 15 verified, 2 corrected, 1 flagged |
| Rule checks, injected errors | 123 / 123 detected |
| LLM judge, injected errors | 46 / 49 detected |

## Project layout

    src/agents/    collector, normalizer, writer, verifier, ontology, graph loader
    src/graph/     LangGraph pipeline
    scripts/       runs and evaluations (one-off tools in scripts/archive/)
    data/cases/    patient records
    data/summaries/, data/verifications/    pipeline outputs

