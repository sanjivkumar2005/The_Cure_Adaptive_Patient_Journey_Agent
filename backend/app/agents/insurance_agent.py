"""
Insurance Claim Eligibility Agent.

Three-node LangGraph:
  1. 'check_policy'  – rule-based policy validation (no LLM)
  2. 'assess_claim'  – LLM assessment of claim reasonableness
  3. 'validate'      – merges rule-based and LLM results into final output
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Annotated

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel
from typing_extensions import TypedDict

from app.agents.llm import get_llm


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------

class ClaimEligibilityOutput(BaseModel):
    is_eligible: bool
    confidence: float  # 0.0–1.0
    reasons: list[str]
    recommended_amount: float | None = None
    flags: list[str]


# ---------------------------------------------------------------------------
# LLM partial output (used only in assess_claim node)
# ---------------------------------------------------------------------------

class _LLMAssessment(BaseModel):
    is_reasonable: bool
    confidence: float
    reasons: list[str]
    recommended_amount: float | None = None
    flags: list[str]


# ---------------------------------------------------------------------------
# Internal graph state
# ---------------------------------------------------------------------------

class _InsuranceState(TypedDict):
    messages: Annotated[list, add_messages]
    claim_data: dict
    policy_data: dict
    medical_data: dict
    rule_eligible: bool           # set by check_policy
    rule_reasons: list[str]       # reasons from rule check
    llm_assessment: _LLMAssessment | None
    output: ClaimEligibilityOutput | None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.fromisoformat(str(value)).date()
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------

def _build_graph() -> StateGraph:
    llm = get_llm()
    structured_llm = llm.with_structured_output(_LLMAssessment)

    def check_policy(state: _InsuranceState) -> dict:
        policy = state["policy_data"]
        claim = state["claim_data"]
        reasons: list[str] = []
        eligible = True

        is_active = policy.get("is_active", False)
        if not is_active:
            eligible = False
            reasons.append("Policy is not active.")

        valid_from = _to_date(policy.get("valid_from"))
        valid_until = _to_date(policy.get("valid_until"))
        submitted_at_raw = claim.get("submitted_at")
        submitted_date: date | None = None

        if submitted_at_raw is not None:
            submitted_date = _to_date(submitted_at_raw)

        today = date.today()
        check_date = submitted_date or today

        if valid_from is not None and check_date < valid_from:
            eligible = False
            reasons.append(
                f"Claim submitted ({check_date}) before policy start date ({valid_from})."
            )

        if valid_until is not None and check_date > valid_until:
            eligible = False
            reasons.append(
                f"Policy expired on {valid_until}; claim submitted on {check_date}."
            )

        return {"rule_eligible": eligible, "rule_reasons": reasons}

    def assess_claim(state: _InsuranceState) -> dict:
        # Skip LLM call if already ineligible by policy rules
        if not state["rule_eligible"]:
            return {"llm_assessment": None}

        policy = state["policy_data"]
        claim = state["claim_data"]
        medical = state["medical_data"]

        messages = [
            SystemMessage(
                content=(
                    "You are a medical insurance claim assessor. "
                    "Evaluate whether the claim amount is reasonable given the policy "
                    "type and the medical summary. Return structured output."
                )
            ),
            HumanMessage(
                content=(
                    f"Policy type: {policy.get('coverage_type', 'unknown')}\n"
                    f"Claim amount: {claim.get('amount_claimed', 0)}\n"
                    f"Medical summary: {str(medical)[:600]}"
                )
            ),
        ]

        assessment: _LLMAssessment = structured_llm.invoke(messages)
        return {"llm_assessment": assessment, "messages": messages}

    def validate(state: _InsuranceState) -> dict:
        rule_eligible = state["rule_eligible"]
        rule_reasons = state["rule_reasons"]
        llm = state["llm_assessment"]

        if not rule_eligible:
            output = ClaimEligibilityOutput(
                is_eligible=False,
                confidence=1.0,
                reasons=rule_reasons,
                recommended_amount=None,
                flags=["policy_check_failed"],
            )
            return {"output": output}

        if llm is None:
            # rule said eligible but no LLM result – default to eligible with medium confidence
            output = ClaimEligibilityOutput(
                is_eligible=True,
                confidence=0.5,
                reasons=rule_reasons,
                recommended_amount=None,
                flags=[],
            )
            return {"output": output}

        all_reasons = rule_reasons + llm.reasons
        flags = llm.flags if not llm.is_reasonable else []
        final_eligible = rule_eligible and llm.is_reasonable

        output = ClaimEligibilityOutput(
            is_eligible=final_eligible,
            confidence=llm.confidence,
            reasons=all_reasons,
            recommended_amount=llm.recommended_amount,
            flags=flags,
        )
        return {"output": output}

    graph = StateGraph(_InsuranceState)
    graph.add_node("check_policy", check_policy)
    graph.add_node("assess_claim", assess_claim)
    graph.add_node("validate", validate)
    graph.add_edge(START, "check_policy")
    graph.add_edge("check_policy", "assess_claim")
    graph.add_edge("assess_claim", "validate")
    graph.add_edge("validate", END)
    return graph


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_claim_assessment(
    claim_data: dict,
    policy_data: dict,
    medical_data: dict,
) -> ClaimEligibilityOutput:
    """Run the three-node claim assessment graph and return eligibility output."""
    graph = _build_graph()
    compiled = graph.compile()

    initial_state: _InsuranceState = {
        "messages": [],
        "claim_data": claim_data,
        "policy_data": policy_data,
        "medical_data": medical_data,
        "rule_eligible": True,
        "rule_reasons": [],
        "llm_assessment": None,
        "output": None,
    }

    result = compiled.invoke(initial_state)
    return result["output"]
