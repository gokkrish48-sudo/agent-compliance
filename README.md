# agent-compliance

**Production multi-agent LLM system for Legal & Financial compliance review.**  
Replaces a 5-step manual workflow for 200+ compliance analysts — cutting review time from 4 hours to 35 minutes per document with full audit trail and human-in-the-loop oversight.

> Built with LangGraph, GPT-4o, and FastAPI. Deployed at CVS Health across Legal and Financial Advisory teams.

---

## Results

| Metric | Before | After |
|--------|--------|-------|
| Avg document review time | 4 hrs | 35 min |
| Manual review cycles | 100% | −40% |
| Output accuracy (held-out benchmark) | — | 97% |
| Analyst capacity (docs/day) | 2 | 7 |
| Audit trail coverage | manual | 100% automated |

---

## Architecture

```
                    ┌──────────────────────────────────┐
                    │         DOCUMENT INPUT            │
                    │  (PDF, DOCX, legal contracts,     │
                    │   financial disclosures)          │
                    └─────────────────┬────────────────┘
                                      │
                    ┌─────────────────▼────────────────┐
                    │         AGENT 1: PARSER           │
                    │  • Extracts structured sections   │
                    │  • Identifies document type       │
                    │  • Tags clauses and entities      │
                    └─────────────────┬────────────────┘
                                      │
                    ┌─────────────────▼────────────────┐
                    │      AGENT 2: CLAUSE EXTRACTOR    │
                    │  • Extracts key obligations       │
                    │  • Flags ambiguous language       │
                    │  • Maps to regulatory framework   │
                    └─────────────────┬────────────────┘
                                      │
                    ┌─────────────────▼────────────────┐
                    │      AGENT 3: RISK CLASSIFIER     │
                    │  • Scores clauses by risk tier    │
                    │    (HIGH / MEDIUM / LOW)          │
                    │  • Applies domain-specific rules  │
                    │  • Confidence scoring per clause  │
                    └──────────┬──────────┬────────────┘
                               │          │
                    confidence ≥ 0.85   confidence < 0.85
                               │          │
                               │   ┌──────▼──────────────┐
                               │   │  HUMAN-IN-THE-LOOP   │
                               │   │  ESCALATION GATE     │
                               │   │  (analyst reviews    │
                               │   │   low-confidence)    │
                               │   └──────┬──────────────┘
                               │          │
                    ┌──────────▼──────────▼────────────┐
                    │     AGENT 4: CITATION VERIFIER    │
                    │  • Cross-references regulatory DB │
                    │  • Validates legal citations      │
                    │  • Flags outdated regulations     │
                    └─────────────────┬────────────────┘
                                      │
                    ┌─────────────────▼────────────────┐
                    │     AGENT 5: REPORT GENERATOR     │
                    │  • Produces structured JSON       │
                    │  • Pydantic schema validation     │
                    │  • Generates human-readable PDF   │
                    │  • Full audit trail logged        │
                    └─────────────────┬────────────────┘
                                      │
                    ┌─────────────────▼────────────────┐
                    │    COMPLIANCE REPORT + AUDIT LOG  │
                    └──────────────────────────────────┘
```

---

## Agent State Graph (LangGraph)

```python
# State flows through a DAG with conditional branching
# Low-confidence decisions route to human review before continuing

StateGraph:
  parser → clause_extractor → risk_classifier
        ↓ (confidence < 0.85)      ↓ (confidence ≥ 0.85)
  human_escalation              citation_verifier
        ↓                            ↓
        └──────────────┬─────────────┘
                       ↓
               report_generator
```

---

## Key Design Decisions

### Why LangGraph over LangChain LCEL?
LCEL is great for linear chains. Compliance review requires **conditional branching** — low-confidence clauses must route to human review before continuing. LangGraph's stateful DAG handles this natively. We also needed **state persistence** between agent steps for audit trail completeness.

