
from agents.llm_client import generate_llm_response
from knowledge.retriever import retrieve_agriculture_knowledge


def generate_gemini_response(prompt: str) -> str:
    """Backward-compatible wrapper using OpenRouter."""
    return generate_llm_response(prompt)


def recommend_crops(
    soil_type: str,
    soil_ph: float,
    water_availability: str,
    season: str,
    location: str,
) -> str:
    """Recommend suitable crops using RAG and an LLM."""

    # Validate inputs
    if not isinstance(soil_type, str) or not soil_type.strip():
        return "Invalid input: Soil type cannot be empty."

    if (
        isinstance(soil_ph, bool)
        or not isinstance(soil_ph, (int, float))
        or not 0 <= soil_ph <= 14
    ):
        return "Invalid input: Soil pH must be between 0 and 14."

    if (
        not isinstance(water_availability, str)
        or not water_availability.strip()
    ):
        return "Invalid input: Water availability cannot be empty."

    if not isinstance(season, str) or not season.strip():
        return "Invalid input: Season cannot be empty."

    if not isinstance(location, str) or not location.strip():
        return "Invalid input: Location cannot be empty."

    soil_type = soil_type.strip()
    water_availability = water_availability.strip()
    season = season.strip()
    location = location.strip()

    # Retrieve agricultural knowledge
    question = (
        f"Suitable crops and crop varieties for {soil_type} soil "
        f"with pH {soil_ph}, {water_availability}, "
        f"during {season} season in {location}. "
        f"Include crop suitability, soil requirements, "
        f"water requirements, and cultivation considerations."
    )

    retrieval_available = True

    try:
        results = retrieve_agriculture_knowledge(
            question=question,
            top_k=5,
        )

        if not isinstance(results, list):
            results = []

    except Exception as error:
        print(
            "Crop recommendation knowledge retrieval failed: "
            f"{type(error).__name__}"
        )
        results = []
        retrieval_available = False

    # Prepare retrieved context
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
                f"Information: {content}"
            )

    if context_parts:
        agricultural_context = "\n\n".join(context_parts)
        context_status = (
            "Relevant agricultural reference information was retrieved. "
            "Use it when applicable to the farm conditions."
        )
    else:
        agricultural_context = (
            "No relevant agricultural reference documents "
            "are currently available."
        )

        context_status = (
            "Retrieval was unavailable."
            if not retrieval_available
            else "No relevant reference documents were found."
        )

    prompt = f"""
You are the Crop Recommendation Agent in a multi-agent
Agriculture Intelligence System.

FARM INFORMATION:
- Location: {location}
- Soil type: {soil_type}
- Soil pH: {soil_ph}
- Water availability: {water_availability}
- Season: {season}

RETRIEVAL STATUS:
{context_status}

AGRICULTURAL REFERENCE KNOWLEDGE:
{agricultural_context}

YOUR TASK:

1. Suggest potentially suitable crops for the given conditions.
2. Explain why each suggested crop may be suitable.
3. Discuss soil, pH, water, and seasonal considerations.
4. Identify any missing information that could affect the recommendation.
5. Suggest useful soil tests or local information before final crop selection.
6. Present practical considerations for the farmer.

IMPORTANT RULES:

- Use retrieved agricultural knowledge when relevant.
- Treat retrieved documents as reference evidence, not guaranteed truth.
- Distinguish retrieved information from general agricultural guidance.
- Do not treat unrelated crop information as applicable.
- Do not invent local weather, rainfall, or soil-test results.
- Do not guarantee crop suitability or yield.
- Do not prescribe exact fertilizer quantities without sufficient
  soil-test and crop-specific information.
- If retrieval is unavailable, disclose this limitation.
- Mention reference source names when using retrieved information.
- Consider the location and season, but do not invent local conditions.
- Recommend confirming crop and seed variety suitability with
  qualified local agricultural experts.

LOCAL AGRICULTURAL SUPPORT IN KARNATAKA:
- Raitha Samparka Kendra (RSK)
- Krishi Vigyan Kendra (KVK)
- Department of Agriculture officers

Present the recommendation with clear headings and simple language.
"""

    return generate_llm_response(prompt)


if __name__ == "__main__":
    report = recommend_crops(
        soil_type="Loamy",
        soil_ph=6.5,
        water_availability="Moderate irrigation",
        season="Kharif",
        location="Karnataka, India",
    )

    print("\nCROP RECOMMENDATION REPORT")
    print("=" * 35)
    print(report)
