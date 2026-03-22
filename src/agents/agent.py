from __future__ import annotations

import os
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver

from prompts.system import SYSTEM_PROMPT
from tools import CUSTOM_TOOLS
from .schemas import InquiryContext, InquiryResponse

DEFAULT_MODEL = "openai:gpt-4.1"


def build_agent(project_root: str | os.PathLike[str] = ".", model_name: str | None = None):
    """하위 툴을 오케스트레이션하는 메인 deepagent를 생성한다."""

    root_dir = Path(project_root).resolve()
    memory_files = ["./AGENTS.md"] if (root_dir / "AGENTS.md").exists() else None

    model = init_chat_model(
        model_name or os.environ.get("DEEPAGENT_MODEL", DEFAULT_MODEL),
        temperature=0,
        max_tokens=1200,
        timeout=60,
    )

    return create_deep_agent(
        model=model,
        tools=CUSTOM_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        context_schema=InquiryContext,
        response_format=InquiryResponse,
        checkpointer=InMemorySaver(),
        backend=FilesystemBackend(root_dir=str(root_dir), virtual_mode=True),
        memory=memory_files,
    )
