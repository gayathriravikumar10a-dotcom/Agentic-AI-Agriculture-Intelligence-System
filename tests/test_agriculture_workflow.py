
import pytest
from unittest.mock import patch

from agents.agriculture_workflow import build_agriculture_workflow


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


def run_workflow(details=None):
    workflow = build_agriculture_workflow()
    return workflow.invoke(
        details or VALID_FARM_DETAILS.copy()
    )


# ==================================================
# BASIC WORKFLOW TESTS
# ==================================================

def test_five_agent_workflow_runs_without_gemini():
    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value="Mock crop recommendation",
        ) as crop,
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value="Mock soil health report",
        ) as soil,
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Mock pest disease report",
        ) as pest,
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Mock weather irrigation report",
        ) as weather,
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value="Mock final farm plan",
        ) as planner,
    ):
        result = run_workflow()

    assert result["crop_recommendation"] == "Mock crop recommendation"
    assert result["soil_health_report"] == "Mock soil health report"
    assert result["pest_disease_report"] == "Mock pest disease report"
    assert result["weather_irrigation_report"] == "Mock weather irrigation report"
    assert result["farm_plan"] == "Mock final farm plan"

    assert result["agent_status"] == {
        "crop_recommendation": "success",
        "soil_health": "success",
        "pest_disease": "success",
        "weather_irrigation": "success",
        "farm_planning": "success",
    }

    crop.assert_called_once()
    soil.assert_called_once()
    pest.assert_called_once()
    weather.assert_called_once()
    planner.assert_called_once()


# ==================================================
# FARM INPUT VALIDATION TESTS
# ==================================================

@pytest.mark.parametrize(
    "field",
    [
        "location",
        "soil_type",
        "soil_ph",
        "water_availability",
        "season",
    ],
)
def test_workflow_rejects_missing_required_fields(field):
    details = VALID_FARM_DETAILS.copy()
    del details[field]

    with pytest.raises(
        ValueError,
        match="Missing required farm details",
    ):
        run_workflow(details)


@pytest.mark.parametrize("soil_ph", [-1, 15, 18])
def test_workflow_rejects_out_of_range_soil_ph(soil_ph):
    details = VALID_FARM_DETAILS.copy()
    details["soil_ph"] = soil_ph

    with pytest.raises(
        ValueError,
        match="between 0 and 14",
    ):
        run_workflow(details)


def test_workflow_rejects_non_numeric_soil_ph():
    details = VALID_FARM_DETAILS.copy()
    details["soil_ph"] = "unknown"

    with pytest.raises(
        ValueError,
        match="valid number",
    ):
        run_workflow(details)


def test_workflow_rejects_empty_location():
    details = VALID_FARM_DETAILS.copy()
    details["location"] = "   "

    with pytest.raises(
        ValueError,
        match="Missing required farm details",
    ):
        run_workflow(details)


# ==================================================
# PARTIAL FAILURE TESTS
# ==================================================

def test_workflow_continues_when_one_specialist_fails():
    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value="Mock crop recommendation",
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            side_effect=RuntimeError("Soil agent error"),
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Mock pest disease report",
        ) as pest,
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Mock weather report",
        ) as weather,
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value="Mock partial farm plan",
        ) as planner,
    ):
        result = run_workflow()

    assert "could not complete its analysis" in (
        result["soil_health_report"].lower()
    )

    assert result["pest_disease_report"] == "Mock pest disease report"
    assert result["weather_irrigation_report"] == "Mock weather report"

    assert "Mock partial farm plan" in result["farm_plan"]
    assert "WORKFLOW WARNING" in result["farm_plan"]

    assert result["agent_status"]["soil_health"] == "failed"
    assert result["agent_status"]["pest_disease"] == "success"
    assert result["agent_status"]["weather_irrigation"] == "success"
    assert result["agent_status"]["farm_planning"] == "partial"

    planner_arguments = planner.call_args.kwargs

    assert planner_arguments["soil_health_report"].startswith(
        "UNAVAILABLE:"
    )

    pest.assert_called_once()
    weather.assert_called_once()
    planner.assert_called_once()


def test_workflow_handles_quota_exhaustion():
    quota_message = (
        "Gemini API quota is currently exhausted. "
        "Please try again later."
    )

    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value=quota_message,
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value="Mock soil health report",
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Mock pest disease report",
        ),
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Mock weather report",
        ),
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value="Mock partial farm plan",
        ) as planner,
    ):
        result = run_workflow()

    assert "quota is currently exhausted" in (
        result["crop_recommendation"].lower()
    )

    assert result["soil_health_report"] == "Mock soil health report"
    assert "Mock partial farm plan" in result["farm_plan"]
    assert "WORKFLOW WARNING" in result["farm_plan"]

    assert result["agent_status"]["crop_recommendation"] == "failed"
    assert result["agent_status"]["farm_planning"] == "partial"

    planner.assert_called_once()


def test_workflow_returns_fallback_when_all_specialists_fail():
    quota_message = (
        "Gemini API quota is currently exhausted. "
        "Please try again later."
    )

    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value=quota_message,
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value=quota_message,
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value=quota_message,
        ),
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value=quota_message,
        ),
        patch(
            "agents.agriculture_workflow.create_farm_plan",
        ) as planner,
    ):
        result = run_workflow()

    assert "all specialist agents failed" in (
        result["farm_plan"].lower()
    )

    assert result["agent_status"]["crop_recommendation"] == "failed"
    assert result["agent_status"]["soil_health"] == "failed"
    assert result["agent_status"]["pest_disease"] == "failed"
    assert result["agent_status"]["weather_irrigation"] == "failed"
    assert result["agent_status"]["farm_planning"] == "failed"

    planner.assert_not_called()


# ==================================================
# FARM PLANNER FAILURE TEST
# ==================================================

def test_workflow_records_farm_planning_failure():
    quota_message = (
        "API quota is currently exhausted. "
        "Please try again later."
    )

    with (
        patch(
            "agents.agriculture_workflow.recommend_crops",
            return_value="Mock crop recommendation",
        ),
        patch(
            "agents.agriculture_workflow.analyze_soil",
            return_value="Mock soil health report",
        ),
        patch(
            "agents.agriculture_workflow.analyze_pest_disease",
            return_value="Mock pest disease report",
        ),
        patch(
            "agents.agriculture_workflow.analyze_weather_irrigation",
            return_value="Mock weather report",
        ),
        patch(
            "agents.agriculture_workflow.create_farm_plan",
            return_value=quota_message,
        ),
    ):
        result = run_workflow()

    assert result["agent_status"]["crop_recommendation"] == "success"
    assert result["agent_status"]["soil_health"] == "success"
    assert result["agent_status"]["pest_disease"] == "success"
    assert result["agent_status"]["weather_irrigation"] == "success"

    assert result["agent_status"]["farm_planning"] == "failed"

    assert "quota is currently exhausted" in result["farm_plan"].lower()

    assert any(
        "quota is currently exhausted" in error.lower()
        for error in result["errors"]
    )
