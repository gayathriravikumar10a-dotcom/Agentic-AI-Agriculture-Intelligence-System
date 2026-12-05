
import logging
import time
import uuid

from langgraph.graph import StateGraph, START, END

from agents.logger_config import configure_logging
from agents.farm_state import FarmState

from agents.crop_recommendation_agent import recommend_crops
from agents.soil_health_agent import analyze_soil
from agents.pest_disease_agent import analyze_pest_disease
from agents.weather_irrigation_agent import analyze_weather_irrigation
from agents.farm_planning_agent import create_farm_plan

from agents.response_validator import validate_agent_response


# ==================================================
# LOGGING CONFIGURATION
# ==================================================

configure_logging()
logger = logging.getLogger(__name__)


def get_execution_id(state: FarmState) -> str:
    """Return the execution ID associated with this farm analysis."""
    return state.get("execution_id", "execution-not-assigned")


# ==================================================
# FARM INPUT VALIDATION
# ==================================================

def validate_farm_inputs(state: FarmState) -> None:
    """Validate essential farm details before running agents."""

    required_fields = [
        "location",
        "soil_type",
        "soil_ph",
        "water_availability",
        "season",
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in state
        or state[field] is None
        or (
            isinstance(state[field], str)
            and not state[field].strip()
        )
    ]

    if missing_fields:
        raise ValueError(
            "Missing required farm details: "
            + ", ".join(missing_fields)
        )

    soil_ph = state["soil_ph"]

    if isinstance(soil_ph, bool):
        raise ValueError(
            "Soil pH must be a number between 0 and 14."
        )

    try:
        soil_ph = float(soil_ph)
    except (TypeError, ValueError):
        raise ValueError("Soil pH must be a valid number.")

    if not 0 <= soil_ph <= 14:
        raise ValueError("Soil pH must be between 0 and 14.")

    if soil_ph != state["soil_ph"]:
        raise ValueError("Soil pH must be provided as a number.")


# ==================================================
# FAILURE RESPONSE DETECTION
# ==================================================

def is_failure_report(report: str) -> bool:
    """Identify error messages returned by agents or the LLM client."""

    failure_indicators = [
        "analysis failed",
        "could not complete its analysis",
        "quota is currently exhausted",
        "quota exceeded",
        "quota limit",
        "rate limit",
        "timed out",
        "could not connect",
        "api request failed",
        "unexpected error occurred",
    ]

    return any(
        indicator in report.lower()
        for indicator in failure_indicators
    )


# ==================================================
# SAFE AGENT EXECUTION AND RESPONSE VALIDATION
# ==================================================

def run_agent_safely(
    agent_name: str,
    agent_function,
    execution_id: str = "execution-not-assigned",
    **kwargs,
) -> tuple[str, str, float]:
    """Execute an agent safely, validate its response, and measure duration."""

    start_time = time.perf_counter()

    def get_duration() -> float:
        return round(time.perf_counter() - start_time, 4)

    try:
        logger.info(
            "[%s] Starting agent: %s",
            execution_id,
            agent_name,
        )

        result = agent_function(**kwargs)

        if not isinstance(result, str) or not result.strip():
            duration = get_duration()

            logger.error(
                "[%s] %s returned an empty or invalid response. "
                "Duration: %.4f seconds",
                execution_id,
                agent_name,
                duration,
            )

            return (
                "Agent analysis failed: no valid response returned.",
                "failed",
                duration,
            )

        if is_failure_report(result):
            duration = get_duration()

            logger.error(
                "[%s] %s returned a failure response. "
                "Duration: %.4f seconds",
                execution_id,
                agent_name,
                duration,
            )

            return result, "failed", duration

        agent_type_mapping = {
            "Crop Recommendation Agent": "crop_recommendation",
            "Soil Health Agent": "soil_health",
            "Pest and Disease Agent": "pest_disease",
            "Weather and Irrigation Agent": "weather_irrigation",
            "Farm Planning Agent": "farm_planning",
        }

        agent_type = agent_type_mapping.get(agent_name)

        validation = validate_agent_response(
            result,
            agent_type=agent_type,
        )

        if (
            validation.get("status") == "failed"
            or not validation.get("is_valid", False)
        ):
            duration = get_duration()

            logger.error(
                "[%s] %s response validation failed: %s. "
                "Duration: %.4f seconds",
                execution_id,
                agent_name,
                validation.get("issues", []),
                duration,
            )

            return (
                "Agent analysis failed: response did not pass validation.",
                "failed",
                duration,
            )

        warnings = validation.get("warnings", [])

        duration = get_duration()

        if warnings:
            logger.warning(
                "[%s] %s response needs review: %s. "
                "Duration: %.4f seconds",
                execution_id,
                agent_name,
                warnings,
                duration,
            )

            return result, "needs_review", duration

        logger.info(
            "[%s] %s completed successfully. "
            "Duration: %.4f seconds",
            execution_id,
            agent_name,
            duration,
        )

        return result, "success", duration

    except Exception:
        duration = get_duration()

        logger.exception(
            "[%s] Unexpected error while running %s. "
            "Duration: %.4f seconds",
            execution_id,
            agent_name,
            duration,
        )

        return (
            f"{agent_name} could not complete its analysis due to an unexpected error.",
            "failed",
            duration,
        )


