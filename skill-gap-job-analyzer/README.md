# Skill Gap Job Analyzer  (KRR · CS-348 · Solo project)

Determines **which jobs a candidate matches** and **which skills they lack**, using a
knowledge graph (RDF/OWL) + SPARQL + OWL-RL reasoning, with an LLM that extracts skills from CVs and job descriptions.

```
CV / JD text ──► Extractor (LLM or lexicon) ──► R7 normalisation (ontology vocabulary) ──┐
                                                                                          ▼
 data/ontology.ttl + data/kb.ttl ──► rdflib Graph ──► OWL-RL reasoner (owlrl) ──► inferred graph
                                                                                          ▼
                                       SPARQL queries + rules R1–R8 (krr/reasoner.py) ──► match, gaps, learning path, explanation
                                                                                          ▼
                                                              Streamlit UI (app.py) / CLI demo / tests / evaluation
```

## Folder structure
| Path | Purpose |
|---|---|
| `app.py` | Streamlit interface (2 tabs) |
| `krr/seed_data.py` | Raw knowledge: 43-skill taxonomy, 8 jobs, 8 candidates |
| `krr/kb.py` | Builds ontology (TBox) + facts (ABox) as RDF, runs OWL-RL reasoning |
| `krr/reasoner.py` | SPARQL queries Q1–Q8, rules R1–R8, matching / gap / learning-path logic |
| `krr/extractor.py` | LLM (Claude) + offline lexicon extractor, grounding to ontology |
| `krr/evaluate.py` | Extraction F1, matching accuracy, missing-skill accuracy |
| `data/ontology.ttl`, `data/kb.ttl` | Ontology and knowledge base (Turtle) |
| `data/gold.json` | Gold labels (CVs, JDs, eligible jobs, missing skills); clean CV/JD texts are generated from the KB definitions, the 7 hard CVs are hand-written |
| `demo_krr.py` | Dedicated KRR demonstration (facts, inference, 8 queries, 8 rules) |
| `tests/test_cases.py` | 28 test cases (normal / edge / conflict / missing / invalid) |
| `results/` | Generated outputs (test table, evaluation JSON, demo output) |

## Install & run (local)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python build_kb.py                 # (re)generate data/ontology.ttl and data/kb.ttl
python demo_krr.py                 # KRR demonstration  -> results/krr_demo_output.txt
python tests/test_cases.py         # test table         -> results/test_results.csv
python -m krr.evaluate             # evaluation         -> results/evaluation_lexicon.json
streamlit run app.py               # the app
```

## Using an LLM (optional)
The app works fully offline with the **lexicon** extractor. To use an LLM, choose it in the sidebar and paste a key, or set an env var:
```bash
export ANTHROPIC_API_KEY=...   # provider "claude"  (default model claude-haiku-5-5)
python -m krr.evaluate --provider claude
```
If an LLM call fails, the system falls back to the lexicon and shows a warning. Never commit API keys.

## Data & licensing
All data (skills, jobs, candidates, CV/JD texts) is synthetic and created for this project — no personal data is used.

## AI-use acknowledgement
Parts of the code and documentation were generated with an AI assistant, then reviewed, executed and tested by the author (see `tests/` and `results/`).
