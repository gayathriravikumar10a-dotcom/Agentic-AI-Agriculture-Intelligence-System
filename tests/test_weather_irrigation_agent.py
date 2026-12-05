
from unittest.mock import patch

from agents.weather_irrigation_agent import analyze_weather_irrigation


MOCK_REPORT = (
    "Irrigation guidance: Monitor soil moisture and adjust watering "
    "according to rainfall and crop growth stage."
)


def test_valid_input_returns_report():
    """Valid input should return a weather and irrigation report."""

    with patch(
        "agents.weather_irrigation_agent.retrieve_agriculture_knowledge",
        return_value=[
            {
                "source": "save_and_grow.pdf",
                "content": "Monitor soil moisture and avoid water wastage.",
            }
        ],
    ), patch(
        "agents.weather_irrigation_agent.generate_llm_response",
        return_value=MOCK_REPORT,
    ) as mock_llm:

        result = analyze_weather_irrigation(
            crop="Maize",
            location="Karnataka, India",
            soil_type="Loamy",
            water_availability="Moderate irrigation",
            growth_stage="Vegetative stage",
            weather_information="No current forecast available",
        )

    assert result == MOCK_REPORT
    mock_llm.assert_called_once()


def test_empty_crop_does_not_call_llm():
    """An empty crop should be rejected."""

    with patch(
        "agents.weather_irrigation_agent.generate_llm_response"
    ) as mock_llm:

        result = analyze_weather_irrigation(
            crop="",
            location="Karnataka, India",
            soil_type="Loamy",
            water_availability="Moderate irrigation",
        )

    assert "Crop cannot be empty" in result
    mock_llm.assert_not_called()


def test_empty_location_does_not_call_llm():
    """An empty location should be rejected."""

    with patch(
        "agents.weather_irrigation_agent.generate_llm_response"
    ) as mock_llm:

        result = analyze_weather_irrigation(
            crop="Maize",
            location="",
            soil_type="Loamy",
            water_availability="Moderate irrigation",
        )

    assert "Location cannot be empty" in result
    mock_llm.assert_not_called()


def test_openrouter_quota_error_is_handled():
    """OpenRouter quota errors should be returned safely."""

    with patch(
        "agents.weather_irrigation_agent.retrieve_agriculture_knowledge",
        return_value=[],
    ), patch(
        "agents.weather_irrigation_agent.generate_llm_response",
        return_value=(
            "Analysis failed: OpenRouter rate limit or quota reached."
        ),
    ):

        result = analyze_weather_irrigation(
            crop="Maize",
            location="Karnataka, India",
            soil_type="Loamy",
            water_availability="Moderate irrigation",
        )

    assert "Analysis failed" in result
    assert "quota" in result.lower() or "rate limit" in result.lower()
