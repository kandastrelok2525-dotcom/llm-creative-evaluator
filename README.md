Вот полностью переписанный README на английском. Сохранил всю техническую суть, усилил инженерный тон (как любят на HN) и обновил ссылку под новый ник `strelok25-dev`.

```markdown
# CreativeAudit

**Automated ad creative evaluation against a brief using a local LLM.**

CreativeAudit takes a brief + creatives, builds a precise prompt, gets a structured evaluation from a language model, strictly validates the response, and returns a clear verdict (**PASS / NEEDS_REVISION / FAIL**), weighted score, and explanation.

This is not "just another AI chat". It is a production-oriented first-pass review pipeline: the machine catches routine and critical violations so humans only need to look at the borderline cases.

---

## Interface

![CreativeAudit Dashboard](docs/screen_dashboard.jpg)

*Campaign summary metrics, creative cards with verdict, detailed scores and model explanation. Smart-input mode converts free-form text into structured JSON with human review before evaluation starts.*

---

## The Problem

Manual first-pass creative review is slow, expensive and inconsistent:

- An art director spends 20–40 minutes per creative checking mandatory elements, forbidden techniques and tone of voice.
- A campaign with 10–30 creatives turns into hours of work that does not scale.
- People get tired and miss violations ("eye fatigue").
- A brand-book violation that reaches production creates reputational and legal risk.

### Why not just ask ChatGPT?

A plain chat:

- answers differently every time and in different formats;
- forgets rules or hallucinates structure;
- does not return machine-readable output that can be stored, compared or passed downstream;
- sends client data to an external cloud.

For a company this means unpredictable quality, no audit trail and zero chance of embedding the check into a production workflow.

---

## The Solution

A pipeline that performs the first-pass review automatically and identically on every run:

1. Accepts a brief and creatives — as JSON or free-form text.
2. Builds the prompt from a Jinja2 template using the constraints of that specific brief.
3. Sends the request to a local LLM (via Ollama).
4. Strictly validates the response against a Pydantic schema. An invalid response is treated as an error — it never becomes a fake score.
5. Calculates a weighted score, assigns a verdict and returns a structured report.

**What the user gets in the interface:**

- Three input modes: JSON upload, demo example, free-form text ("smart input")
- Dashboard with campaign-level metrics (checked / passed / average score)
- Creative cards with verdict, detailed scores and model explanation
- Export to JSON and Excel for audit and hand-off to the team

**Result for the team:** first-pass review time drops from tens of minutes to seconds per creative, quality becomes consistent, and the risk of a missed violation falls sharply.

---

## How It Works

### Main pipeline

```text
Brief + creatives              Prompt templates
(data/raw/*.json)              (prompts/*.j2)
        │                            │
        └────────────────────────────┘
                     ▼
           ┌─────────────────────┐
           │     app/main.py     │
           │ 1. Input validation │
           │ 2. Prompt assembly  │
           │ 3. LLM call         │
           │ 4. Response validation │
           │ 5. Score + verdict  │
           └──────────┬──────────┘
                      ▼
           demo/streamlit_app.py
        (thin visualization layer)
```

### Smart-input mode (two-stage pipeline)

Managers rarely write clean JSON. They paste chat fragments and rough descriptions. So first an LLM acts as an entity extractor and turns the raw text into structured JSON. The user sees the intermediate result and can correct it (human-in-the-loop). Only after confirmation does the data enter the main evaluation pipeline. This prevents hallucinations at the input stage.

```text
Free-form text --> LLM extractor --> Structured JSON ^
                                           |               |
                                           v               |
                                 [Human review]            |
                                    |          |           |
                                   OK        Edits ────────┘
                                    |
                                    v
                            Main evaluation pipeline
```

---

## Architecture

| Module                  | Responsibility                                              |
|-------------------------|-------------------------------------------------------------|
| `app/schemas.py`        | Strict input/output contracts (Pydantic v2)                 |
| `app/main.py`           | Pipeline orchestration: prompt assembly, LLM call, validation, scoring |
| `prompts/*.j2`          | Prompts as code — versioned and editable independently of the app |
| `data/raw/`             | Test sets: reference brief + creatives with known violations |
| `demo/streamlit_app.py` | Thin web UI for demo and manual runs                        |
| `tests/`                | 38 unit tests: schemas + business logic, LLM mocked         |

The interface is completely separated from the logic. The web app only calls evaluation functions and displays results. The business logic is testable and can run without any UI (from API, CLI or another service).

---

## Data Model

All contracts are defined with Pydantic v2. The schema is passed to the model as part of the instruction — this reduces structural hallucinations.

**EvaluationResult** — system response for one creative:

| Field                   | Meaning                                                                 |
|-------------------------|-------------------------------------------------------------------------|
| `creative_id`           | ID of the creative from input data                                      |
| `brand_alignment`       | Brand & tone match (1–10)                                               |
| `constraint_compliance` | Constraint adherence: binary 10 (all good) or 0 (violation present)     |
| `message_clarity`       | Clarity of the key message (1–10)                                       |
| `total_score`           | Weighted total: brand × 0.4 + compliance × 0.3 + clarity × 0.3          |
| `verdict`               | PASS / NEEDS_REVISION / FAIL                                            |
| `feedback`              | Model explanation with concrete facts                                   |

Ranges and types are enforced at the schema level: a response with score 15 or verdict "MAYBE" will physically fail validation.

---

## Key Engineering Decisions

**1. Prompts as code (Jinja2, separate files)**  
Versionable, A/B-testable and editable without rebuilding the application.

**2. Pydantic as a hard contract with the LLM**  
The model is non-deterministic. The schema guarantees that only a valid structure continues down the pipeline.

**3. Binary scale for constraint compliance (0 or 10)**  
A forbidden element is a fact, not a degree. There is no such thing as "slightly violated the brand book". Binary scoring removes model subjectivity on the highest-risk criterion.

**4. Weighted scoring**  
Brand alignment and constraint compliance matter more than subjective "message clarity". Weights live in code and are easy to adjust per client.

**5. Local inference via Ollama**  
Reproducibility, no paid API keys, no client data leaving the machine. The architecture is model-agnostic: switching between `qwen2.5:7b`, `qwen2.5:14b` and `llama3.2:3b` is a single config change.

**6. Separation of logic and interface**  
Streamlit is only visualization. The core logic can be tested and called from anywhere else.

---

## Error Handling

The pipeline is built for the fact that LLMs and networks are unreliable:

- Model is down or network fails → clear user message, application does not crash.
- Model returns invalid JSON → evaluation error, never a fake score. Bad responses are never masked as results.
- Markdown wrappers and junk around JSON are cleaned before parsing.
- In smart-input mode the user always sees the intermediate result and can fix it before evaluation starts.

---

## Testing

38 unit tests (pytest), full run under 2 seconds:

- **Schemas:** parameterized boundary tests (0/1/10/11), field types, illegal verdicts, missing fields.
- **Business logic:** external LLM is fully mocked (`unittest.mock`) — tests are deterministic, network-independent and do not wait for real inference. Covers happy path, Ollama connection drop, timeouts and structural hallucinations.

```bash
pytest
# 38 passed in 1.7s
```

---

## Installation & Running

```bash
# 1. Clone and create environment
git clone https://github.com/strelok25-dev/llm-creative-evaluator.git
cd llm-creative-evaluator
python -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start local LLM
ollama serve
ollama pull qwen2.5:7b

# 4. Launch the interface
streamlit run demo/streamlit_app.py

# 5. Run tests
pytest
```

---

## Docker Deployment

The application is containerized. Ollama stays on the host on purpose: models are multi-gigabyte and pulling them into the image is inefficient. The container reaches Ollama via `host.docker.internal`.

```bash
# 1. On the host: allow Ollama to accept connections from outside localhost
#    Set OLLAMA_HOST=0.0.0.0, then restart Ollama

# 2. Build and run (port bound to localhost only)
docker compose up --build

# 3. Open http://localhost:8501
```

Stop with `Ctrl+C` or `docker compose down`.

---

## Roadmap

- CI/CD: automatic test runs on every push (GitHub Actions)
- Model benchmark (qwen2.5 vs llama3.2 vs mistral) on speed and violation-detection accuracy
- Image support (multimodal models) — evaluate the actual layouts, not only text descriptions
- Evaluation history and campaign analytics dashboard
- REST API (FastAPI) for integration with external systems

---

## Author

**Lyubov Avdeeva** — AI Engineer

Domain experience in advertising production lets me start from the real pain of art directors and production teams rather than abstract demo cases. The system solves a concrete operational problem and demonstrates the full cycle: formalizing business rules → prompt engineering → strict output validation → local inference → product packaging.
```