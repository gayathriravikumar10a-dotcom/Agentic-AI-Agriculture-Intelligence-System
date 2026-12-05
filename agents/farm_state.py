from typing import TypedDict, NotRequired


class FarmState(TypedDict):
    """Shared information passed between agriculture agents."""

    # Required farm information
    location: str
    soil_type: str
    soil_ph: float
    water_availability: str
    season: str

    # Optional farm information
    intended_crop: NotRequired[str]
    symptoms: NotRequired[str]
    growth_stage: NotRequired[str]
    weather_information: NotRequired[str]

    # Execution tracking
    execution_id: NotRequired[str]
    agent_status: NotRequired[dict[str, str]]
    agent_execution_times: NotRequired[dict[str, float]]

    # Workflow performance summary
    total_execution_time: NotRequired[float]
    workflow_summary: NotRequired[dict]

    # Agent reports
    crop_recommendation: NotRequired[str]
    soil_health_report: NotRequired[str]
    pest_disease_report: NotRequired[str]
    weather_irrigation_report: NotRequired[str]
    farm_plan: NotRequired[str]

    # Workflow errors
    errors: NotRequired[list[str]]