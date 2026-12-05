# Agentic AI Agriculture Intelligence System

A multi-agent agricultural intelligence system built with **Python, LangGraph, Large Language Models, ChromaDB, and Sentence Transformers**. The system coordinates five specialized AI agents to analyze farm conditions and generate an integrated agricultural plan.

## Project Overview

Agricultural decisions involve multiple connected factors, including crop suitability, soil health, pest and disease symptoms, irrigation, and farm planning.

This project addresses these challenges through a sequential multi-agent workflow. Each agent specializes in one agricultural task, and the final planning agent combines the available specialist reports.

## Architecture

```text
                 FARM INPUT
                     |
             Input Validation
                     |
                     v
          Crop Recommendation Agent
                     |
                     v
              Soil Health Agent
                     |
                     v
          Pest and Disease Agent
                     |
                     v
        Weather and Irrigation Agent
                     |
                     v
             Farm Planning Agent
                     |
                     v
             FINAL FARM PLAN
                     |
          Execution and Performance
                  Summary
```

The workflow is implemented using **LangGraph StateGraph** and executes the five agents sequentially.

## Specialized AI Agents

| Agent | Responsibility |
|---|---|
| Crop Recommendation | Analyzes farm conditions and recommends suitable crops |
| Soil Health | Evaluates soil characteristics and provides soil-related guidance |
| Pest and Disease | Analyzes reported symptoms and potential pest or disease issues |
| Weather and Irrigation | Provides irrigation and weather-related guidance based on available information |
| Farm Planning | Combines specialist reports and generates an integrated farm plan |

## Technology Stack

- **Language:** Python 3.11+
- **Agent orchestration:** LangGraph
- **LLM integration:** OpenAI-compatible client with OpenRouter
- **Embedding model:** Sentence Transformers — `all-MiniLM-L6-v2`
- **Vector database:** ChromaDB
- **Document processing:** PyPDF
- **Testing:** Pytest
- **HTTP client:** HTTPX

## Knowledge Retrieval Pipeline

The project includes an independent PDF-based knowledge ingestion and retrieval pipeline.

Its workflow:

1. Reads PDF documents from `knowledge/documents/`.
2. Extracts text while preserving page information.
3. Splits text into chunks of 1,000 characters with 150 characters of overlap.
4. Generates normalized embeddings using `all-MiniLM-L6-v2`.
5. Stores document chunks, embeddings, and metadata in ChromaDB.
6. Retrieves relevant agricultural information for agent analysis.

The vector database is stored locally in `knowledge/vector_store/`.

**Note:** The ingestion and retrieval implementation is available, but the new repository still needs its own verified source documents and end-to-end knowledge retrieval evaluation.

## Key Engineering Features

- Five specialized AI agents.
- LangGraph state-based orchestration.
- Farm input validation, including soil pH validation.
- Shared state across workflow stages.
- Agent-level execution status tracking.
- Individual agent execution-time measurements.
- Unique execution IDs.
- Workflow performance summaries.
- Exception logging and failure handling.
- LLM client configuration with retry and error handling.
- Response validation.
- Automated unit and workflow tests.

## Project Structure

```text
Agentic-AI-Agriculture-Intelligence-System/
│
├── agents/
│   ├── agriculture_workflow.py
│   ├── crop_recommendation_agent.py
│   ├── farm_planning_agent.py
│   ├── farm_state.py
│   ├── llm_client.py
│   ├── logger_config.py
│   ├── pest_disease_agent.py
│   ├── response_validator.py
│   ├── soil_health_agent.py
│   └── weather_irrigation_agent.py
│
├── knowledge/
│   ├── documents/
│   ├── __init__.py
│   ├── ingest.py
│   └── retriever.py
│
├── tests/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/gayathriravikumar10a-dotcom/Agentic-AI-Agriculture-Intelligence-System.git

cd Agentic-AI-Agriculture-Intelligence-System
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openrouter/free
```

Use your own API key. Never commit `.env` or expose API credentials.

## Running the Project

### Run PDF knowledge ingestion

Place your permitted agricultural PDF documents inside:

```text
knowledge/documents/
```

Then run:

```bash
python -m knowledge.ingest
```

### Run the multi-agent workflow

```bash
python -m agents.agriculture_workflow
```

The example execution uses farm details such as location, soil type, soil pH, water availability, season, intended crop, symptoms, and growth stage.

The workflow reports agent statuses, execution times, total execution time, and performance information.

## Testing

Run the automated test suite:

```bash
python -m pytest tests/ -q
```

**Latest recorded test result during development: 58 passed.**

## Current Development Status

- Five-agent LangGraph workflow implemented.
- Independent PDF ingestion and ChromaDB retrieval modules implemented.
- LLM client configuration and error handling implemented.
- Agent and workflow tests passing in the recorded test run.
- Independent agricultural knowledge documents and retrieval evaluation remain to be completed.

## Future Improvements

- Add verified agricultural knowledge sources with documented provenance.
- Evaluate retrieval quality using a dedicated test dataset.
- Improve evidence-based response grounding.
- Add a farmer-friendly web interface.
- Integrate reliable external weather data.
- Explore parallel agent execution where appropriate.
- Add more agricultural domains and regional knowledge.

## Author

**Gayathri R**

GitHub: https://github.com/gayathriravikumar10a-dotcom

---

*This project is an AI-assisted agricultural decision-support prototype. Its outputs should be reviewed against local agricultural conditions and qualified agricultural guidance before practical use.*