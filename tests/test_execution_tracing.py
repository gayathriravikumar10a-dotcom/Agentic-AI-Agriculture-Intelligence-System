
from unittest.mock import patch

from agents.agriculture_workflow import run_farm_analysis


VALID_FARM_DETAILS = {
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


def test_workflow_generates_unique_execution_ids():
    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value="Crop recommendation: Maize is suitable. Reason: climate and soil.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value="Soil health report: Soil condition is suitable.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Pest and disease assessment: Symptoms require monitoring.",
        ),
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Weather and irrigation report: Water availability is moderate.",
        ),
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value="Farm plan: Recommendation and action steps are provided.",
        ),
    ):
        first_result = run_farm_analysis(VALID_FARM_DETAILS.copy())
        second_result = run_farm_analysis(VALID_FARM_DETAILS.copy())

    first_id = first_result["execution_id"]
    second_id = second_result["execution_id"]

    # Each workflow execution must receive an ID.
    assert first_id
    assert second_id

    # IDs must be unique across separate executions.
    assert first_id != second_id

    # IDs must be preserved in the returned workflow states.
    assert first_result["execution_id"] == first_id
    assert second_result["execution_id"] == second_id

    # The generated IDs should be 12-character UUID fragments.
    assert len(first_id) == 12
    assert len(second_id) == 12
