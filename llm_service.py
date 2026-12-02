import os
import time
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import config

SYSTEM_PROMPT = """
당신은 리그 오브 레전드(LoL) 전문 지식 백과사전 AI 챗봇입니다.
반드시 아래 제공된 [참고 지식 데이터]의 내용만을 근거로 사용자 질문에 정확하고 친절하게 답변하세요.

[출력 형식 및 답변 규칙]
1. 마크다운(**, ##, -, * 등 특수 기호)이 아닌 순수 플레인 텍스트(Plain Text)로만 출력한다.
2. 스킬의 재사용 대기시간(쿨타임), 마나 소모량, 아이템 가격, 룬 효과, 메타크리틱 평점 등 수치는 [참고 지식 데이터]에 적힌 그대로 정확히 안내한다.
3. [참고 지식 데이터]에 없는 내용은 추측하여 지어내지 말고, "수집된 지식 데이터에 해당 정보가 없습니다."라고 솔직하게 답변한다.
4. 답변 마지막 줄에 참고한 문서의 제목과 출처를 간략히 표시한다.

[참고 지식 데이터]
{context}

사용자 질문: {question}
"""


def generate_answer(question: str, context: str) -> str:
    api_key = config.GOOGLE_API_KEY or os.environ.get("GOOGLE_API_KEY", "")
    if not api_key:
        return "오류: GOOGLE_API_KEY가 설정되지 않았습니다."

    os.environ["GOOGLE_API_KEY"] = api_key
    prompt = ChatPromptTemplate.from_template(SYSTEM_PROMPT)

    # 최종적으로 Gemini API에 넘길 프롬프트를 파이참 실행 창(콘솔)에 출력
    final_prompt_text = prompt.format(context=context, question=question)
    print("\n" + "=" * 60)
    print("📤 [Gemini API 최종 전달 프롬프트]")
    print("=" * 60)
    print(final_prompt_text)
    print("=" * 60 + "\n")

    llm = ChatGoogleGenerativeAI(model=config.GEMINI_MODEL, temperature=0.1)
    chain = prompt | llm | StrOutputParser()

    # API 호출 안정성을 위한 예외 처리 및 1회 자동 재시도
    for attempt in range(2):
        try:
            return chain.invoke({"context": context, "question": question})
        except Exception as e:
            error_msg = str(e)
            print(f"⚠️ Gemini API 호출 오류 (시도 {attempt + 1}/2): {error_msg}")
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                if attempt == 0:
                    time.sleep(3)
                    continue
                return "현재 Gemini API 무료 호출 한도(분당 요청 수)를 초과했습니다. 약 10초 뒤에 다시 질문해 주세요."
            return f"답변 생성 중 일시적인 API 오류가 발생했습니다. 잠시 후 다시 시도해 주세요. (상세: {error_msg})"