# ==================================================
# AGENT STATUS AND EXECUTION TIME TRACKING
# ==================================================

def update_agent_tracking(
    state: FarmState,
    agent_name: str,
    status: str,
    report: str,
    execution_time: float,
) -> dict:
    """Update agent status, execution duration, and workflow errors."""

    statuses = dict(state.get("agent_status", {}))
    statuses[agent_name] = status

    execution_times = dict(
        state.get("agent_execution_times", {})
    )
    execution_times[agent_name] = execution_time

    errors = list(state.get("errors", []))

    if status == "failed":
        errors.append(report)

    return {
        "execution_id": get_execution_id(state),
        "agent_status": statuses,
        "agent_execution_times": execution_times,
        "errors": errors,
    }


# ==================================================
# AGENT 1: CROP RECOMMENDATION
# ==================================================

def crop_recommendation_node(state: FarmState) -> dict:
    validate_farm_inputs(state)

    execution_id = get_execution_id(state)

    report, status, duration = run_agent_safely(
        "Crop Recommendation Agent",
        recommend_crops,
        execution_id=execution_id,
        soil_type=state["soil_type"],
        soil_ph=state["soil_ph"],
        water_availability=state["water_availability"],
        season=state["season"],
        location=state["location"],
        current_crop=state.get("intended_crop"),
    )

    return {
        "crop_recommendation": report,
        **update_agent_tracking(
            state,
            "crop_recommendation",
            status,
            report,
            duration,
        ),
    }


# ==================================================
# AGENT 2: SOIL HEALTH
# ==================================================

def soil_health_node(state: FarmState) -> dict:
    execution_id = get_execution_id(state)

    report, status, duration = run_agent_safely(
        "Soil Health Agent",
        analyze_soil,
        execution_id=execution_id,
        soil_type=state["soil_type"],
        soil_ph=state["soil_ph"],
        crop=state.get("intended_crop", "Not yet selected"),
        location=state["location"],
        crop_recommendation=state.get(
            "crop_recommendation",
            "Not available",
        ),
    )

    return {
        "soil_health_report": report,
        **update_agent_tracking(
            state,
            "soil_health",
            status,
            report,
            duration,
        ),
    }


# ==================================================
# AGENT 3: PEST AND DISEASE
# ==================================================

def pest_disease_node(state: FarmState) -> dict:
    execution_id = get_execution_id(state)

    report, status, duration = run_agent_safely(
        "Pest and Disease Agent",
        analyze_pest_disease,
        execution_id=execution_id,
        crop=state.get("intended_crop", "Not yet selected"),
        symptoms=state.get(
            "symptoms",
            "No symptoms provided",
        ),
        location=state["location"],
        growth_stage=state.get("growth_stage", "Unknown"),
        crop_recommendation=state.get(
            "crop_recommendation",
            "Not available",
        ),
    )

    return {
        "pest_disease_report": report,
        **update_agent_tracking(
            state,
            "pest_disease",
            status,
            report,
            duration,
        ),
    }


# ==================================================
# AGENT 4: WEATHER AND IRRIGATION
# ==================================================

def weather_irrigation_node(state: FarmState) -> dict:
    execution_id = get_execution_id(state)

    report, status, duration = run_agent_safely(
        "Weather and Irrigation Agent",
        analyze_weather_irrigation,
        execution_id=execution_id,
        crop=state.get("intended_crop", "Not yet selected"),
        location=state["location"],
        soil_type=state["soil_type"],
        water_availability=state["water_availability"],
        growth_stage=state.get("growth_stage", "Unknown"),
        weather_information=state.get(
            "weather_information",
            "Not provided",
        ),
        crop_recommendation=state.get(
            "crop_recommendation",
            "Not available",
        ),
    )

    return {
        "weather_irrigation_report": report,
        **update_agent_tracking(
            state,
            "weather_irrigation",
            status,
            report,
            duration,
        ),
    }


# ==================================================
# AGENT 5: FARM PLANNING
# ==================================================

