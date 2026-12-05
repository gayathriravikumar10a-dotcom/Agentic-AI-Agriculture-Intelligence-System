
from unittest.mock import patch

from agents.agriculture_workflow import run_farm_analysis


FARM_DETAILS = {
    "location": "Karnataka, India",
    "soil_type": "Loamy",
    "soil_ph": 6.5,
    "water_availability": "Moderate irrigation",
    "season": "Kharif",
    "intended_crop": "Maize",
    "symptoms": "Yellow leaves",
    "growth_stage": "Vegetative stage",
    "weather_information": "No current forecast available",
}


def test_all_agents_have_execution_times():
    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value="Crop recommendation: Maize. Reason: suitable climate.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value="Soil health report: Soil is suitable.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Pest and disease assessment: Symptoms need monitoring.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Weather and irrigation report: Moderate water is available.",
        ),
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value="Farm plan: Recommendation and action steps are provided.",
        ),
    ):
        result = run_farm_analysis(FARM_DETAILS.copy())

    execution_times = result["agent_execution_times"]

    expected_agents = {
        "crop_recommendation",
        "soil_health",
        "pest_disease",
        "weather_irrigation",
        "farm_planning",
    }

    assert set(execution_times.keys()) == expected_agents

    for duration in execution_times.values():
        assert isinstance(duration, float)
        assert duration >= 0


def test_failed_agent_execution_time_is_recorded():
    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value="API quota is currently exhausted.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value="Soil health report: Soil is suitable.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Pest and disease assessment: Symptoms need monitoring.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Weather and irrigation report: Moderate water is available.",
        ),
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value="Farm plan: Recommendation and action steps are provided.",
        ),
    ):
        result = run_farm_analysis(FARM_DETAILS.copy())

    execution_times = result["agent_execution_times"]

    assert "crop_recommendation" in execution_times
    assert execution_times["crop_recommendation"] >= 0

    assert result["agent_status"]["crop_recommendation"] == "failed"