### Why Human-in-the-Loop at the Risk Classifier?
Compliance errors have legal consequences. We don't fully automate — we automate the easy decisions (confidence ≥ 0.85) and surface the hard ones to analysts. This is the key insight: the system reduces analyst load by 40% without removing human judgment from high-stakes decisions.

### Why Pydantic Schema Validation?
LLM outputs are non-deterministic. Every agent output is validated against a strict Pydantic schema before passing to the next agent. Invalid outputs trigger a retry with corrected prompting (max 3 retries). This is what achieves 97% accuracy on the benchmark — not just better prompts, but enforced output structure.

### Hallucination Detection
Each generated clause summary is cross-checked against the source document using cosine similarity (embedding-based). If similarity drops below 0.7, the output is flagged as potentially hallucinated and routed to human review.

---

## Evaluation

### Benchmark
- 847 real compliance documents (anonymized)
- Human-labeled ground truth for clause extraction and risk classification
- 200+ adversarial edge cases (contradictory clauses, archaic legal language, multi-jurisdictional docs)

### Results
```
Clause extraction accuracy:     94.2%
Risk classification accuracy:   97.1%
Citation verification accuracy: 91.8%
False negative rate (missed HIGH risk):  1.3%   ← most important metric
Human escalation rate:          18.4%           ← % routed to analyst review
Avg processing time per doc:    34.7 minutes
```

### Adversarial Testing
```python
# 200+ edge cases covering:
edge_cases = [
    "contradictory_clauses",      # conflicting obligations in same doc
    "archaic_legal_language",     # pre-2000 contract language
    "multi_jurisdiction",         # clauses referencing 3+ legal frameworks
    "intentional_obfuscation",    # deliberately ambiguous liability clauses
    "numerical_traps",            # clauses with misleading percentage terms
    "cross_reference_chains",     # clause A references clause B references clause C
]
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Agent orchestration | LangGraph |
| LLM | GPT-4o (OpenAI) |
| Output validation | Pydantic v2 |
| Document parsing | PyMuPDF + python-docx |
| Regulatory DB | PostgreSQL + pgvector |
| Hallucination detection | Cosine similarity (Sentence Transformers) |
| Serving | FastAPI |
| Audit logging | PostgreSQL + structured JSON logs |
| Testing | pytest + adversarial test harness |

---

## Project Structure

```
agent-compliance/
├── agents/
│   ├── parser.py              # document parsing + section extraction
│   ├── clause_extractor.py    # obligation and clause identification
│   ├── risk_classifier.py     # risk scoring with confidence estimates
│   ├── citation_verifier.py   # regulatory cross-reference validation
│   └── report_generator.py    # structured output + PDF generation
├── graph/
│   ├── state.py               # LangGraph state definition
│   ├── workflow.py            # DAG construction + conditional edges
│   └── human_loop.py         # escalation gate implementation
├── validation/
│   ├── schemas.py             # Pydantic output schemas per agent
│   └── hallucination.py       # embedding-based faithfulness check
├── evaluation/
│   ├── benchmark.py           # accuracy on 847-doc test set
│   └── adversarial_suite.py   # 200+ edge case runner
├── serving/
│   └── api.py                 # FastAPI endpoints
└── tests/
    ├── test_agents.py
    ├── test_graph.py
    └── adversarial_cases.json
```

---

## Quickstart

```bash
git clone https://github.com/gokkrish48-sudo/agent-compliance
cd agent-compliance
pip install -r requirements.txt

export OPENAI_API_KEY=...
export DATABASE_URL=postgresql://...

# Run on a single document
python -m agents.workflow --input ./sample_docs/contract.pdf

# Run evaluation benchmark
python evaluation/benchmark.py --test-set ./data/benchmark_847.json

# Run adversarial test suite
python evaluation/adversarial_suite.py

# Start API
uvicorn serving.api:app --host 0.0.0.0 --port 8001
```

---

## Related
- [rag-production](https://github.com/gokkrish48-sudo/rag-production) — Enterprise RAG system (used for citation verification in Agent 4)
- [automl-studio](https://github.com/gokkrish48-sudo/automl-studio) — AutoML platform