def farm_planning_node(state: FarmState) -> dict:
    """Generate a farm plan using available specialist reports."""

    execution_id = get_execution_id(state)

    report_fields = {
        "crop_recommendation": state.get(
            "crop_recommendation",
            "",
        ),
        "soil_health_report": state.get(
            "soil_health_report",
            "",
        ),
        "pest_disease_report": state.get(
            "pest_disease_report",
            "",
        ),
        "weather_irrigation_report": state.get(
            "weather_irrigation_report",
            "",
        ),
    }

    successful_reports = {
        field: report
        for field, report in report_fields.items()
        if (
            isinstance(report, str)
            and report.strip()
            and not is_failure_report(report)
        )
    }

    failed_reports = [
        field
        for field in report_fields
        if field not in successful_reports
    ]

    if not successful_reports:
        fallback = (
            "Farm plan could not be generated because all "
            "specialist agents failed. Please try again later."
        )

        logger.error(
            "[%s] Farm planning skipped because all "
            "specialist agents failed.",
            execution_id,
        )

        tracking = update_agent_tracking(
            state,
            "farm_planning",
            "failed",
            fallback,
            0.0,
        )

        return {
            "farm_plan": fallback,
            **tracking,
        }

    report_values = {
        field: successful_reports.get(
            field,
            "UNAVAILABLE: No successful specialist report. "
            "Do not invent findings.",
        )
        for field in report_fields
    }

    planning_result, planning_status, duration = run_agent_safely(
        "Farm Planning Agent",
        create_farm_plan,
        execution_id=execution_id,
        location=state["location"],
        intended_crop=state.get(
            "intended_crop",
            "Not yet selected",
        ),
        crop_recommendation=report_values[
            "crop_recommendation"
        ],
        soil_health_report=report_values[
            "soil_health_report"
        ],
        pest_disease_report=report_values[
            "pest_disease_report"
        ],
        weather_irrigation_report=report_values[
            "weather_irrigation_report"
        ],
    )

    if (
        planning_status in ("success", "needs_review")
        and failed_reports
    ):
        if planning_status == "success":
            planning_status = "partial"

        planning_result += (
            "\n\nWORKFLOW WARNING:\n"
            "The following specialist reports were unavailable: "
            f"{', '.join(failed_reports)}.\n"
            "This is a partial farm plan. Obtain the missing "
            "assessments before making dependent decisions."
        )

        logger.warning(
            "[%s] Farm plan generated with missing specialist "
            "reports: %s",
            execution_id,
            ", ".join(failed_reports),
        )

    tracking = update_agent_tracking(
        state,
        "farm_planning",
        planning_status,
        planning_result,
        duration,
    )

    return {
        "farm_plan": planning_result,
        **tracking,
    }


# ==================================================
# WORKFLOW PERFORMANCE SUMMARY
# ==================================================

def build_workflow_summary(
    result: dict,
    total_execution_time: float,
) -> dict:
    """Build a summary of agent outcomes and workflow performance."""

    statuses = result.get("agent_status", {})
    execution_times = result.get("agent_execution_times", {})

    status_counts = {
        "success": 0,
        "failed": 0,
        "needs_review": 0,
        "partial": 0,
    }

    for status in statuses.values():
        if status in status_counts:
            status_counts[status] += 1

    if execution_times:
        slowest_agent = max(
            execution_times,
            key=execution_times.get,
        )
        slowest_agent_time = execution_times[slowest_agent]
    else:
        slowest_agent = None
        slowest_agent_time = 0.0

    return {
        "total_agents": len(statuses),
        "successful_agents": status_counts["success"],
        "failed_agents": status_counts["failed"],
        "agents_needing_review": status_counts["needs_review"],
        "partially_completed_agents": status_counts["partial"],
        "slowest_agent": slowest_agent,
        "slowest_agent_execution_time": slowest_agent_time,
        "total_execution_time": total_execution_time,
        "agent_execution_times": dict(execution_times),
    }


# ==================================================
# BUILD LANGGRAPH WORKFLOW
# ==================================================

def build_agriculture_workflow():
    """Build the fault-tolerant five-agent workflow."""

    graph = StateGraph(FarmState)

    graph.add_node(
        "crop_recommendation",
        crop_recommendation_node,
    )

    graph.add_node(
        "soil_health",
        soil_health_node,
    )

    graph.add_node(
        "pest_disease",
        pest_disease_node,
    )

    graph.add_node(
        "weather_irrigation",
        weather_irrigation_node,
    )

    graph.add_node(
        "farm_planning",
        farm_planning_node,
    )

    graph.add_edge(START, "crop_recommendation")
    graph.add_edge("crop_recommendation", "soil_health")
    graph.add_edge("soil_health", "pest_disease")
    graph.add_edge("pest_disease", "weather_irrigation")
    graph.add_edge("weather_irrigation", "farm_planning")
    graph.add_edge("farm_planning", END)

    return graph.compile()


