"""
Insurance Claim Eligibility Agent.

Three-node LangGraph:
  1. 'check_policy'  – rule-based policy & coverage validation (no LLM)
  2. 'assess_claim'  – LLM assessment of claim reasonableness (when configured)
  3. 'validate'      – merges rule-based and LLM results into final output
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Annotated

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel
from typing_extensions import TypedDict

from app.agents.llm import get_llm

logger = logging.getLogger(__name__)


class ClaimEligibilityOutput(BaseModel):
    is_eligible: bool
    confidence: float | None = None  # Only populated when model supports it
    reasons: list[str]
    recommended_amount: float | None = None
    flags: list[str]
    model_name: str = "llama-3.3-70b-versatile"


class _LLMAssessment(BaseModel):
    is_reasonable: bool
    confidence: float
    reasons: list[str]
    recommended_amount: float | None = None
    flags: list[str]


class _InsuranceState(TypedDict):
    messages: Annotated[list, add_messages]
    claim_data: dict
    policy_data: dict
    medical_data: dict
    rule_eligible: bool
    rule_reasons: list[str]
    rule_flags: list[str]
    llm_assessment: _LLMAssessment | None
    output: ClaimEligibilityOutput | None


def _to_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
    except (ValueError, TypeError):
        return None


def _run_rule_checks(policy: dict, claim: dict) -> tuple[bool, list[str], list[str]]:
    reasons: list[str] = []
    flags: list[str] = []
    eligible = True

    if not policy.get("is_active", False):
        eligible = False
        reasons.append("Policy is inactive or expired.")
        flags.append("policy_inactive")

    valid_from = _to_date(policy.get("valid_from"))
    valid_until = _to_date(policy.get("valid_until"))
    submitted_date = _to_date(claim.get("submitted_at")) or date.today()

    if valid_from is not None and submitted_date < valid_from:
        eligible = False
        reasons.append(f"Claim submitted ({submitted_date}) before policy start ({valid_from}).")
        flags.append("before_coverage_start")

    if valid_until is not None and submitted_date > valid_until:
        eligible = False
        reasons.append(f"Policy expired on {valid_until}; claim submitted on {submitted_date}.")
        flags.append("policy_expired")

    coverage_amt = float(policy.get("coverage_amount") or 0)
    claimed_amt = float(claim.get("amount_claimed") or 0)
    if claimed_amt <= 0:
        eligible = False
        reasons.append("Claimed amount must be greater than zero.")
        flags.append("invalid_amount")
    elif coverage_amt > 0 and claimed_amt > coverage_amt:
        eligible = False
        reasons.append(f"Claimed amount ({claimed_amt:,.2f}) exceeds policy coverage ({coverage_amt:,.2f}).")
        flags.append("exceeds_coverage_limit")

    if int(claim.get("documents_count") or 0) == 0:
        flags.append("missing_supporting_documents")
        reasons.append("No supporting medical/billing documents attached; manual review advised.")

    return eligible, reasons, flags


def _build_graph() -> StateGraph:
    llm = get_llm()
    structured_llm = llm.with_structured_output(_LLMAssessment)

    def check_policy(state: _InsuranceState) -> dict:
        eligible, reasons, flags = _run_rule_checks(state["policy_data"], state["claim_data"])
        return {"rule_eligible": eligible, "rule_reasons": reasons, "rule_flags": flags}

    def assess_claim(state: _InsuranceState) -> dict:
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
                    "type, coverage limit, and medical summary. Return structured output. "
                    "Do not invent missing facts."
                )
            ),
            HumanMessage(
                content=(
                    f"Policy type: {policy.get('coverage_type', 'unknown')}\n"
                    f"Coverage limit: {policy.get('coverage_amount', 0)}\n"
                    f"Claim amount: {claim.get('amount_claimed', 0)}\n"
                    f"Documents attached: {claim.get('documents_count', 0)}\n"
                    f"Medical summary: {str(medical)[:700]}"
                )
            ),
        ]

        assessment: _LLMAssessment = structured_llm.invoke(messages)
        return {"llm_assessment": assessment, "messages": messages}

    def validate(state: _InsuranceState) -> dict:
        rule_eligible = state["rule_eligible"]
        rule_reasons = state["rule_reasons"]
        rule_flags = state["rule_flags"]
        llm = state["llm_assessment"]

        if not rule_eligible:
            output = ClaimEligibilityOutput(
                is_eligible=False,
                confidence=None,
                reasons=rule_reasons,
                recommended_amount=0.0,
                flags=list(dict.fromkeys(["policy_check_failed"] + rule_flags)),
                model_name="rule-based-policy-validator",
            )
            return {"output": output}

        if llm is None:
            output = ClaimEligibilityOutput(
                is_eligible=True,
                confidence=None,
                reasons=rule_reasons or ["Passed automated policy eligibility rules."],
                recommended_amount=float(state["claim_data"].get("amount_claimed") or 0),
                flags=rule_flags,
                model_name="rule-based-policy-validator",
            )
            return {"output": output}

        all_reasons = rule_reasons + llm.reasons
        flags = list(dict.fromkeys(rule_flags + (llm.flags if not llm.is_reasonable else [])))
        final_eligible = rule_eligible and llm.is_reasonable

        output = ClaimEligibilityOutput(
            is_eligible=final_eligible,
            confidence=max(0.0, min(1.0, float(llm.confidence))),
            reasons=all_reasons,
            recommended_amount=llm.recommended_amount,
            flags=flags,
            model_name="llama-3.3-70b-versatile",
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


def run_claim_assessment(
    claim_data: dict,
    policy_data: dict,
    medical_data: dict,
) -> ClaimEligibilityOutput:
    """Run the three-node claim assessment graph; fall back deterministically if LLM unavailable."""
    try:
        graph = _build_graph()
        compiled = graph.compile()
        initial_state: _InsuranceState = {
            "messages": [],
            "claim_data": claim_data,
            "policy_data": policy_data,
            "medical_data": medical_data,
            "rule_eligible": True,
            "rule_reasons": [],
            "rule_flags": [],
            "llm_assessment": None,
            "output": None,
        }
        result = compiled.invoke(initial_state)
        return result["output"]
    except Exception as exc:
        logger.warning("LLM claim assessment unavailable (%s); running deterministic rule checks", exc)
        eligible, reasons, flags = _run_rule_checks(policy_data, claim_data)
        claimed = float(claim_data.get("amount_claimed") or 0)
        return ClaimEligibilityOutput(
            is_eligible=eligible,
            confidence=None,
            reasons=reasons or ["Passed deterministic policy & coverage rules; awaiting human reviewer."],
            recommended_amount=claimed if eligible else 0.0,
            flags=flags if eligible else list(dict.fromkeys(["policy_check_failed"] + flags)),
            model_name="rule-based-policy-validator",
        )
