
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
    current_crop: str | None = None,
) -> str:
    """Recommend crops using agricultural RAG and an LLM."""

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

    if current_crop is not None and (
        not isinstance(current_crop, str) or not current_crop.strip()
    ):
        return "Invalid input: Current crop must be a non-empty string."

    soil_type = soil_type.strip()
    water_availability = water_availability.strip()
    season = season.strip()
    location = location.strip()

    if current_crop is not None:
        current_crop = current_crop.strip()

    # Retrieve knowledge using crop-specific context when available.
    crop_context = (
        f"The farmer is currently cultivating {current_crop}. "
        if current_crop
        else ""
    )

    question = (
        f"{crop_context}"
        f"Assess crop suitability for {location}, "
        f"with {soil_type} soil, pH {soil_ph}, "
        f"{water_availability}, during {season} season. "
        f"Find information relevant to these exact conditions. "
        f"Include crop-specific soil, water, and cultivation guidance."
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

    # Prepare retrieved context.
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
            "Agricultural reference information was retrieved. "
            "Evaluate its relevance before using it."
        )
    else:
        agricultural_context = (
            "No relevant agricultural reference documents "
            "are currently available."
        )

        context_status = (
            "Retrieval was unavailable."
            if not retrieval_available
            else "No reference information was retrieved."
        )

    current_crop_instruction = (
        f"""
CURRENT CROP: {current_crop}

Assess {current_crop} FIRST.

- Explain whether the available evidence supports its suitability.
- Do not silently replace it with another crop.
- Identify missing information needed to assess it.
- Present alternatives separately, only when justified.
"""
        if current_crop
        else """
CURRENT CROP: Not provided.

Provide general crop options, clearly identifying uncertainty.
Do not assume that the farmer is cultivating a particular crop.
"""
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

{current_crop_instruction}

RETRIEVAL STATUS:
{context_status}

AGRICULTURAL REFERENCE KNOWLEDGE:
{agricultural_context}

YOUR TASK:

1. Assess the current crop first, if one was supplied.
2. Suggest potentially suitable alternative crops separately.
3. Explain the reasoning for each assessment.
4. Discuss soil, pH, water, and seasonal considerations.
5. Identify missing information affecting crop suitability.
6. Suggest relevant soil tests and local information to obtain.
7. Provide practical next steps for the farmer.

IMPORTANT EVIDENCE AND SAFETY RULES:

- Use retrieved information only when it is relevant to the crop
  and conditions being discussed.
- Do not use information about one crop as evidence for another.
- Do not invent crop-specific facts, seed varieties, yield estimates,
  fertilizer quantities, rainfall, or local soil conditions.
- Distinguish retrieved evidence from general agricultural guidance.
- If evidence is insufficient, explicitly say so.
- Do not guarantee crop suitability or yield.
- Do not prescribe exact fertilizer quantities without adequate
  soil-test and crop-specific information.
- Do not silently change the farmer's existing crop.
- Mention reference source names when using retrieved information.
- Recommend local expert verification before major farming decisions.

LOCAL AGRICULTURAL SUPPORT IN KARNATAKA:
- Raitha Samparka Kendra (RSK)
- Krishi Vigyan Kendra (KVK)
- Department of Agriculture officers

Use clear headings and simple language.
"""

    return generate_llm_response(prompt)


if __name__ == "__main__":
    report = recommend_crops(
        soil_type="Loamy",
        soil_ph=6.5,
        water_availability="Moderate irrigation",
        season="Kharif",
        location="Karnataka, India",
        current_crop="Maize",
    )

    print("\nCROP RECOMMENDATION REPORT")
    print("=" * 35)
    print(report)
