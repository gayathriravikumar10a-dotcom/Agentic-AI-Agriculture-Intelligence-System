
from unittest.mock import patch

from agents.soil_health_agent import analyze_soil


MOCK_REPORT = "Soil health is suitable for further assessment."


def test_valid_soil_input_returns_report():
    """Check that valid input returns a soil report."""

    with patch(
        "agents.soil_health_agent.retrieve_agriculture_knowledge",
        return_value=[
            {
                "source": "save_and_grow.pdf",
                "content": "Maintain soil organic matter through crop rotation.",
            }
        ],
    ), patch(
        "agents.soil_health_agent.generate_llm_response",
        return_value=MOCK_REPORT,
    ) as mock_llm:

        result = analyze_soil(
            soil_type="Loamy",
            soil_ph=6.5,
            crop="Maize",
            location="Karnataka, India",
        )

    assert result == MOCK_REPORT
    mock_llm.assert_called_once()


def test_invalid_soil_ph_does_not_call_api():
    """Check that invalid pH is rejected."""

    with patch(
        "agents.soil_health_agent.generate_llm_response"
    ) as mock_llm:

        result = analyze_soil(
            soil_type="Loamy",
            soil_ph=15,
            crop="Maize",
            location="Karnataka, India",
        )

    assert "Soil pH must be between 0 and 14" in result
    mock_llm.assert_not_called()


def test_empty_crop_does_not_call_api():
    """Check that an empty crop is rejected."""

    with patch(
        "agents.soil_health_agent.generate_llm_response"
    ) as mock_llm:

        result = analyze_soil(
            soil_type="Loamy",
            soil_ph=6.5,
            crop="",
            location="Karnataka, India",
        )

    assert "Crop cannot be empty" in result
    mock_llm.assert_not_called()
