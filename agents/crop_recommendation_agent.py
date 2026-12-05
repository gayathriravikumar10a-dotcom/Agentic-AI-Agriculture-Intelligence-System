
from agents.llm_client import (
    client,
    MODEL_NAME,
    generate_llm_response,
)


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
    """Recommend potentially suitable crops for a farm."""

    if not isinstance(soil_type, str) or not soil_type.strip():
        return "Invalid input: Soil type cannot be empty."

    if (
        isinstance(soil_ph, bool)
        or not isinstance(soil_ph, (int, float))
        or not 0 <= soil_ph <= 14
    ):
        return "Invalid input: Soil pH must be between 0 and 14."

    if not isinstance(water_availability, str) or not water_availability.strip():
        return "Invalid input: Water availability cannot be empty."

    if not isinstance(season, str) or not season.strip():
        return "Invalid input: Season cannot be empty."

    if not isinstance(location, str) or not location.strip():
        return "Invalid input: Location cannot be empty."

    prompt = f"""
You are an agricultural crop recommendation expert.

FARM DETAILS:
Location: {location}
Soil type: {soil_type}
Soil pH: {soil_ph}
Water availability: {water_availability}
Season: {season}

TASK:
1. Suggest potentially suitable crops for these conditions.
2. Explain why each crop may be suitable.
3. Mention important soil and water considerations.
4. Do not invent local weather or soil-test results.
5. Do not prescribe exact fertilizer quantities without
   sufficient soil-test information.
6. Clearly distinguish general guidance from verified local advice.

LOCAL AGRICULTURAL SUPPORT IN KARNATAKA:
- Raitha Samparka Kendra (RSK)
- Krishi Vigyan Kendra (KVK)
- Department of Agriculture officers

Recommend confirming crop and seed variety suitability with
local agricultural experts before purchasing seeds.

Present the answer in clear sections and simple language.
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
