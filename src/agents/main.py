from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any
from uuid import uuid4

from dotenv import load_dotenv

from .agent import build_agent
from .schemas import InquiryContext


def _to_printable(value: object) -> str:
    if hasattr(value, "model_dump"):
        return json.dumps(value.model_dump(), indent=2, ensure_ascii=False)
    if isinstance(value, str):
        return value
    return json.dumps(value, indent=2, ensure_ascii=False, default=str)


def _env_flag(name: str, default: bool = False) -> bool:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def _truncate(text: str, limit: int = 800) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}... [truncated {len(text) - limit} chars]"


def _summarize_trace_value(value: Any, limit: int = 1000) -> str:
    return _truncate(_to_printable(value), limit=limit)


def _print_trace_event(mode: str, payload: Any) -> None:
    if mode == "debug":
        event_type = payload.get("type")
        body = payload.get("payload", {})
        step = payload.get("step")

        if event_type == "checkpoint":
            next_nodes = body.get("next", [])
            print(f"[trace][step {step}] checkpoint -> next={next_nodes}")
            return

        if event_type == "task":
            name = body.get("name", "unknown")
            print(f"[trace][step {step}] task:start {name}")
            if name in {"model", "tools"}:
                print(_summarize_trace_value(body.get("input")))
            return

        if event_type == "task_result":
            name = body.get("name", "unknown")
            error = body.get("error")
            status = "error" if error else "ok"
            print(f"[trace][step {step}] task:end {name} status={status}")
            if error:
                print(_summarize_trace_value(error, limit=1200))
            if name in {"model", "tools"} or error:
                print(_summarize_trace_value(body.get("result"), limit=1500))
            return

        print(f"[trace][step {step}] {event_type}")
        return

    if mode == "messages":
        chunk, metadata = payload
        node = metadata.get("langgraph_node", "unknown")
        model_name = metadata.get("model_name") or metadata.get("ls_model_name")
        content = getattr(chunk, "content", "")
        tool_calls = getattr(chunk, "tool_calls", []) or []

        if tool_calls:
            print(f"[trace][message][{node}] tool_calls via {model_name}")
            print(_summarize_trace_value(tool_calls, limit=1200))
            return

        if content:
            print(f"[trace][message][{node}] content via {model_name}")
            print(_truncate(str(content), limit=1000))


def _invoke_with_trace(agent: Any, inputs: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    print("=== Trace ===")
    latest_values: dict[str, Any] | None = None

    for mode, payload in agent.stream(inputs, config=config, stream_mode=["debug", "messages", "values"]):
        if mode == "values":
            latest_values = payload
            continue
        _print_trace_event(mode, payload)

    print("=== Trace End ===")

    if latest_values is None:
        raise RuntimeError("Trace stream completed without any values payload.")

    return latest_values


def main(
    prompt: str = "CUST-100이 PRD-ALPHA 가입 대상인지 알려줘",
    customer_id: str = "CUST-100",
    channel: str = "web",
    project_root: str | Path = ".",
    thread_id: str | None = None,
    verbose: bool | None = None,
) -> None:
    """메인 에이전트를 실행하는 진입점."""

    load_dotenv()

    context = InquiryContext(
        customer_id=customer_id,
        channel=channel,
    )
    agent = build_agent(project_root=Path(project_root))
    inputs = {"messages": [{"role": "user", "content": prompt}]}
    config = {
        "configurable": {"thread_id": thread_id or f"session-{uuid4().hex[:8]}"},
        "context": asdict(context),
    }
    trace_enabled = _env_flag("DEEPAGENT_TRACE") if verbose is None else verbose

    result = _invoke_with_trace(agent, inputs, config) if trace_enabled else agent.invoke(inputs, config=config)

    print("=== Final message ===")
    print(_to_printable(result["messages"][-1].content))

    structured_response = result.get("structured_response")
    if structured_response is not None:
        print("\n=== Structured response ===")
        print(_to_printable(structured_response))


if __name__ == "__main__":
    main()
