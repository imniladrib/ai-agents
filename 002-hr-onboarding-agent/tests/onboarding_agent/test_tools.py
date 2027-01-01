"""Tests for the search_handbook tool. No model calls: we call the tool like a normal function.

A function with @tool can still be called directly, so these tests check exactly the text that
the model would receive as the tool result.
"""

from agentlab.onboarding_agent.tools import search_handbook


def test_result_cites_file_and_section():
    result = search_handbook("pto accrual")
    # The citation line comes first, so the model can copy it into its answer.
    assert "[paid-time-off.md › PTO accrual]" in result
    assert "1.5 days" in result


def test_no_match_tells_the_model_to_say_it_does_not_know():
    result = search_handbook("purple elephants")
    assert "No handbook section matches" in result
    assert "asking HR" in result


def test_top_k_is_kept_between_1_and_5():
    # "days" matches many sections, so the limits are visible in the count.
    assert search_handbook("days", top_k=0).startswith("Found 1 ")
    assert search_handbook("days", top_k=50).startswith("Found 5 ")


def test_the_model_sees_the_docstring_and_arguments():
    # tool_spec is what Strands sends to the model: name, description and input schema.
    spec = search_handbook.tool_spec
    assert spec["name"] == "search_handbook"
    assert "cite the file and section" in spec["description"]
    assert set(spec["inputSchema"]["json"]["properties"]) == {"query", "top_k"}
