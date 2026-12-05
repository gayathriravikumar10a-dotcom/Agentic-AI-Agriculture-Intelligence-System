
from agents.llm_client import (
    client,
    MODEL_NAME,
    generate_llm_response,
)
from knowledge.retriever import retrieve_agriculture_knowledge


def analyze_soil(
    soil_type: str,
    soil_ph: float,
    crop: str,
    location: str,
    crop_recommendation: str = "Not provided",
) -> str:
    """Provide RAG-grounded soil guidance using OpenRouter."""

    # Validate inputs
    if not isinstance(soil_type, str) or not soil_type.strip():
        return "Invalid input: Soil type cannot be empty."

    if (
        isinstance(soil_ph, bool)
        or not isinstance(soil_ph, (int, float))
        or not 0 <= soil_ph <= 14
    ):
        return "Invalid input: Soil pH must be between 0 and 14."

    if not isinstance(crop, str) or not crop.strip():
        return "Invalid input: Crop cannot be empty."

    if not isinstance(location, str) or not location.strip():
        return "Invalid input: Location cannot be empty."

    if not isinstance(crop_recommendation, str):
        crop_recommendation = "Not provided"

    crop_recommendation = (
        crop_recommendation.strip() or "Not provided"
    )

    question = (
        f"Soil fertility, nutrient management, organic matter, "
        f"and soil health for {crop} grown in {soil_type} soil "
        f"with pH {soil_ph}."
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
            "Soil knowledge retrieval failed: "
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
                f"Information: {content}"
            )

    if context_parts:
        agricultural_context = "\n\n".join(context_parts)

        context_status = (
            "Relevant agricultural reference documents were retrieved. "
            "Use their information when applicable."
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
You are the Soil Health and Nutrient Agent in a Agentic AI Agriculture Intelligence System.

FARM INFORMATION:
- Location: {location}
- Soil type: {soil_type}
- Soil pH: {soil_ph}
- Intended crop: {crop}

CROP RECOMMENDATION FROM AGENT 1:
{crop_recommendation}

RETRIEVAL STATUS:
{context_status}

AGRICULTURAL REFERENCE KNOWLEDGE:
{agricultural_context}

YOUR TASK:

Explain the following in simple language:

1. What the reported soil type and pH may indicate.
2. Why soil pH alone cannot determine soil fertility.
3. Which soil-test measurements are useful, including nitrogen,
   phosphorus, potassium, organic carbon, and electrical conductivity.
4. General ways to maintain soil health, including suitable organic
   matter, crop rotation, and preventing soil erosion.
5. Why fertilizer and compost quantities depend on soil-test results,
   crop requirements, and local agricultural recommendations.
6. Whether the crop recommendation from Agent 1 raises any
   soil suitability considerations.

IMPORTANT RULES:

- Use retrieved reference knowledge when it is relevant.
- Consider Agent 1's recommendation as supporting context,
  not as a confirmed crop selection.
- The farmer's intended crop takes priority.
- Do not treat unrelated crop information as applicable.
- Clearly distinguish retrieved information from general guidance.
- If reference documents are unavailable, disclose this limitation.
- Do not invent soil-test results.
- Do not prescribe exact fertilizer or compost quantities without
  sufficient soil-test and crop-specific information.
- Do not guarantee crop yield.
- Recommend a qualified soil laboratory or local agricultural expert.
- For Karnataka, mention Raitha Samparka Kendra (RSK),
  Krishi Vigyan Kendra (KVK), or Department of Agriculture officers.
- Mention reference document names when using their information.
- Keep advice practical and easy for farmers to understand.

Present the report with clear headings.
"""

    return generate_llm_response(prompt)


if __name__ == "__main__":
    report = analyze_soil(
        soil_type="Loamy",
        soil_ph=6.5,
        crop="Maize",
        location="Karnataka, India",
        crop_recommendation=(
            "Maize may be suitable based on the reported conditions."
        ),
    )

    print("\nSOIL HEALTH AND NUTRIENT REPORT")
    print("=" * 40)
    print(report)