# ==================================================
# RUN FARM ANALYSIS WITH PERFORMANCE SUMMARY
# ==================================================

def run_farm_analysis(farm_details: FarmState) -> dict:
    """Run farm analysis and return execution and performance details."""

    execution_id = uuid.uuid4().hex[:12]

    initial_state = {
        **farm_details,
        "execution_id": execution_id,
    }

    logger.info(
        "[%s] Starting Agentic AI Agriculture Intelligence System workflow.",
        execution_id,
    )

    workflow_start = time.perf_counter()

    try:
        workflow = build_agriculture_workflow()
        result = workflow.invoke(initial_state)

        total_execution_time = round(
            time.perf_counter() - workflow_start,
            4,
        )

        summary = build_workflow_summary(
            result,
            total_execution_time,
        )

        result["total_execution_time"] = total_execution_time
        result["workflow_summary"] = summary

        logger.info(
            "[%s] Workflow completed in %.4f seconds.",
            execution_id,
            total_execution_time,
        )

        logger.info(
            "[%s] Agent statuses: %s",
            execution_id,
            result.get("agent_status", {}),
        )

        logger.info(
            "[%s] Agent execution times: %s",
            execution_id,
            result.get("agent_execution_times", {}),
        )

        logger.info(
            "[%s] Workflow performance summary: %s",
            execution_id,
            summary,
        )

        return result

    except Exception:
        logger.exception(
            "[%s] Workflow execution failed.",
            execution_id,
        )
        raise


# ==================================================
# MAIN EXECUTION
# ==================================================

if __name__ == "__main__":

    farm_details: FarmState = {
        "location": "Karnataka, India",
        "soil_type": "Loamy",
        "soil_ph": 6.5,
        "water_availability": "Moderate irrigation",
        "season": "Kharif",
        "intended_crop": "Maize",
        "symptoms": "Yellow leaves and small holes on some leaves",
        "growth_stage": "Vegetative stage",
        "weather_information": "No current forecast available",
    }

    result = run_farm_analysis(farm_details)

    print("\nAGENTIC AI AGRICULTURE INTELLIGENCE SYSTEM")
    print("=" * 55)

    print(f"\nExecution ID: {result.get('execution_id')}")

    print("\nWORKFLOW PERFORMANCE SUMMARY")
    print("-" * 55)

    summary = result.get("workflow_summary", {})

    print(
        f"Total execution time: "
        f"{summary.get('total_execution_time', 0):.4f} seconds"
    )
    print(f"Total agents: {summary.get('total_agents', 0)}")
    print(f"Successful agents: {summary.get('successful_agents', 0)}")
    print(f"Failed agents: {summary.get('failed_agents', 0)}")
    print(
        f"Agents needing review: "
        f"{summary.get('agents_needing_review', 0)}"
    )
    print(
        f"Partially completed agents: "
        f"{summary.get('partially_completed_agents', 0)}"
    )
    print(f"Slowest agent: {summary.get('slowest_agent')}")
    print(
        f"Slowest agent time: "
        f"{summary.get('slowest_agent_execution_time', 0):.4f} seconds"
    )

    print("\nAGENT EXECUTION STATUS")
    print("-" * 55)

    for agent, status in result.get("agent_status", {}).items():
        print(f"{agent}: {status.upper()}")

    print("\nAGENT EXECUTION TIMES")
    print("-" * 55)

    for agent, duration in result.get(
        "agent_execution_times", {}
    ).items():
        print(f"{agent}: {duration:.4f} seconds")

    print("\nWORKFLOW ERRORS")
    print("-" * 55)

    if result.get("errors"):
        for error in result["errors"]:
            print(error)
    else:
        print("No errors.")

    reports = [
        (
            "AGENT 1: CROP RECOMMENDATION",
            "crop_recommendation",
        ),
        (
            "AGENT 2: SOIL HEALTH AND NUTRIENTS",
            "soil_health_report",
        ),
        (
            "AGENT 3: PEST AND PLANT DISEASE",
            "pest_disease_report",
        ),
        (
            "AGENT 4: WEATHER AND IRRIGATION",
            "weather_irrigation_report",
        ),
        (
            "AGENT 5: FARM PLAN AND RISK MANAGEMENT",
            "farm_plan",
        ),
    ]

    for title, key in reports:
        print(f"\n{title}")
        print("-" * 55)
        print(result.get(key, "No report returned."))
