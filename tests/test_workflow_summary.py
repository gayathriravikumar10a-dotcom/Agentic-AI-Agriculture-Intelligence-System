
from agents.agriculture_workflow import build_workflow_summary


def test_workflow_summary_counts_agent_statuses():
    result = {
        "agent_status": {
            "crop_recommendation": "success",
            "soil_health": "success",
            "pest_disease": "failed",
            "weather_irrigation": "needs_review",
            "farm_planning": "partial",
        },
        "agent_execution_times": {
            "crop_recommendation": 1.2,
            "soil_health": 0.8,
            "pest_disease": 2.1,
            "weather_irrigation": 1.5,
            "farm_planning": 3.0,
        },
    }

    summary = build_workflow_summary(result, 9.5)

    assert summary["total_agents"] == 5
    assert summary["successful_agents"] == 2
    assert summary["failed_agents"] == 1
    assert summary["agents_needing_review"] == 1
    assert summary["partially_completed_agents"] == 1


def test_workflow_summary_identifies_slowest_agent():
    result = {
        "agent_status": {
            "crop_recommendation": "success",
            "soil_health": "success",
        },
        "agent_execution_times": {
            "crop_recommendation": 1.2,
            "soil_health": 3.8,
        },
    }

    summary = build_workflow_summary(result, 6.0)

    assert summary["slowest_agent"] == "soil_health"
    assert summary["slowest_agent_execution_time"] == 3.8


def test_workflow_summary_records_total_execution_time():
    result = {
        "agent_status": {
            "crop_recommendation": "success",
        },
        "agent_execution_times": {
            "crop_recommendation": 2.5,
        },
    }

    summary = build_workflow_summary(result, 4.75)

    assert summary["total_execution_time"] == 4.75


def test_workflow_summary_handles_empty_data():
    result = {
        "agent_status": {},
        "agent_execution_times": {},
    }

    summary = build_workflow_summary(result, 0.0)

    assert summary["total_agents"] == 0
    assert summary["successful_agents"] == 0
    assert summary["failed_agents"] == 0
    assert summary["slowest_agent"] is None
    assert summary["slowest_agent_execution_time"] == 0.0


def test_workflow_summary_preserves_individual_execution_times():
    execution_times = {
        "crop_recommendation": 1.1,
        "soil_health": 2.2,
    }

    result = {
        "agent_status": {
            "crop_recommendation": "success",
            "soil_health": "success",
        },
        "agent_execution_times": execution_times,
    }

    summary = build_workflow_summary(result, 5.0)

    assert summary["agent_execution_times"] == execution_times
