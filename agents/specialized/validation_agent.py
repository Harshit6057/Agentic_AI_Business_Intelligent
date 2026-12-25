"""
Validation Agent — verifies every number in the final answer traces to a
tool output (evidence / citations / the question itself), and that the
answer is non-empty and cites evidence when evidence exists. Unsupported
numbers reject the answer with a specific error (tasks T-163 / T-172).
"""
from __future__ import annotations
import re
from agents import tools as _tools

_NUMBER = re.compile(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+\.\d+|-?\d+")


def extract_numbers(text: str) -> list[float]:
    out = []
    for m in _NUMBER.finditer(text or ""):
        try:
            out.append(float(m.group(0).replace(",", "")))
        except ValueError:
            continue
    return out


def _supported_numbers(state: dict) -> list[float]:
    nums: list[float] = []
    for e in _tools.collect_evidence(state):
        nums += extract_numbers(str(e.get("value", "")))
        nums += extract_numbers(str(e.get("source", "")))
    for c in state.get("citations") or []:
        nums += extract_numbers(str(c))
    nums += extract_numbers(state.get("question", ""))  # e.g. "next 30 days"
    return nums


def _is_supported(n: float, supported: list[float]) -> bool:
    for s in supported:
        if abs(n - s) <= max(0.011, abs(s) * 0.001):
            return True
    return False


def validate_answer(answer: str, state: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not answer or not answer.strip():
        return False, ["Empty final answer."]
    supported = _supported_numbers(state)
    unsupported = [n for n in extract_numbers(answer) if not _is_supported(n, supported)]
    if unsupported:
        errors.append(f"Unsupported numbers in answer: {unsupported}")
    if _tools.collect_evidence(state) and not _is_supported_numbers_present(answer, supported):
        errors.append("Answer cites no evidence-backed numbers.")
    return (not errors), errors


def _is_supported_numbers_present(answer: str, supported: list[float]) -> bool:
    return any(_is_supported(n, supported) for n in extract_numbers(answer))


def make_validation_node():
    def validation_node(state: dict) -> dict:
        passed, errors = validate_answer(state.get("final_answer", ""), state)
        return {"validation_passed": passed, "validation_errors": errors,
                "tool_calls": [{"tool": "validation_node",
                                "status": "passed" if passed else "failed"}]}

    return validation_node


validation_node = make_validation_node()
