
from unittest.mock import patch

from agents.pest_disease_agent import analyze_pest_disease


MOCK_REPORT = "Possible causes include nutrient deficiency or disease."


def test_valid_input_returns_report():
    """Valid input should return the generated pest and disease report."""

    with patch(
        "agents.pest_disease_agent.retrieve_agriculture_knowledge",
        return_value=[
            {
                "source": "integrated_pest_management.pdf",
                "content": "Use field monitoring and integrated pest management.",
            }
        ],
    ), patch(
        "agents.pest_disease_agent.generate_llm_response",
        return_value=MOCK_REPORT,
    ) as mock_llm:

        result = analyze_pest_disease(
            crop="Maize",
            symptoms="Yellow leaves",
            location="Karnataka, India",
            growth_stage="Vegetative",
        )

    assert result == MOCK_REPORT
    mock_llm.assert_called_once()


def test_empty_crop_does_not_call_llm():
    """An empty crop should be rejected before calling the LLM."""

    with patch(
        "agents.pest_disease_agent.generate_llm_response"
    ) as mock_llm:

        result = analyze_pest_disease(
            crop="",
            symptoms="Yellow leaves",
            location="Karnataka, India",
        )

    assert "Crop cannot be empty" in result
    mock_llm.assert_not_called()


def test_empty_symptoms_does_not_call_llm():
    """Empty symptoms should be rejected before calling the LLM."""

    with patch(
        "agents.pest_disease_agent.generate_llm_response"
    ) as mock_llm:

        result = analyze_pest_disease(
            crop="Maize",
            symptoms="",
            location="Karnataka, India",
        )

    assert "Symptoms cannot be empty" in result
    mock_llm.assert_not_called()


def test_openrouter_quota_error_is_handled():
    """OpenRouter quota errors should be returned safely."""

    with patch(
        "agents.pest_disease_agent.retrieve_agriculture_knowledge",
        return_value=[],
    ), patch(
        "agents.pest_disease_agent.generate_llm_response",
        return_value=(
            "Analysis failed: OpenRouter rate limit or quota reached."
        ),
    ):

        result = analyze_pest_disease(
            crop="Maize",
            symptoms="Yellow leaves",
            location="Karnataka, India",
        )

    assert "Analysis failed" in result
    assert "quota" in result.lower() or "rate limit" in result.lower()
