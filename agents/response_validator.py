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
    "t/ha",
    "tonnes/ha",
    "tons/ha",
    "g/ha",
    "g/l",
    "mg/l",
    "mg/kg",
    "ppm",
    "mm",
    "cm",
    "ml",
    "litres",
    "liters",
    "litre",
    "liter",
    "kg",
    "grams",
    "days",
    "hours",
    "minutes",
    "°c",
    "degrees c",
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
    """Validate report structure and flag numerical claims for review.

    This validator does not establish scientific accuracy or verify
    recommendations against external agricultural evidence.
    """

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

    for phrase in FAILURE_PHRASES:
        if phrase in lowered_report:
            issues.append(
                f"Agent response contains a failure message: '{phrase}'."
            )

    if required_sections:
        for section in required_sections:
            if section.lower() not in lowered_report:
                issues.append(
                    f"Required section is missing: {section}."
                )

    if agent_type:
        requirements = AGENT_REQUIREMENTS.get(agent_type)

        if requirements is None:
            issues.append(f"Unknown agent type: {agent_type}.")
        elif not any(
            keyword in lowered_report
            for keyword in requirements["keywords"]
        ):
            issues.append(
                "Missing expected content: "
                + requirements["description"]
                + "."
            )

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

    units_pattern = "|".join(
        sorted(
            (re.escape(unit) for unit in AGRICULTURAL_UNITS),
            key=len,
            reverse=True,
        )
    )

    number_pattern = re.compile(
        r"(?<![\w.])\d+(?:\.\d+)?"
        r"(?:\s|\u00a0|\u202f)*"
        r"(?:" + units_pattern + r")(?!\w)",
        re.IGNORECASE,
    )

    numerical_claims = number_pattern.findall(cleaned_report)

    if numerical_claims:
        unique_claims = sorted(
            {claim.strip() for claim in numerical_claims},
            key=str.lower,
        )

        warnings.append(
            "Verify numerical agricultural recommendations against "
            "trusted agricultural sources: "
            + ", ".join(unique_claims)
        )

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
