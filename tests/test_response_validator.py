
from agents.response_validator import validate_agent_response


def test_valid_report():
    report = (
        "Crop recommendation: Groundnut.\n"
        "Reason: Suitable for the given soil and season."
    )

    result = validate_agent_response(
        report,
        agent_type="crop_recommendation",
    )

    assert result["status"] == "valid"


def test_empty_report():
    result = validate_agent_response("")

    assert result["status"] == "invalid"


def test_failure_response():
    result = validate_agent_response(
        "The analysis failed because the API request failed."
    )

    assert result["status"] == "invalid"


def test_missing_required_section():
    result = validate_agent_response(
        "This report contains enough information.",
        required_sections=["Soil Health"],
    )

    assert result["status"] == "invalid"


def test_numerical_recommendation_flagged():
    result = validate_agent_response(
        "Apply fertilizer at 150 kg/ha after soil testing."
    )

    assert result["status"] == "needs_review"


def test_non_string_response():
    result = validate_agent_response(None)

    assert result["status"] == "invalid"


def test_crop_report_missing_reason():
    result = validate_agent_response(
        "Recommended crop: Groundnut.",
        agent_type="crop_recommendation",
    )

    # This is a basic keyword check, not a scientific quality check.
    assert result["status"] == "valid"


def test_unknown_agent_type():
    result = validate_agent_response(
        "This is a sufficiently detailed report.",
        agent_type="unknown_agent",
    )

    assert result["status"] == "invalid"
def test_multiple_numerical_claims_flagged():
    result = validate_agent_response(
        "Apply 150 kg/ha fertilizer and irrigate after 3 days."
    )

    assert result["status"] == "needs_review"
    assert len(result["warnings"]) > 0


def test_report_without_numerical_claims_is_valid():
    result = validate_agent_response(
        "The soil needs organic matter. "
        "Consult the local agricultural officer."
    )

    assert result["status"] == "valid"
