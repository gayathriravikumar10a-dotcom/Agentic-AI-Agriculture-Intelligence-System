

from agents.llm_client import generate_llm_response
from knowledge.retriever import retrieve_agriculture_knowledge


def _compact_report(report: str, max_chars: int = 1600) -> str:
    """Keep specialist findings concise while preserving useful evidence."""
    report = report.strip()

    if len(report) <= max_chars:
        return report

    return (
        report[:max_chars].rsplit(" ", 1)[0]
        + "\n[Report shortened to keep farm planning efficient.]"
    )


def create_farm_plan(
    location: str,
    intended_crop: str,
    crop_recommendation: str,
    soil_health_report: str,
    pest_disease_report: str,
    weather_irrigation_report: str,
) -> str:
    """Integrate specialist-agent outputs into a concise, prioritized farm plan."""

    # Validate required inputs.
    if not isinstance(location, str) or not location.strip():
        return "Invalid input: Location cannot be empty."

    if not isinstance(intended_crop, str) or not intended_crop.strip():
        return "Invalid input: Intended crop cannot be empty."

    location = location.strip()
    intended_crop = intended_crop.strip()

    reports = {
        "Crop recommendation": crop_recommendation,
        "Soil health": soil_health_report,
        "Pest and disease": pest_disease_report,
        "Weather and irrigation": weather_irrigation_report,
    }

    for report_name, report in reports.items():
        if not isinstance(report, str) or not report.strip():
            return f"Invalid input: {report_name} report is missing."

    # Limit the amount of text passed to the local LLM.
    compact_reports = {
        name: _compact_report(report)
        for name, report in reports.items()
    }

    # Retrieve a small amount of additional agricultural knowledge.
    question = (
        f"Practical farm management and risk prevention for "
        f"{intended_crop} in {location}."
    )

    retrieval_available = True

    try:
        results = retrieve_agriculture_knowledge(
            question=question,
            top_k=2,
        )

        if not isinstance(results, list):
            results = []

    except Exception as error:
        print(
            "Farm planning knowledge retrieval failed: "
            f"{type(error).__name__}"
        )
        results = []
        retrieval_available = False

    context_parts = []

    for index, result in enumerate(results, start=1):
        if not isinstance(result, dict):
            continue

        source = result.get("source")
        content = result.get("content")

        if (
            isinstance(source, str)
            and source.strip()
            and isinstance(content, str)
            and content.strip()
        ):
            content = _compact_report(content, max_chars=700)

            context_parts.append(
                f"Reference {index}: {source.strip()}\n"
                f"{content}"
            )

    if context_parts:
        agricultural_context = "\n\n".join(context_parts)
        context_status = "Relevant reference material was retrieved."
    else:
        agricultural_context = "No additional reference material available."
        context_status = (
            "Knowledge retrieval was unavailable."
            if not retrieval_available
            else "No relevant reference material was found."
        )

    prompt = f"""
/no_think

You are the Farm Planning Agent in an Agentic AI Agriculture
Intelligence System.

Create a concise, practical farm management plan by integrating
the four specialist reports.

FARM DETAILS
Location: {location}
Farmer's selected crop: {intended_crop}

CROP RECOMMENDATION
{compact_reports["Crop recommendation"]}

SOIL HEALTH
{compact_reports["Soil health"]}

PEST AND DISEASE
{compact_reports["Pest and disease"]}

WEATHER AND IRRIGATION
{compact_reports["Weather and irrigation"]}

ADDITIONAL AGRICULTURAL REFERENCES
Status: {context_status}
{agricultural_context}

DECISION RULES
- Keep the farmer's selected crop as the intended crop.
- Do not silently replace it with another crop.
- Identify disagreements between specialist reports.
- Distinguish reported facts from possibilities and assumptions.
- Do not invent soil-test values, weather forecasts, prices, or yields.
- Do not prescribe unsupported fertilizer or pesticide quantities.
- Do not claim that a pest or disease is confirmed from symptoms alone.
- Clearly identify missing information and necessary expert checks.
- Use retrieved references only when relevant.
- Never claim that unavailable weather or reference data was verified.

OUTPUT FORMAT

1. FARM OVERVIEW
Summarize the farm details and important missing information.

2. CROP ASSESSMENT
Explain the suitability of the farmer's selected crop using
the crop recommendation and available evidence.

3. SOIL AND CROP MANAGEMENT
Give the most important soil preparation, nutrient testing,
and crop management actions.

4. PEST, DISEASE AND IRRIGATION PLAN
Summarize monitoring, prevention, and water management actions.
Do not present uncertain diagnoses as confirmed.

5. PRIORITIZED ACTION CHECKLIST
Separate actions into:
- Before planting
- During crop growth
- When expert consultation is required

6. RISKS AND FINAL ASSESSMENT
Identify the main risks, practical mitigation measures,
and unresolved uncertainties.

For Karnataka, mention Raitha Samparka Kendra (RSK),
Krishi Vigyan Kendra (KVK), or Department of Agriculture
officers where local expert support is appropriate.

Keep the report concise, structured, and farmer-friendly.
Avoid repeating the specialist reports.
"""

    response = generate_llm_response(prompt)

    if not isinstance(response, str) or not response.strip():
        return "Farm planning analysis could not be generated."

    if response.strip().lower().startswith(
        ("error:", "analysis failed:", "llm configuration error:")
    ):
        return response.strip()

    return response.strip()


if __name__ == "__main__":
    plan = create_farm_plan(
        location="Karnataka, India",
        intended_crop="Maize",
        crop_recommendation=(
            "Maize is a possible crop for the supplied conditions."
        ),
        soil_health_report=(
            "Loamy soil with pH 6.5. Soil testing is recommended."
        ),
        pest_disease_report=(
            "Monitor yellow leaves and inspect plants for pests and disease."
        ),
        weather_irrigation_report=(
            "Moderate irrigation is available. "
            "Check local rainfall forecasts."
        ),
    )

    print("\nFARM PLANNING AND RISK MANAGEMENT REPORT")
    print("=" * 50)
    print(plan)

