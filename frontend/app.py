import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/api/v1/analyze"

st.set_page_config(
    page_title="Agriculture Intelligence System",
    page_icon="🌱",
    layout="wide",
)

st.title("🌱 Agentic AI Agriculture Intelligence System")
st.write(
    "An intelligent agricultural advisory system powered by "
    "five specialized AI agents, LangGraph, RAG, and OpenRouter."
)

st.info(
    "Enter your farm information below to generate an integrated "
    "agricultural analysis."
)

with st.form("farm_analysis_form"):

    st.subheader("Farm Information")

    col1, col2 = st.columns(2)

    with col1:
        location = st.text_input(
            "Farm location",
            placeholder="e.g. Karnataka, India",
        )

        soil_type = st.selectbox(
            "Soil type",
            ["Loamy", "Clay", "Sandy", "Silty", "Black soil", "Red soil", "Other"],
        )

        soil_ph = st.number_input(
            "Soil pH",
            min_value=0.0,
            max_value=14.0,
            value=6.5,
            step=0.1,
        )

        water_availability = st.selectbox(
            "Water availability",
            ["Low", "Moderate irrigation", "High", "Rainfed"],
        )

    with col2:
        season = st.selectbox(
            "Growing season",
            ["Kharif", "Rabi", "Zaid", "Year-round"],
        )

        intended_crop = st.text_input(
            "Current or intended crop (optional)",
            placeholder="e.g. Maize",
        )

        growth_stage = st.selectbox(
            "Growth stage",
            ["Unknown", "Seedling", "Vegetative stage", "Flowering", "Fruiting", "Maturity"],
        )

        weather_information = st.text_input(
            "Weather information (optional)",
            placeholder="e.g. No current forecast available",
        )

    symptoms = st.text_area(
        "Crop symptoms or pest observations (optional)",
        placeholder="Describe yellow leaves, spots, holes, wilting, etc.",
    )

    submitted = st.form_submit_button(
        "🌾 Analyze My Farm",
        use_container_width=True,
    )

if submitted:

    if not location.strip():
        st.error("Please enter the farm location.")

    else:
        payload = {
            "location": location.strip(),
            "soil_type": soil_type,
            "soil_ph": soil_ph,
            "water_availability": water_availability,
            "season": season,
            "intended_crop": intended_crop.strip() or None,
            "symptoms": symptoms.strip() or None,
            "growth_stage": growth_stage,
            "weather_information": weather_information.strip() or None,
        }

        try:
            with st.spinner(
                "The five AI agents are analyzing your farm. "
                "This may take several minutes..."
            ):
                response = requests.post(
                    API_URL,
                    json=payload,
                    timeout=1200,
                )

            if response.status_code == 200:
                st.session_state["analysis_result"] = response.json()

            elif response.status_code == 422:
                st.error(f"Input validation error: {response.text}")

            else:
                st.error(
                    f"Backend returned HTTP {response.status_code}: "
                    f"{response.text}"
                )

        except requests.exceptions.Timeout:
            st.error(
                "The request timed out. Check the backend logs before "
                "submitting again; the workflow may still have been running."
            )

        except requests.exceptions.ConnectionError:
            st.error(
                "Cannot connect to FastAPI. Make sure the backend is "
                "running at http://127.0.0.1:8000."
            )

        except requests.exceptions.RequestException as exc:
            st.error(f"Request failed: {exc}")

result = st.session_state.get("analysis_result")

if result:
    st.divider()
    st.header("Farm Analysis Results")

    st.write(f"**Execution ID:** `{result.get('execution_id')}`")

    status = result.get("status", "unknown")

    if status == "success":
        st.success("All agent analyses completed successfully.")
    elif status == "needs_review":
        st.warning("Analysis completed, but some recommendations need review.")
    elif status == "partially_completed":
        st.warning("The workflow was only partially completed.")
    else:
        st.error("The workflow failed.")

    summary = result.get("workflow_summary", {})

    st.subheader("Workflow Performance")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total agents", summary.get("total_agents", 0))
    c2.metric("Successful", summary.get("successful_agents", 0))
    c3.metric("Failed", summary.get("failed_agents", 0))
    c4.metric(
        "Execution time",
        f"{summary.get('total_execution_time', 0):.2f} sec",
    )

    st.subheader("Agent Execution Status")

    statuses = result.get("agent_status", {})
    times = result.get("agent_execution_times", {})

    for agent, agent_status in statuses.items():
        duration = times.get(agent, 0)

        if agent_status == "success":
            st.success(f"{agent.replace('_', ' ').title()} — Success ({duration:.2f}s)")
        elif agent_status == "needs_review":
            st.warning(f"{agent.replace('_', ' ').title()} — Needs review ({duration:.2f}s)")
        elif agent_status == "partial":
            st.warning(f"{agent.replace('_', ' ').title()} — Partial ({duration:.2f}s)")
        else:
            st.error(f"{agent.replace('_', ' ').title()} — Failed ({duration:.2f}s)")

    st.divider()
    st.subheader("Specialized Agent Reports")

    reports = result.get("reports", {})

    report_titles = {
        "crop_recommendation": "1. Crop Recommendation",
        "soil_health": "2. Soil Health and Nutrients",
        "pest_disease": "3. Pest and Disease Analysis",
        "weather_irrigation": "4. Weather and Irrigation",
        "farm_plan": "5. Integrated Farm Plan",
    }

    for key, title in report_titles.items():
        with st.expander(title, expanded=(key == "farm_plan")):
            report = reports.get(key)
            st.markdown(report if report else "No report available.")

    errors = result.get("errors", [])

    if errors:
        st.subheader("Workflow Errors")
        for error in errors:
            st.error(error)

    st.caption(
        "AI-generated recommendations should be checked against local "
        "agricultural guidance and qualified experts before implementation."
    )
