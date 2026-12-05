
from agents.llm_client import generate_llm_response
from knowledge.retriever import retrieve_agriculture_knowledge


def create_farm_plan(
    location: str,
    intended_crop: str,
    crop_recommendation: str,
    soil_health_report: str,
    pest_disease_report: str,
    weather_irrigation_report: str,
) -> str:
    """Integrate specialist-agent outputs into a prioritized farm plan."""

    # Validate required inputs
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

    # Retrieve additional agricultural knowledge
    question = (
        f"Farm planning, crop management, soil health, pest prevention, "
        f"irrigation, and agricultural risk management for {intended_crop} "
        f"in {location}."
    )

    retrieval_available = True

    try:
        results = retrieve_agriculture_knowledge(
            question=question,
            top_k=3,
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
            context_parts.append(
                f"Source {index}: {source}\n"
                f"Content: {content}"
            )

    if context_parts:
        agricultural_context = "\n\n".join(context_parts)

        context_status = (
            "Additional relevant agricultural reference documents "
            "were retrieved."
        )
    else:
        agricultural_context = (
            "No additional agricultural reference documents "
            "are currently available."
        )

        context_status = (
            "Retrieval was unavailable."
            if not retrieval_available
            else "No additional relevant documents were found."
        )

    prompt = f"""
You are Agent 5: Farm Planning and Decision Making Agent
in a five-agent Agentic AI Agriculture Intelligence System system.

You are responsible for integrating the findings of four
specialist agents into one practical farm management plan.

FARM DETAILS:
- Location: {location}
- Farmer's intended crop: {intended_crop}

AGENT 1 â€” CROP RECOMMENDATION:
{crop_recommendation}

AGENT 2 â€” SOIL HEALTH AND NUTRIENTS:
{soil_health_report}

AGENT 3 â€” PEST AND PLANT DISEASE:
{pest_disease_report}

AGENT 4 â€” WEATHER AND IRRIGATION:
{weather_irrigation_report}

ADDITIONAL AGRICULTURAL KNOWLEDGE:
Retrieval status: {context_status}

{agricultural_context}

YOUR RESPONSIBILITIES:

1. Integrate all four specialist reports.
2. Identify agreement and disagreement between agents.
3. Prioritize important farm decisions.
4. Identify missing information that could affect decisions.
5. Convert recommendations into practical next steps.
6. Highlight risks and suitable mitigation measures.

IMPORTANT DECISION-MAKING RULES:

- The farmer's intended crop is the selected crop.
- Agent 1's recommendation is supporting information, not
  permission to silently replace the farmer's chosen crop.
- Give priority to reliable farm information and relevant evidence.
- Identify conflicting recommendations explicitly.
- Do not invent facts to resolve disagreements.
- Distinguish confirmed information, possibilities, and assumptions.
- If essential information is missing, explain what must be checked.
- Use additional agricultural references only when relevant.
- Do not invent weather forecasts, soil-test values, or market prices.
- Do not guarantee crop yield or profit.
- Do not prescribe unsupported fertilizer or pesticide quantities.
- Do not present general advice as a confirmed diagnosis.
- Disclose when additional reference documents are unavailable.

OUTPUT FORMAT:

1. FARM SITUATION
Summarize available farm information and missing details.

2. CROP DECISION
Explain how Agent 1's recommendation relates to the
farmer's intended crop.

3. BEFORE PLANTING
List essential checks before purchasing seeds or preparing land.

4. SOIL AND NUTRIENT MANAGEMENT
Provide next steps based on Agent 2.

5. PEST AND DISEASE MANAGEMENT
Provide monitoring and prevention steps based on Agent 3.

6. WATER AND WEATHER MANAGEMENT
Provide practical next steps based on Agent 4.

7. KEY RISKS AND MITIGATION
Identify risks, their possible consequences, and ways to reduce them.

8. PRIORITIZED ACTION CHECKLIST
Organize actions into:
- Immediate actions
- Actions during crop growth
- Actions requiring expert consultation

9. LOCAL AGRICULTURAL SUPPORT
For Karnataka, recommend Raitha Samparka Kendra (RSK),
Krishi Vigyan Kendra (KVK), or Department of Agriculture officers.

10. FINAL ASSESSMENT
Summarize the most important decisions and remaining uncertainties.

Use clear headings, concise explanations, and practical
farmer-friendly language.
"""

    response = generate_llm_response(prompt)

    if not isinstance(response, str) or not response.strip():
        return "Farm planning analysis could not be generated."

    if response.lower().startswith("analysis failed:"):
        return response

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
