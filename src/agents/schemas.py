from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field


@dataclass(slots=True)
class InquiryContext:
    """메인 에이전트와 하위 툴이 함께 사용하는 런타임 컨텍스트."""

    customer_id: str = "CUST-100"
    channel: Literal["web", "branch", "call-center"] = "web"


class InquiryResponse(BaseModel):
    """메인 deepagent가 반환하는 구조화 응답."""

    intent: Literal["faq", "sales_history", "eligibility", "unsupported"] = Field(
        description="최종적으로 분류된 질의 유형",
    )
    answer: str = Field(description="사용자에게 전달할 최종 답변")
    used_tools: list[str] = Field(
        default_factory=list,
        description="메인 에이전트가 호출한 툴 이름 목록",
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="RAG 또는 DB 조회 결과에서 뽑은 핵심 근거 요약",
    )
    calculation_expression: str | None = Field(
        default=None,
        description="수치 검증이 필요할 때 생성된 결정식",
    )
    verification_result: str | None = Field(
        default=None,
        description="코드 실행 툴의 검증 결과",
    )
