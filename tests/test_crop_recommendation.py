
from unittest.mock import patch

from agents.crop_recommendation_agent import recommend_crops


def test_recommend_crops_returns_recommendation():
    expected = "Potential crops: rice, maize, and pulses."

    with patch(
        "agents.crop_recommendation_agent.generate_llm_response",
        return_value=expected,
    ) as mock_llm:
        result = recommend_crops(
            "Loamy", 6.5, "Moderate irrigation", "Kharif", "Karnataka, India"
        )

    assert result == expected
    mock_llm.assert_called_once()


def test_recommend_crops_handles_api_error():
    with patch(
        "agents.crop_recommendation_agent.generate_llm_response",
        return_value="Analysis failed: OpenRouter API request failed.",
    ):
        result = recommend_crops(
            "Loamy", 6.5, "Moderate irrigation", "Kharif", "Karnataka, India"
        )

    assert "Analysis failed" in result


def test_invalid_soil_ph_does_not_call_api():
    with patch(
        "agents.crop_recommendation_agent.generate_llm_response"
    ) as mock_llm:
        result = recommend_crops(
            "Loamy", 15, "Moderate irrigation", "Kharif", "Karnataka, India"
        )

    assert "Soil pH must be between 0 and 14" in result
    mock_llm.assert_not_called()


def test_empty_soil_type_does_not_call_api():
    with patch(
        "agents.crop_recommendation_agent.generate_llm_response"
    ) as mock_llm:
        result = recommend_crops(
            "", 6.5, "Moderate irrigation", "Kharif", "Karnataka, India"
        )

    assert "Soil type cannot be empty" in result
    mock_llm.assert_not_called()
