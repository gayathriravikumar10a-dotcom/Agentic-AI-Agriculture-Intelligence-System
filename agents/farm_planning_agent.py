
from agents.llm_client import generate_llm_response
from agents.response_validator import validate_citations
from knowledge.retriever import retrieve_agriculture_knowledge


def _compact_report(report, max_chars=1600):
    """Limit specialist report size before adding it to the farm plan prompt."""
    if not isinstance(report, str):
        return "No valid report available."

    cleaned_report = report.strip()

    if not cleaned_report:
        return "No report available."

    if len(cleaned_report) > max_chars:
        return cleaned_report[:max_chars].rstrip() + "\n[Report truncated]"

    return cleaned_report


def _prepare_references(results):
    """Validate and normalize retrieved agricultural references."""
    references = []

    if not isinstance(results, list):
        return references

    for result in results:
        if not isinstance(result, dict):
            continue

        content = result.get("content")
        source = result.get("source", "Unknown")
        distance = result.get("distance")

        if not isinstance(content, str) or not content.strip():
            continue

        try:
            distance = float(distance)
        except (TypeError, ValueError):
            continue

        if not 0 <= distance <= 2:
            continue

        references.append({
            "content": content.strip(),
            "source": str(source),
            "distance": distance,
        })

    return references


def create_farm_plan(
    location,
    intended_crop,
    crop_recommendation,
    soil_health_report,
    pest_disease_report,
    weather_irrigation_report,
):
    """Generate an integrated farm plan using specialist reports and RAG."""

    
    # Preserve the existing validation messages expected by the tests.
    if not isinstance(location, str) or not location.strip():
        return "ERROR: Location cannot be empty."

    if not isinstance(intended_crop, str) or not intended_crop.strip():
        return "ERROR: Intended crop cannot be empty."

    if not isinstance(crop_recommendation, str) or not crop_recommendation.strip():
        return "ERROR: Crop recommendation report is missing."

    if not isinstance(soil_health_report, str) or not soil_health_report.strip():
        return "ERROR: Soil health report is missing."

    if not isinstance(pest_disease_report, str) or not pest_disease_report.strip():
        return "ERROR: Pest and disease report is missing."

    if not isinstance(weather_irrigation_report, str) or not weather_irrigation_report.strip():
        return "ERROR: Weather and irrigation report is missing."

    specialist_reports = {
        "Crop recommendation": crop_recommendation,
        "Soil health assessment": soil_health_report,
        "Pest and disease assessment": pest_disease_report,
        "Weather and irrigation assessment": weather_irrigation_report,
    }

    failure_phrases = [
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

    for report_name, report in specialist_reports.items():
        if any(
            phrase in report.lower()
            for phrase in failure_phrases
        ):
            return (
                f"ERROR: Cannot generate farm plan because "
                f"{report_name} failed: {report}"
            )

    compact_reports = {
        name: _compact_report(report)
        for name, report in specialist_reports.items()
    }

    # Retrieve relevant agricultural knowledge.
    try:
        retrieved_results = retrieve_agriculture_knowledge(
            question=(
                f"Integrated farming recommendations for {intended_crop} "
                f"in {location}, including soil management, "
                f"pest monitoring, and irrigation."
            ),
            top_k=2,
        )
    except Exception as exc:
        print(f"Knowledge retrieval warning: {exc}")
        retrieved_results = []

    references = _prepare_references(retrieved_results)

    # Assign stable IDs to retrieved references.
    reference_context = []

    for index, reference in enumerate(references, start=1):
        reference_id = f"R{index}"

        reference_context.append(
            f"[{reference_id}]\n"
            f"Source: {reference['source']}\n"
            f"Cosine distance: {reference['distance']:.4f}\n"
            f"Content: {reference['content'][:700]}"
        )

    reference_text = (
        "\n\n".join(reference_context)
        if reference_context
        else "No external agricultural references were retrieved."
    )

    prompt = f"""
You are an agricultural farm-planning assistant.

Generate a practical integrated farm plan using the farm details,
specialist reports, and retrieved agricultural references below.

FARM DETAILS
Location: {location}
Intended crop: {intended_crop}

SPECIALIST REPORTS

1. CROP RECOMMENDATION
{compact_reports["Crop recommendation"]}

2. SOIL HEALTH
{compact_reports["Soil health assessment"]}

3. PEST AND DISEASE
{compact_reports["Pest and disease assessment"]}

4. WEATHER AND IRRIGATION
{compact_reports["Weather and irrigation assessment"]}

RETRIEVED AGRICULTURAL REFERENCES

{reference_text}

IMPORTANT RULES

1. Treat specialist reports as AI-generated assessments, not verified facts.
2. Use retrieved references only when relevant.
3. Cite references using their exact IDs, such as [R1] or [R2].
4. Never invent reference IDs.
5. A retrieved reference is not automatically proof of a claim.
6. Cosine distance is not a confidence score.
7. Do not invent fertilizer quantities, pesticide dosages, NPK values,
   weather forecasts, crop yields, or market prices.
8. Do not make confirmed pest or disease diagnoses without evidence.
9. Clearly distinguish available information from assumptions.
10. Explain when local agricultural expert verification is necessary.

OUTPUT FORMAT

# 1. Farm Overview
# 2. Crop and Soil Management
# 3. Pest and Disease Management
# 4. Weather and Irrigation Planning
# 5. Integrated Action Plan
# 6. References and Limitations

Generate a clear, structured, practical farm plan.
"""

    response = generate_llm_response(prompt)

    if not isinstance(response, str):
        return "ERROR: LLM returned an invalid response."

    cleaned_response = response.strip()

    if not cleaned_response:
        return "ERROR: LLM returned an empty farm plan."

    # Preserve LLM/API failure responses.
    if any(
        phrase in cleaned_response.lower()
        for phrase in failure_phrases
    ):
        return cleaned_response

    if cleaned_response.lower().startswith(
        ("error:", "failed:", "exception:")
    ):
        return cleaned_response

    # Validate citation IDs only.
    # Structural and content validation remains in the workflow.
    available_reference_ids = [
        f"R{index}"
        for index in range(1, len(references) + 1)
    ]

    citation_result = validate_citations(
        report=cleaned_response,
        available_reference_ids=available_reference_ids,
    )

    if not citation_result["is_valid"]:
        invalid_references = citation_result["invalid_references"]

        return (
            "ERROR: Farm plan contains invalid citation references: "
            + ", ".join(invalid_references)
        )

    return cleaned_response
