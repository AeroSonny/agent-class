from __future__ import annotations

import json
from json import JSONDecodeError

from langchain.tools import tool

from utils.calculation import json_payload, safe_eval


def _load_snapshot(snapshot: str) -> dict[str, object]:
    """LLM이 전달한 스냅샷을 느슨하게 파싱한다."""

    if not snapshot.strip():
        return {}

    try:
        payload = json.loads(snapshot)
    except JSONDecodeError:
        return {}

    return payload if isinstance(payload, dict) else {}


def _unwrap_record(payload: dict[str, object]) -> dict[str, object]:
    record = payload.get("record")
    if isinstance(record, dict):
        return record
    return payload


@tool
def plan_calculation(
    question: str,
    customer_snapshot: str,
    sales_snapshot: str,
    product_snapshot: str,
    policy_snapshot: str,
) -> str:
    """RAG와 DB 결과를 조합해 검증 가능한 결정식을 만든다."""

    customer_payload = _load_snapshot(customer_snapshot)
    sales_payload = _load_snapshot(sales_snapshot)
    product_payload = _load_snapshot(product_snapshot)
    policy_payload = _load_snapshot(policy_snapshot)

    customer = _unwrap_record(customer_payload)
    product = _unwrap_record(product_payload)

    completed_sales = sales_payload.get("completed_sales_count", 0)
    internal_score = customer.get("internal_score", 0)
    internal_grade = customer.get("internal_grade", "")
    minimum_score = product.get("minimum_score", 999)
    allowed_grades = product.get("allowed_grades", [])
    required_completed_sales = product.get("required_completed_sales", 0)

    expression = (
        f"({internal_score} >= {minimum_score}) and "
        f"({json.dumps(internal_grade)} in {json.dumps(allowed_grades)}) and "
        f"({completed_sales} >= {required_completed_sales})"
    )

    result = safe_eval(expression)
    answer = "eligible" if result else "not eligible"

    return json_payload(
        {
            "question": question,
            "answer": answer,
            "expression": expression,
            "inputs": {
                "internal_score": internal_score,
                "internal_grade": internal_grade,
                "completed_sales_count": completed_sales,
                "minimum_score": minimum_score,
                "allowed_grades": allowed_grades,
                "required_completed_sales": required_completed_sales,
            },
            "policy_hits": len(policy_payload.get("hits", [])),
        }
    )


@tool
def execute_verification_code(expression: str) -> str:
    """안전한 파이썬 표현식을 실행해 계산 결과를 검증한다."""

    result = safe_eval(expression)
    return json_payload(
        {
            "tool": "code_executor",
            "expression": expression,
            "verified_result": result,
        }
    )
