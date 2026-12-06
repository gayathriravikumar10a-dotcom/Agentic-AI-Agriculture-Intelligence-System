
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


# These checks identify potentially unsupported claims.
# They do not prove that a recommendation is scientifically wrong.
FARM_PLANNING_CHECKS = [
    (
        re.compile(
            r"\bNPK\s*\d{1,3}\s*[-:]\s*\d{1,3}\s*[-:]\s*\d{1,3}\b",
            re.IGNORECASE,
        ),
        "Specific NPK fertilizer formulation detected. "
        "Verify it against soil-test results and local crop recommendations.",
    ),
    (
        re.compile(
            r"\b(?:apply|use|spray|add)\b.{0,100}"
            r"\b(?:fertilizer|pesticide|insecticide|fungicide|herbicide)\b",
            re.IGNORECASE,
        ),
        "Agricultural input recommendation detected. "
        "Verify product selection and application instructions "
        "with a qualified local agricultural expert.",
    ),
    (
        re.compile(
            r"\b(?:confirmed|definitely|certainly|diagnosed as|"
            r"is infected with|has been infected by)\b",
            re.IGNORECASE,
        ),
        "Definitive diagnostic language detected. "
        "Check whether the available evidence supports a confirmed diagnosis.",
    ),
    (
        re.compile(
            r"\b(?:guaranteed yield|guaranteed profit|"
            r"will definitely produce|will certainly produce)\b",
            re.IGNORECASE,
        ),
        "A guaranteed agricultural outcome is claimed. "
        "Avoid guaranteeing yield or profit.",
    ),
]


def validate_agent_response(
    report: Any,
    required_sections: list[str] | None = None,
    agent_type: str | None = None,
) -> dict:
    """Validate report structure and flag claims requiring review.

    This validator checks response quality and potential risk indicators.
    It does not establish scientific accuracy or verify recommendations
    against external agricultural evidence.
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

    # 1. Detect LLM failures.
    for phrase in FAILURE_PHRASES:
        if phrase in lowered_report:
            issues.append(
                f"Agent response contains a failure message: '{phrase}'."
            )

    # 2. Check required sections.
    if required_sections:
        for section in required_sections:
            if section.lower() not in lowered_report:
                issues.append(
                    f"Required section is missing: {section}."
                )

    # 3. Check expected agent-specific content.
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

    # 4. Detect incomplete content.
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

    # 5. Detect numerical agricultural claims.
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

    # 6. Apply additional checks to the farm planning agent.
    if agent_type == "farm_planning":
        for pattern, warning_message in FARM_PLANNING_CHECKS:
            if pattern.search(cleaned_report):
                warnings.append(warning_message)

    # 7. Determine validation status.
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

