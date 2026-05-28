# ⚡ AI App Compiler

An industrial-grade prototype of an **AI App Compiler** that converts Natural Language descriptions into structured intermediate representations, parses them into static schema blueprints, validates them programmatically for cross-layer consistency, heals schemas using an LLM Repair Engine, and dynamically spawns runnable SQLite databases and FastAPI endpoints at runtime.

---

## 🏗️ Folder Structure

```
project/
│
├── app/
│   ├── pipeline/
│   │   ├── intent_extractor.py       # Stage 1: NL parsing & entity identification
│   │   ├── architect.py              # Stage 2: Architecture design & permissions
│   │   ├── schema_generator.py       # Stage 3: Typed DB/API/UI/Auth/Business Schema creation
│   │   ├── validator.py              # Stage 4: Cross-layer consistency & static checking
│   │   ├── repair_engine.py          # Stage 5: Iterative targeted correction of schemas
│   │   └── fallback_registry.py      # Smart offline template registry
│   │
│   ├── runtime/
│   │   ├── db_runtime.py             # SQLite dynamic table builder & CRUD engine
│   │   └── api_runtime.py            # Dynamic FastAPI router, RBAC middleware & validations
│   │
│   ├── schemas/
│   │   ├── db_schema.py              # DB schema Pydantic definitions
│   │   ├── api_schema.py             # API path & method Pydantic definitions
│   │   ├── ui_schema.py              # UI component Pydantic definitions
│   │   └── auth_business_schema.py   # RBAC & business rules Pydantic definitions
│   │
│   ├── static/
│   │   └── index.html                # Premium SPA dashboard & Live API Sandbox Explorer
│   │
│   ├── llm_client.py                 # Groq client wrapper with offline template fallback
│   └── main.py                       # FastAPI entrypoint, UI server, and route hot-swapping
│
├── evaluation/
│   └── evaluator.py                  # Test suite compiling 10 products + 10 edge cases
│
├── tests/
│   └── test_compiler.py              # Unit tests for Validator, DB CRUD & API RBAC
│
├── metrics/
│   └── evaluation_results.json       # Latency, failure rates, repair count log
│
└── README.md
```

---

## 🚀 Getting Started

### 1. Installation

Clone or verify the files are present in the directory. Create a virtual environment and install the required dependencies:

```bash
pip install fastapi uvicorn pydantic openai requests pytest python-multipart
```

### 2. Start the Server

Launch the compiler and web dashboard locally:

```bash
uvicorn app.main:app --reload
```

Open your browser and navigate to:
👉 **[http://localhost:8000](http://localhost:8000)**

### 3. Running Automated Tests

Run the programmatic test suite for DB runtime operations, validation rules, and RBAC:

```bash
python -m pytest
```

### 4. Running the Evaluation Framework

Compile the 20 benchmark prompts (10 products, 10 edge cases) and measure performance:

```bash
python evaluation/evaluator.py
```

Results are saved to `metrics/evaluation_results.json`.

---

## ⚡ Key Pipeline Stages

1. **Intent Extraction**: Identifies app features, user roles, normalized modules, assumptions, ambiguities, and missing specifications.
2. **System Design (Architect)**: Design relationships, modules, required pages, and mapped role permissions.
3. **Schema Generation**: Generates 5 distinct JSON schemas covering Database, API, UI Components, RBAC policies, and field validations.
4. **Validation Engine**: Performs cross-layer consistency validation:
   - Verifies API endpoints target actual database tables.
   - Verifies UI page components reference existing API paths.
   - Verifies Auth control rules restrict registered routes and defined roles.
   - Verifies DB Foreign Keys target valid tables and columns.
5. **Self-Repair Engine**: If validators fail, the repair engine feeds the errors back to the LLM to patch *only* the erroneous keys in the schema suite, running up to 3 repair cycles.
6. **Runtime Orchestration**: Builds SQLite tables on-the-fly (with index fields and foreign constraints) and hot-swaps FastAPI route registries dynamically without restarting uvicorn.

---

## 🎛️ Settings Panel & Offline Fallback Mode
To make this prototype 100% self-contained and runnable without cloud API keys, the dashboard has:
* **Groq API Key Input**: Enter your `GROQ_API_KEY` in the settings accordion to run live Groq compilation using `llama-3.3-70b-specdec`.
* **Smart Template Fallback**: Enabled by default. If no API key is provided, the compiler matches keywords to select high-fidelity pre-compiled configurations (CRM, School Portal, E-Commerce, Kanban Task Board), allowing you to experience the complete validation, repair, and live runtime sandbox out-of-the-box.
