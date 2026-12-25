"""
BizIntel AI — Agent Shared State
TypedDict schema passed between all graph nodes (design.md section 5).
List fields used by parallel specialist branches use an ``operator.add``
reducer so concurrent writes merge instead of overwriting each other.
"""
from __future__ import annotations
import operator
from typing import Annotated, TypedDict, Optional


class AgentState(TypedDict, total=False):
    # Input
    session_id:     str
    question:       str
    user_question:  str          # alias used in design.md section 5
    workspace:      str          # "ecommerce" | "pharma" | "both"

    # Routing
    intent:         dict         # {sales, customer, forecast, inventory, policy, pharma, ecommerce, ...}
    next_agents:    list[str]    # agents the supervisor wants to call
    retry_count:    int
    iteration:      int
    force_fallback: bool         # deterministic synthesis after a failed validation
    requires_approval: bool      # true when the user asked for a business-changing action

    # Agent outputs (each agent writes its own key)
    sql_result:     Optional[dict]
    analytics_result: Optional[dict]
    forecast_result:  Optional[dict]
    rag_result:       Optional[dict]
    decision_result:  Optional[dict]
    findings:       list[str]

    # Final answer
    validation_passed: bool
    validation_errors: list[str]
    final_answer:   str
    citations:      Annotated[list[str], operator.add]
    data_labels:    Annotated[list[str], operator.add]
    evidence:       Annotated[list[dict], operator.add]
    recommendations: list[dict]
    assumptions:    list[str]
    tool_calls:     Annotated[list[dict], operator.add]
    tokens_used:    int
    execution_trace: Annotated[list[dict], operator.add]  # [{node, duration_ms, status}]
    error:          Optional[str]

    # Conversation memory (multi-turn, checkpointed per thread)
    history:        list[dict]   # [{role, content}]


MAX_ITERATIONS = 8
MAX_RETRIES    = 3
WORKSPACES     = ("ecommerce", "pharma", "both")
