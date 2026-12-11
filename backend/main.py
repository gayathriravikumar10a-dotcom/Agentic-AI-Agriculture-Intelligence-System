import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agents.agriculture_workflow import run_farm_analysis

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Agentic AI Agriculture Intelligence System",
    description="Multi-agent agricultural analysis API using LangGraph and RAG.",
    version="1.0.0",
)


class FarmAnalysisRequest(BaseModel):
    location: str = Field(min_length=2, max_length=200)
    soil_type: str = Field(min_length=2, max_length=100)
    soil_ph: float = Field(ge=0, le=14)
    water_availability: str = Field(min_length=2, max_length=100)
    season: str = Field(min_length=2, max_length=100)

    intended_crop: str | None = Field(default=None, max_length=100)
    symptoms: str | None = Field(default=None, max_length=2000)
    growth_stage: str | None = Field(default=None, max_length=100)
    weather_information: str | None = Field(default=None, max_length=2000)

    class Config:
        extra = "forbid"


def determine_workflow_status(agent_status: dict) -> str:
    statuses = list(agent_status.values())

    if not statuses:
        return "failed"

    if all(status == "failed" for status in statuses):
        return "failed"

    if any(status in ("failed", "partial") for status in statuses):
        return "partially_completed"

    if any(status == "needs_review" for status in statuses):
        return "needs_review"

    return "success"


@app.get("/")
def root():
    return {
        "message": "Agentic AI Agriculture Intelligence System API",
        "documentation": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "agriculture-intelligence-api",
    }


@app.post("/api/v1/analyze")
def analyze_farm(request: FarmAnalysisRequest):
    farm_details = request.model_dump(exclude_none=True)

    try:
        result = run_farm_analysis(farm_details)

        agent_status = result.get("agent_status", {})

        return {
            "execution_id": result.get("execution_id"),
            "status": determine_workflow_status(agent_status),
            "farm_details": farm_details,
            "reports": {
                "crop_recommendation": result.get(
                    "crop_recommendation"
                ),
                "soil_health": result.get(
                    "soil_health_report"
                ),
                "pest_disease": result.get(
                    "pest_disease_report"
                ),
                "weather_irrigation": result.get(
                    "weather_irrigation_report"
                ),
                "farm_plan": result.get("farm_plan"),
            },
            "agent_status": agent_status,
            "agent_execution_times": result.get(
                "agent_execution_times", {}
            ),
            "workflow_summary": result.get(
                "workflow_summary", {}
            ),
            "errors": result.get("errors", []),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Farm analysis API request failed.")

        raise HTTPException(
            status_code=500,
            detail="Farm analysis could not be completed. Check backend logs.",
        ) from exc
