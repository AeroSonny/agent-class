#!/usr/bin/env python3
"""Generate beginner-friendly question sets using an LLM API.

Usage:
  python3 test/scripts/generate_question_set.py --count 40 --domains 여신,수신,디지털
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[2]
TEST_ROOT = SCRIPT_PATH.parents[1]

DEFAULT_BLUEPRINT = TEST_ROOT / "configs" / "question_blueprint.json"
DEFAULT_PROMPT = TEST_ROOT / "prompts" / "system_prompt.md"
DEFAULT_SOURCE = REPO_ROOT / "asset" / "nh_bestbanker_loan_digital.json"
DEFAULT_OUTPUT = TEST_ROOT / "output" / "question_set.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LLM API로 질문 셋 생성")
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--count", type=int, default=30)
    parser.add_argument("--difficulty", default="beginner", choices=["beginner", "intermediate", "mixed"])
    parser.add_argument("--domains", default="여신,수신,디지털", help="comma-separated domains")
    parser.add_argument("--blueprint", type=Path, default=DEFAULT_BLUEPRINT)
    parser.add_argument("--prompt-template", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--source-file", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--temperature", type=float, default=0.4)
    parser.add_argument("--dry-run-prompt", action="store_true")
    return parser.parse_args()


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def summarize_source(path: Path, char_limit: int = 6000) -> str:
    if not path.exists():
        return "기준 파일이 없어 일반적인 질문 생성만 수행합니다."

    try:
        data = load_json(path)
    except Exception:
        return f"기준 파일({path.name})을 JSON으로 읽지 못했습니다."

    lines: list[str] = []
    for section in data:
        eval_category = section.get("evaluation_category")
        eval_score = section.get("evaluation_score")
        if eval_category:
            lines.append(f"[{eval_category}] {eval_score or ''}".strip())

        for criteria in section.get("evaluation_criteria", []):
            category = criteria.get("category")
            if category:
                lines.append(f"- {category}")

            notes = criteria.get("notes")
            if isinstance(notes, str):
                lines.append(f"  note: {notes}")
            elif isinstance(notes, list):
                for note in notes[:2]:
                    lines.append(f"  note: {note}")

            details = criteria.get("details")
            if isinstance(details, dict):
                items = details.get("items", [])
                for item in items[:3]:
                    if isinstance(item, dict):
                        name = item.get("name") or item.get("category") or item.get("sub_category")
                        score = item.get("score") or item.get("value") or item.get("criteria")
                        if name and score:
                            lines.append(f"  - {name}: {score}")
            elif isinstance(details, list):
                for block in details[:2]:
                    if not isinstance(block, dict):
                        continue
                    sub = block.get("sub_category")
                    if sub:
                        lines.append(f"  - {sub}")

    text = "\n".join(lines)
    if len(text) <= char_limit:
        return text
    return text[:char_limit] + "\n...(truncated)"


def build_json_schema(count: int) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "questions": {
                "type": "array",
                "minItems": count,
                "maxItems": count,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "id": {"type": "string", "pattern": "^Q[0-9]{3}$"},
                        "domain": {"type": "string", "enum": ["여신", "수신", "디지털", "통합"]},
                        "group": {
                            "type": "string",
                            "enum": [
                                "점수 계산 요청",
                                "규정/판정 요청",
                                "의사결정/설명 요청",
                                "입력 준비",
                                "데이터 검증",
                                "결과 검산",
                                "행동 추천",
                                "리포트/모니터링",
                            ],
                        },
                        "type": {
                            "type": "string",
                            "enum": [
                                "통합 점수 조회형",
                                "통합 시뮬레이션형",
                                "목표 역산형",
                                "효율 비교형",
                                "우선순위 추천형",
                                "규정 판정형",
                                "한도/캡 반영형",
                                "기간/이월 반영형",
                                "비교 리포트형",
                                "검산/설명형",
                            ],
                        },
                        "difficulty": {"type": "string", "enum": ["beginner", "intermediate"]},
                        "user_query": {"type": "string", "minLength": 8, "maxLength": 100},
                        "intent": {"type": "string", "minLength": 4, "maxLength": 120},
                        "required_inputs": {
                            "type": "array",
                            "minItems": 1,
                            "maxItems": 8,
                            "items": {"type": "string", "minLength": 1, "maxLength": 30},
                        },
                        "checks": {
                            "type": "array",
                            "minItems": 1,
                            "maxItems": 4,
                            "items": {"type": "string", "minLength": 2, "maxLength": 50},
                        },
                    },
                    "required": [
                        "id",
                        "domain",
                        "group",
                        "type",
                        "difficulty",
                        "user_query",
                        "intent",
                        "required_inputs",
                        "checks",
                    ],
                },
            }
        },
        "required": ["questions"],
    }


def normalize_domains(domains_raw: str, allowed: set[str]) -> list[str]:
    domains = [part.strip() for part in domains_raw.split(",") if part.strip()]
    invalid = [d for d in domains if d not in allowed]
    if invalid:
        raise ValueError(f"지원하지 않는 domain: {invalid}. allowed={sorted(allowed)}")
    return domains


def build_user_prompt(
    blueprint: dict[str, Any],
    domains: list[str],
    difficulty: str,
    count: int,
    source_summary: str,
) -> str:
    focus_domains = {d: blueprint["domains"][d] for d in domains if d in blueprint.get("domains", {})}

    rules = blueprint.get("quality_rules", [])

    return (
        "아래 조건으로 질문 셋을 생성하세요.\n\n"
        f"[생성 개수]\n{count}\n\n"
        f"[난이도]\n{difficulty}\n\n"
        f"[대상 도메인]\n{', '.join(domains)}\n\n"
        "[도메인 정의]\n"
        f"{json.dumps(focus_domains, ensure_ascii=False, indent=2)}\n\n"
        "[그룹]\n"
        f"{json.dumps(blueprint.get('groups', []), ensure_ascii=False)}\n\n"
        "[타입]\n"
        f"{json.dumps(blueprint.get('types', []), ensure_ascii=False)}\n\n"
        "[품질 규칙]\n"
        f"{json.dumps(rules, ensure_ascii=False)}\n\n"
        "[참고 기준 요약]\n"
        f"{source_summary}\n\n"
        "[추가 지시]\n"
        "- 질문은 실제 사용자 발화처럼 작성\n"
        "- 수신 기준이 불명확한 질문은 checks에 '수신 세부기준 확인 필요' 포함\n"
        "- id는 Q001, Q002 ... 형식으로 순차 생성\n"
    )


def extract_message_text(message: Any) -> str:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content

    # Some SDK versions return list blocks.
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif hasattr(block, "text") and isinstance(block.text, str):
                parts.append(block.text)
        if parts:
            return "\n".join(parts)

    raise ValueError("LLM 응답에서 텍스트를 추출하지 못했습니다.")


def generate_question_set(
    model: str,
    system_prompt: str,
    user_prompt: str,
    schema: dict[str, Any],
    temperature: float,
) -> dict[str, Any]:
    if OpenAI is None:
        raise RuntimeError("openai 패키지가 설치되어 있지 않습니다. `pip install -r test/requirements.txt` 실행")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY 환경변수가 필요합니다.")

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "question_set",
                "schema": schema,
                "strict": True,
            },
        },
    )

    message = response.choices[0].message
    text = extract_message_text(message)
    data = json.loads(text)
    if "questions" not in data or not isinstance(data["questions"], list):
        raise ValueError("응답 JSON에 questions 배열이 없습니다.")
    return data


def enrich_output(raw: dict[str, Any], model: str, domains: list[str], difficulty: str) -> dict[str, Any]:
    questions = raw["questions"]
    domain_counter = Counter(item["domain"] for item in questions)
    group_counter = Counter(item["group"] for item in questions)

    return {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "domains": domains,
            "difficulty": difficulty,
            "total_questions": len(questions),
            "domain_distribution": dict(domain_counter),
            "group_distribution": dict(group_counter),
        },
        "questions": questions,
    }


def main() -> int:
    args = parse_args()

    if args.count <= 0:
        print("--count 는 1 이상이어야 합니다.", file=sys.stderr)
        return 2

    if not args.blueprint.exists():
        print(f"blueprint 파일을 찾을 수 없습니다: {args.blueprint}", file=sys.stderr)
        return 2

    blueprint = load_json(args.blueprint)
    system_prompt = load_text(args.prompt_template)

    allowed_domains = set(blueprint.get("domains", {}).keys())
    try:
        domains = normalize_domains(args.domains, allowed_domains)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    source_summary = summarize_source(args.source_file)
    user_prompt = build_user_prompt(
        blueprint=blueprint,
        domains=domains,
        difficulty=args.difficulty,
        count=args.count,
        source_summary=source_summary,
    )

    if args.dry_run_prompt:
        print("===== SYSTEM PROMPT =====")
        print(system_prompt)
        print("\n===== USER PROMPT =====")
        print(user_prompt)
        return 0

    schema = build_json_schema(args.count)

    try:
        raw = generate_question_set(
            model=args.model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=schema,
            temperature=args.temperature,
        )
    except Exception as exc:
        print(f"질문 생성 실패: {exc}", file=sys.stderr)
        return 1

    output = enrich_output(raw=raw, model=args.model, domains=domains, difficulty=args.difficulty)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"질문 셋 생성 완료: {args.output}")
    print(f"총 {output['meta']['total_questions']}건")
    print(f"도메인 분포: {output['meta']['domain_distribution']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
