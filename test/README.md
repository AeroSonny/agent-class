# Question Set Generator (LLM API)

`test` 폴더에서 여신/수신/디지털 질문 셋을 자동 생성하기 위한 실행 구조입니다.

## 폴더 구조

```text
test/
  configs/
    question_blueprint.json      # 도메인/카테고리/타입/품질규칙
  prompts/
    system_prompt.md             # 시스템 프롬프트 템플릿
  scripts/
    generate_question_set.py     # LLM API 호출 + 질문 셋 생성
    validate_question_set.py     # 생성 결과 검증
  output/
    .gitkeep
  env.sample                     # 환경 변수 예시
  requirements.txt               # 최소 의존성
```

## 빠른 시작

1. 의존성 설치

```bash
pip install -r test/requirements.txt
```

2. 환경 변수 설정

```bash
cp test/env.sample .env
# .env 또는 쉘에 OPENAI_API_KEY 설정
```

3. 프롬프트 확인(실제 API 호출 없음)

```bash
python3 test/scripts/generate_question_set.py --dry-run-prompt
```

4. 질문 셋 생성

```bash
OPENAI_API_KEY=... python3 test/scripts/generate_question_set.py \
  --count 30 \
  --domains 여신,수신,디지털 \
  --output test/output/question_set.json
```

5. 결과 검증

```bash
python3 test/scripts/validate_question_set.py --input test/output/question_set.json
```

## 출력 포맷

생성 파일은 아래 형태를 가집니다.

- `meta`: 생성 시각, 모델, 분포 정보
- `questions[]`: 질문 객체
  - `id`: `Q001` 형식
  - `domain`: `여신|수신|디지털|통합`
  - `group`: 질의 그룹
  - `type`: 질의 타입
  - `difficulty`: `beginner|intermediate`
  - `user_query`: 최종 사용자 질문 문장
  - `intent`: 질문 의도
  - `required_inputs`: 계산/판정에 필요한 입력 항목
  - `checks`: 검증 또는 유의사항

## 참고

- 기본 기준 파일은 `asset/nh_bestbanker_loan_digital.json`을 사용합니다.
- 현재 저장소에는 수신 세부 기준 파일이 없어, 수신 질문은 일반형으로 생성되고 `checks`에 확인 필요 문구를 포함하도록 설계했습니다.
