from __future__ import annotations

from langchain.tools import ToolRuntime, tool

from agents.schemas import InquiryContext
from utils.calculation import json_payload
from utils.mock_data import get_customer, get_product, get_sales


@tool
def query_customer_db(
    runtime: ToolRuntime[InquiryContext],
    customer_id: str | None = None,
) -> str:
    """모의 고객 DB에서 고객 정보를 조회한다."""

    resolved_customer_id = customer_id or runtime.context.customer_id
    customer = get_customer(resolved_customer_id)
    return json_payload(
        {
            "source": "customer_db",
            "customer_id": resolved_customer_id,
            "record": customer,
        }
    )


@tool
def query_sales_db(
    runtime: ToolRuntime[InquiryContext],
    customer_id: str | None = None,
) -> str:
    """모의 판매 DB에서 판매 이력을 조회한다."""

    resolved_customer_id = customer_id or runtime.context.customer_id
    sales = get_sales(resolved_customer_id)
    return json_payload(
        {
            "source": "sales_db",
            "customer_id": resolved_customer_id,
            "records": sales,
            "completed_sales_count": sum(1 for row in sales if row["status"] == "completed"),
            "completed_sales_total": sum(row["amount"] for row in sales if row["status"] == "completed"),
        }
    )


@tool
def query_product_db(product_code: str) -> str:
    """모의 상품 DB에서 상품 정보와 가입 규칙을 조회한다."""

    product = get_product(product_code)
    return json_payload(
        {
            "source": "product_db",
            "product_code": product_code,
            "record": product,
        }
    )
