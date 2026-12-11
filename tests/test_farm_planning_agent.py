
from unittest.mock import patch

from agents.farm_planning_agent import create_farm_plan


MOCK_REPORT = "Integrated farm plan generated successfully."


VALID_REPORTS = {
    "location": "Karnataka, India",
    "intended_crop": "Maize",
    "crop_recommendation": "Maize may be suitable.",
    "soil_health_report": "Loamy soil with pH 6.5.",
    "pest_disease_report": "Monitor yellow leaves.",
    "weather_irrigation_report": "Moderate irrigation is available.",
}


def test_valid_input_returns_farm_plan():
    """Valid reports should generate an integrated farm plan."""

    with patch(
        "agents.farm_planning_agent.retrieve_agriculture_knowledge",
        return_value=[
            {
                "source": "save_and_grow.pdf",
                "content": "Maintain soil health through crop rotation.",
                "distance": 0.25,
            }
        ],
    ), patch(
        "agents.farm_planning_agent.generate_llm_response",
        return_value=MOCK_REPORT,
    ) as mock_llm:

        result = create_farm_plan(**VALID_REPORTS)

    assert result == MOCK_REPORT
    mock_llm.assert_called_once()


def test_empty_location_does_not_call_llm():
    """An empty location should be rejected."""

    invalid_reports = VALID_REPORTS.copy()
    invalid_reports["location"] = ""

    with patch(
        "agents.farm_planning_agent.generate_llm_response"
    ) as mock_llm:

        result = create_farm_plan(**invalid_reports)

    assert "Location cannot be empty" in result
    mock_llm.assert_not_called()


def test_empty_intended_crop_does_not_call_llm():
    """An empty intended crop should be rejected."""

    invalid_reports = VALID_REPORTS.copy()
    invalid_reports["intended_crop"] = ""

    with patch(
        "agents.farm_planning_agent.generate_llm_response"
    ) as mock_llm:

        result = create_farm_plan(**invalid_reports)

    assert "Intended crop cannot be empty" in result
    mock_llm.assert_not_called()


def test_missing_specialist_report_does_not_call_llm():
    """A missing specialist report should be rejected."""

    invalid_reports = VALID_REPORTS.copy()
    invalid_reports["soil_health_report"] = ""

    with patch(
        "agents.farm_planning_agent.generate_llm_response"
    ) as mock_llm:

        result = create_farm_plan(**invalid_reports)

    assert "Soil health report is missing" in result
    mock_llm.assert_not_called()


def test_openrouter_quota_error_is_handled():
    """OpenRouter quota errors should be returned safely."""

    with patch(
        "agents.farm_planning_agent.retrieve_agriculture_knowledge",
        return_value=[],
    ), patch(
        "agents.farm_planning_agent.generate_llm_response",
        return_value=(
            "Analysis failed: OpenRouter rate limit or quota reached."
        ),
    ):

        result = create_farm_plan(**VALID_REPORTS)

    assert "Analysis failed" in result
    assert "quota" in result.lower() or "rate limit" in result.lower()
