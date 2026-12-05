
import re
from typing import Any


FAILURE_PHRASES = [
    "analysis failed",
    "could not complete its analysis",
    "quota is currently exhausted",
    "quota exceeded",
    "rate limit",
    "timed out",
    "could not connect",
    "api request failed",
    "unexpected error occurred",
]

AGRICULTURAL_UNITS = [
    "kg/ha",
    "kg per hectare",
    "g/l",
    "mg/l",
    "mm",
    "litres",
    "liters",
    "days",
    "°c",
    "ph",
    "percent",
    "%",
]

AGENT_REQUIREMENTS = {
    "crop_recommendation": {
        "keywords": ["crop", "reason"],
        "description": "Crop recommendation and reasoning",
    },
    "soil_health": {
        "keywords": ["soil"],
        "description": "Soil health findings",
    },
    "pest_disease": {
        "keywords": ["pest", "disease", "symptom"],
        "description": "Pest or disease assessment",
    },
    "weather_irrigation": {
        "keywords": ["water", "irrigation", "weather"],
        "description": "Weather or irrigation assessment",
    },
    "farm_planning": {
        "keywords": ["plan", "recommendation", "action"],
        "description": "Farm plan and actionable recommendations",
    },
}


def validate_agent_response(
    report: Any,
    required_sections: list[str] | None = None,
    agent_type: str | None = None,
) -> dict:
    """Validate an AI agent report's basic content and structure."""

    issues = []
    warnings = []

    if not isinstance(report, str):
        return {
            "status": "invalid",
            "is_valid": False,
            "issues": ["Agent response must be a string."],
            "warnings": [],
            "report": "",
        }

    cleaned_report = report.strip()

    if not cleaned_report:
        return {
            "status": "invalid",
            "is_valid": False,
            "issues": ["Agent returned an empty response."],
            "warnings": [],
            "report": "",
        }

    lowered_report = cleaned_report.lower()

    # Detect API and agent failures.
    for phrase in FAILURE_PHRASES:
        if phrase in lowered_report:
            issues.append(
                f"Agent response contains a failure message: '{phrase}'."
            )

    # Check caller-provided required sections.
    if required_sections:
        for section in required_sections:
            if section.lower() not in lowered_report:
                issues.append(
                    f"Required section is missing: {section}."
                )

    # Check agent-specific content.
    if agent_type:
        requirements = AGENT_REQUIREMENTS.get(agent_type)

        if requirements is None:
            issues.append(
                f"Unknown agent type: {agent_type}."
            )
        else:
            if not any(
                keyword in lowered_report
                for keyword in requirements["keywords"]
            ):
                issues.append(
                    "Missing expected content: "
                    + requirements["description"]
                    + "."
                )

    # Detect incomplete placeholders.
    incomplete_phrases = [
        "insert here",
        "to be decided",
        "todo",
        "coming soon",
        "not available yet",
    ]

    for phrase in incomplete_phrases:
        if phrase in lowered_report:
            warnings.append(
                f"Possible incomplete content detected: '{phrase}'."
            )

    # Flag numerical agricultural recommendations.
    number_pattern = re.compile(
        r"\b\d+(?:\.\d+)?\s*(?:"
        + "|".join(
            re.escape(unit) for unit in AGRICULTURAL_UNITS
        )
        + r")\b",
        re.IGNORECASE,
    )

    numerical_claims = number_pattern.findall(cleaned_report)

    if numerical_claims:
        unique_claims = sorted(set(numerical_claims))

        warnings.append(
            "Verify numerical agricultural recommendations against "
            "trusted agricultural sources: "
            + ", ".join(unique_claims)
        )

    # Determine validation status.
    if issues:
        status = "invalid"
    elif warnings:
        status = "needs_review"
    else:
        status = "valid"

    return {
        "status": status,
        "is_valid": status != "invalid",
        "issues": issues,
        "warnings": warnings,
        "report": cleaned_report,
    }
