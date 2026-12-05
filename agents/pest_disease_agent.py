
from agents.llm_client import generate_llm_response
from knowledge.retriever import retrieve_agriculture_knowledge


def analyze_pest_disease(
    crop: str,
    symptoms: str,
    location: str,
    growth_stage: str = "Unknown",
    crop_recommendation: str = "Not provided",
) -> str:
    """Analyze crop symptoms using RAG and OpenRouter."""

    # Validate inputs
    if not isinstance(crop, str) or not crop.strip():
        return "Invalid input: Crop cannot be empty."

    if not isinstance(symptoms, str) or not symptoms.strip():
        return "Invalid input: Symptoms cannot be empty."

    if not isinstance(location, str) or not location.strip():
        return "Invalid input: Location cannot be empty."

    if not isinstance(growth_stage, str) or not growth_stage.strip():
        growth_stage = "Unknown"

    if not isinstance(crop_recommendation, str):
        crop_recommendation = "Not provided"

    crop = crop.strip()
    symptoms = symptoms.strip()
    location = location.strip()
    growth_stage = growth_stage.strip()
    crop_recommendation = (
        crop_recommendation.strip() or "Not provided"
    )

    question = (
        f"Common pests, plant diseases, symptoms, prevention, "
        f"and integrated pest management for {crop}. "
        f"Observed symptoms: {symptoms}. "
        f"Growth stage: {growth_stage}. "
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
            "Pest and disease knowledge retrieval failed: "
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
You are the Pest and Disease Agent in a Agentic AI Agriculture Intelligence System.

FARM DETAILS:
- Crop: {crop}
- Location: {location}
- Growth stage: {growth_stage}
- Observed symptoms: {symptoms}

CROP RECOMMENDATION FROM AGENT 1:
{crop_recommendation}

RETRIEVAL STATUS:
{context_status}

AGRICULTURAL REFERENCE MATERIAL:
{agricultural_context}

TASK:

1. Identify possible pests or plant diseases that could explain
   the reported symptoms.
2. Explain the likely causes of the symptoms.
3. Suggest safe prevention and management methods.
4. Recommend integrated pest management (IPM).
5. Explain when a farmer should consult an agricultural expert.
6. Consider whether the crop recommendation raises any
   additional crop-monitoring considerations.

IMPORTANT SAFETY AND GROUNDING RULES:

- Use relevant reference material when available.
- Do not force unrelated reference information into the answer.
- Treat Agent 1's recommendation as supporting context,
  not as a confirmed crop selection.
- The farmer's intended crop takes priority.
- Clearly distinguish possible causes from confirmed diagnoses.
- Symptoms alone are not sufficient for a confirmed diagnosis.
- If evidence is insufficient, explain what additional information
  or field inspection is needed.
- Do not invent pest or disease identification results.
- Prefer preventive and non-chemical IPM methods where appropriate.
- Do not recommend unsafe pesticide use or unsupported dosages.
- Any pesticide recommendation must follow the locally approved
  product label and guidance from qualified agricultural experts.
- Do not invent treatment quantities or application schedules.
- Disclose when reference documents are unavailable.
- Mention reference document names when using their information.
- Recommend local agricultural experts for field-level confirmation.
- For Karnataka, mention Raitha Samparka Kendra (RSK),
  Krishi Vigyan Kendra (KVK), or Department of Agriculture officers.

Present the report in simple, farmer-friendly language.
Use clear headings and practical suggestions.
"""

    return generate_llm_response(prompt)


if __name__ == "__main__":
    report = analyze_pest_disease(
        crop="Maize",
        symptoms="Yellow leaves",
        location="Karnataka, India",
        growth_stage="Vegetative",
        crop_recommendation=(
            "Maize may be suitable based on the reported conditions."
        ),
    )

    print("\nPEST AND DISEASE REPORT")
    print("=" * 35)
    print(report)
