#!/usr/bin/env python3
"""Validate generated question-set JSON format."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


SCRIPT_PATH = Path(__file__).resolve()
TEST_ROOT = SCRIPT_PATH.parents[1]
DEFAULT_BLUEPRINT = TEST_ROOT / "configs" / "question_blueprint.json"
DEFAULT_INPUT = TEST_ROOT / "output" / "question_set.json"

REQUIRED_FIELDS = {
    "id",
    "domain",
    "group",
    "type",
    "difficulty",
    "user_query",
    "intent",
    "required_inputs",
    "checks",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="질문 셋 JSON 검증")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--blueprint", type=Path, default=DEFAULT_BLUEPRINT)
    return parser.parse_args()


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    args = parse_args()

    if not args.input.exists():
        print(f"입력 파일 없음: {args.input}", file=sys.stderr)
        return 2
    if not args.blueprint.exists():
        print(f"blueprint 파일 없음: {args.blueprint}", file=sys.stderr)
        return 2

    data = load_json(args.input)
    blueprint = load_json(args.blueprint)

    questions = data.get("questions")
    if not isinstance(questions, list):
        print("invalid: questions 배열이 없습니다.", file=sys.stderr)
        return 1

    allowed_domains = set(blueprint.get("domains", {}).keys())
    allowed_groups = set(blueprint.get("groups", []))
    allowed_types = set(blueprint.get("types", []))
    allowed_difficulty = {"beginner", "intermediate"}

    errors: list[str] = []
    ids: set[str] = set()

    for idx, item in enumerate(questions, start=1):
        if not isinstance(item, dict):
            errors.append(f"[{idx}] 객체가 아님")
            continue

        missing = REQUIRED_FIELDS - item.keys()
        if missing:
            errors.append(f"[{idx}] 필수 필드 누락: {sorted(missing)}")
            continue

        qid = item["id"]
        if qid in ids:
            errors.append(f"[{idx}] 중복 id: {qid}")
        ids.add(qid)

        if item["domain"] not in allowed_domains:
            errors.append(f"[{idx}] invalid domain: {item['domain']}")
        if item["group"] not in allowed_groups:
            errors.append(f"[{idx}] invalid group: {item['group']}")
        if item["type"] not in allowed_types:
            errors.append(f"[{idx}] invalid type: {item['type']}")
        if item["difficulty"] not in allowed_difficulty:
            errors.append(f"[{idx}] invalid difficulty: {item['difficulty']}")
        if not isinstance(item["required_inputs"], list) or len(item["required_inputs"]) == 0:
            errors.append(f"[{idx}] required_inputs 형식 오류")
        if not isinstance(item["checks"], list) or len(item["checks"]) == 0:
            errors.append(f"[{idx}] checks 형식 오류")

    if errors:
        print("검증 실패")
        for line in errors:
            print(f"- {line}")
        return 1

    domain_counter = Counter(item["domain"] for item in questions)
    group_counter = Counter(item["group"] for item in questions)

    print("검증 성공")
    print(f"총 질문 수: {len(questions)}")
    print(f"도메인 분포: {dict(domain_counter)}")
    print(f"그룹 분포: {dict(group_counter)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
