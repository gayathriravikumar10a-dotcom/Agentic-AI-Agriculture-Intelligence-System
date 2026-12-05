
from agents.llm_client import generate_llm_response
from knowledge.retriever import retrieve_agriculture_knowledge


def analyze_weather_irrigation(
    crop: str,
    location: str,
    soil_type: str,
    water_availability: str,
    growth_stage: str = "Unknown",
    weather_information: str = "Not provided",
    crop_recommendation: str = "Not provided",
) -> str:
    """Provide weather and irrigation guidance using RAG and OpenRouter."""

    # Validate required inputs
    if not isinstance(crop, str) or not crop.strip():
        return "Invalid input: Crop cannot be empty."

    if not isinstance(location, str) or not location.strip():
        return "Invalid input: Location cannot be empty."

    if not isinstance(soil_type, str) or not soil_type.strip():
        return "Invalid input: Soil type cannot be empty."

    if (
        not isinstance(water_availability, str)
        or not water_availability.strip()
    ):
        return "Invalid input: Water availability cannot be empty."

    # Normalize optional inputs
    if not isinstance(growth_stage, str) or not growth_stage.strip():
        growth_stage = "Unknown"

    if (
        not isinstance(weather_information, str)
        or not weather_information.strip()
    ):
        weather_information = "Not provided"

    if not isinstance(crop_recommendation, str):
        crop_recommendation = "Not provided"

    crop = crop.strip()
    location = location.strip()
    soil_type = soil_type.strip()
    water_availability = water_availability.strip()
    growth_stage = growth_stage.strip()
    weather_information = weather_information.strip()
    crop_recommendation = (
        crop_recommendation.strip() or "Not provided"
    )

    # Retrieve relevant agricultural knowledge
    question = (
        f"Irrigation requirements, water management, soil moisture, "
        f"rainfall effects, and water conservation for {crop}. "
        f"Soil type: {soil_type}. "
        f"Growth stage: {growth_stage}. "
        f"Water availability: {water_availability}. "
        f"Location: {location}."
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
            "Weather and irrigation knowledge retrieval failed: "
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
            "Relevant agricultural reference documents were retrieved."
        )
    else:
        agricultural_context = (
            "No relevant agricultural reference documents are available."
        )

        context_status = (
            "Retrieval was unavailable."
            if not retrieval_available
            else "No relevant reference documents were found."
        )

    prompt = f"""
You are the Weather and Irrigation Agent in a Agentic AI Agriculture Intelligence System.

FARM INFORMATION:
- Crop: {crop}
- Location: {location}
- Soil type: {soil_type}
- Water availability: {water_availability}
- Growth stage: {growth_stage}
- Weather information supplied by the user: {weather_information}

CROP RECOMMENDATION FROM AGENT 1:
{crop_recommendation}

RETRIEVAL STATUS:
{context_status}

AGRICULTURAL REFERENCE MATERIAL:
{agricultural_context}

TASK:

Provide a practical report in simple farmer-friendly language.

Include:

1. General irrigation considerations for the crop and growth stage.
2. How soil type may affect water retention and irrigation.
3. How rainfall, temperature, and wind can affect water needs.
4. Signs that may indicate overwatering or underwatering.
5. Water conservation practices suitable for consideration.
6. What local weather information the farmer should check next.
7. Whether Agent 1's crop recommendation raises any additional
   water-management considerations.

IMPORTANT RULES:

- Use relevant agricultural reference material when available.
- Treat Agent 1's recommendation as supporting context,
  not as a confirmed crop selection.
- The farmer's intended crop takes priority.
- Do not force unrelated reference information into the answer.
- Clearly distinguish general agricultural guidance from actual
  weather observations.
- Do not claim to have retrieved live weather data.
- Treat weather information as unverified user-provided information.
- Do not invent rainfall, temperature, or forecast values.
- Do not prescribe a rigid irrigation schedule without enough data.
- Explain that water requirements vary with crop variety, soil,
  growth stage, rainfall, and local conditions.
- Disclose when reference documents are unavailable.
- Mention reference document names when relevant.
- Recommend checking the latest official local weather forecast.
- For Karnataka, farmers can contact RSK, KVK, or Agriculture Officers.
- Use clear, practical language.

Present the report with clear headings.
"""

    response = generate_llm_response(prompt)

    if not isinstance(response, str) or not response.strip():
        return "Weather and irrigation analysis could not be generated."

    if "analysis failed" in response.lower():
        return response

    return response.strip()


if __name__ == "__main__":
    report = analyze_weather_irrigation(
        crop="Maize",
        location="Karnataka, India",
        soil_type="Loamy",
        water_availability="Moderate irrigation",
        growth_stage="Vegetative stage",
        weather_information="No current forecast available",
        crop_recommendation=(
            "Maize may be suitable based on the reported conditions."
        ),
    )

    print("\nWEATHER AND IRRIGATION REPORT")
    print("=" * 40)
    print(report)
