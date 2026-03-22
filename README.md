# Deepagent 메인 에이전트 스켈레톤

이 샘플은 LangChain Python quickstart 구조를 참고해서, 메인 `deepagent`가 여러 하위 툴을 호출하는 형태로 만든 예제입니다.

## 구조

- 메인 `deepagent` 1개가 전체 흐름을 조정합니다.
- 하위 툴은 화이트보드 흐름대로 `RAG -> DB -> 계산식 생성 -> 코드 검증` 역할을 가집니다.
- 메인 에이전트가 질문 성격에 따라 어떤 툴을 어떤 순서로 부를지 결정합니다.

하위 툴은 다음과 같습니다.

- `search_policy_rag`: 모의 PDF/RAG 검색, Elasticsearch 유사 JSON 반환
- `query_customer_db`: 모의 고객 DB 조회
- `query_sales_db`: 모의 판매 DB 조회
- `query_product_db`: 모의 상품 DB 조회
- `plan_calculation`: 조회 결과를 결정식으로 변환
- `execute_verification_code`: 결정식 검증

## 파일 구성

- `src/agents/agent.py`: 메인 deepagent 생성
- `src/agents/main.py`: `main()` 실행 진입점
- `src/agents/schemas.py`: 런타임 컨텍스트와 구조화 응답
- `src/agents/tools/`: 하위 툴 정의
- `src/prompts/system.py`: 시스템 프롬프트
- `src/utils/`: mock 데이터와 계산 유틸
- `AGENTS.md`: 에이전트 메모리 파일

## 설치

```bash
uv venv
source .venv/bin/activate
uv pip install -e .
cp .env.example .env
```

`.env` 파일에 `OPENAI_API_KEY`를 넣으면 됩니다.

## 실행

기본 실행은 아래처럼 하면 됩니다.

```bash
deepagent-dev
```

또는 모듈 실행으로도 가능합니다.

```bash
python -m agents
```

내부 실행 과정을 자세히 보려면 trace 로그를 켜면 됩니다.

```bash
DEEPAGENT_TRACE=1 python -m agents
```

이때 [`main.py`](/Users/sonny/Desktop/didim/deepagent/src/agents/main.py) 의 기본값으로 다음 요청이 실행됩니다.

```python
main(
    prompt="CUST-100이 PRD-ALPHA 가입 대상인지 알려줘",
    customer_id="CUST-100",
    channel="web",
)
```

다른 시나리오를 실행하고 싶으면 직접 import 해서 `main()`에 인자를 넘기면 됩니다.

```python
from agents.main import main

main(
    prompt="CUST-200의 최근 판매 이력을 요약해줘",
    customer_id="CUST-200",
    channel="call-center",
)
```

제한 질문 예시는 아래와 같습니다.

```python
from agents.main import main

main(prompt="내 내부 점수와 등급을 알려줘")
```

## 참고

기본 백엔드는 `FilesystemBackend(root_dir=..., virtual_mode=True)` 입니다. 따라서 메인 에이전트는 deepagent 기본 계획 툴과 파일시스템 툴도 함께 사용할 수 있습니다. 여기서 추가한 커스텀 툴들은 메인 에이전트가 호출하는 업무용 하위 시스템 역할입니다.
