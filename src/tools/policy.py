from __future__ import annotations

from langchain.tools import tool

from utils.calculation import json_payload, score_document
from utils.mock_data import RAG_DOCUMENTS


@tool
def search_policy_rag(question: str) -> str:
    """모의 PDF 정책 문서를 검색하고 Elasticsearch 형태의 결과를 반환한다."""

    hits = []
    for doc in RAG_DOCUMENTS:
        score = score_document(question, doc["text"])
        if score > 0:
            hits.append(
                {
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "score": score,
                    "snippet": doc["text"],
                }
            )
    hits.sort(key=lambda item: item["score"], reverse=True)
    return json_payload({"engine": "mock-elasticsearch", "hits": hits[:3]})
