# 🎮 리그 오브 레전드(LoL) RAG 기반 지식 백과사전 AI 챗봇

## 1. 프로젝트 개요
* **목적:** 최신 패치 기준의 리그 오브 레전드 챔피언·아이템·룬 도감(489건)과 메타크리틱(Metacritic) 외부 평가 데이터를 결합하여, 환각(Hallucination) 없이 정확한 수치와 게임 지식을 답변하는 맞춤형 RAG(검색 증강 생성) 챗봇 구축
* **핵심 기술:** Python, Streamlit, LangChain, ChromaDB, HuggingFace Embeddings (`ko-sroberta-multitask`), Google Gemini (`gemini-3-flash-preview`), BeautifulSoup4

---

## 2. 시스템 아키텍처 및 데이터 파이프라인

```text
[1단계: 다중 소스 데이터 수집] lol_data_collector.py
   ├── Riot Data Dragon API: 챔피언 스킬·쿨타임·소모값(173명), 아이템(254건), 룬(62건) 수집
   ├── Metacritic 웹 크롤링: 전문가 메타스코어(78점), 유저 평점, 평론가 한줄평 수집
   └── 방화벽 폴백(Fallback): 외부 API 차단 환경 감지 시 로컬 마스터 데이터셋 자동 복원
          │
          ▼
[2단계: 통합 JSON 스키마 재가공] build_rag_dataset.py
   └── 카테고리(champion, item, rune, metacritic) 및 출처 메타데이터 표준화 -> rag_knowledge_dataset.json
          │
          ▼
[3단계: 벡터 DB 인덱싱] build_vector_db.py
   └── 한국어 임베딩 모델(jhgan/ko-sroberta-multitask) 벡터화 -> ChromaDB 영구 저장(lol_chroma_db)
          │
          ▼
[4단계: 하이브리드 검색 웹 챗봇] app.py (Streamlit)
   └── 키워드 매칭 + 벡터 유사도 하이브리드 검색(Top-K=5) -> 근거 기반 답변 출력
```

---

## 3. 통합 JSON 지식 스키마 설계
모든 도메인 문서를 단일 파이프라인에서 검색하고 출처를 명확히 표시하기 위해 아래와 같이 JSON 스키마를 설계했습니다.

```json
{
  "id": "champion_Ahri",
  "category": "champion",
  "title": "아리 (Ahri) - 구미호",
  "content": "[기준: 최신 패치 (Riot Data Dragon)] 챔피언명: 아리 (Ahri) - 구미호 / 역할군: Mage, Assassin / 스킬 상세 정보...",
  "metadata": {
    "source": "Riot Data Dragon",
    "file_name": "챔피언_아리.txt",
    "alias": "Ahri",
    "roles": ["Mage", "Assassin"]
  }
}
```

---

## 4. 트러블슈팅 및 핵심 구현 성과
* **특수 게임 모드 데이터 오염 해결:** API 수집 과정에서 이벤트/특수 모드용 더미 데이터가 일반 챔피언 파일을 덮어쓰는 문제를 발견하고, 소환사의 협곡 기준 데이터만 정제 수집하여 정확도를 확보했습니다.
* **하이브리드 검색(Hybrid Search) 도입:** 순수 벡터 검색만 사용 시 고유명사(룬 이름, 스킬명)가 누락되는 한계를 개선하기 위해 **제목 키워드 우선 매칭과 벡터 의미 검색을 결합**했습니다.
* **환각 방지(Hallucination Control):** 시스템 프롬프트를 통해 지식 베이스에 없는 프로게이머 전적이나 대회 결과 질문에는 추측을 금지하고 *"수집된 지식 데이터에 해당 정보가 없습니다"*라고 응답하도록 제어했습니다.

---

## 5. 실행 방법

### 1) 필수 패키지 설치
```bash
pip install -r requirements.txt
```

### 2) 데이터 구축 및 웹 챗봇 실행
```bash
python lol_data_collector.py
python build_rag_dataset.py
python build_vector_db.py
python app.py
```

---

## 6. 시연 및 검증 결과

| 테스트 항목 | 질문 예시 | 챗봇 응답 결과 |
| :--- | :--- | :--- |
| **챔피언 스킬/쿨타임** | "갈리오 E 스킬 쿨타임 알려줘" | 레벨별 재사용 대기시간, 소모값, 효과 및 출처 정확히 출력 |
| **룬 상세 효과** | "치명적 속도 룬 설명해 줘" | 키워드 매칭을 통해 해당 룬 문서의 상세 효과 정확히 안내 |
| **아이템 조합/가격** | "무한의 대검 총 가격과 하위 아이템 뭐야?" | 총 골드, 조합비, 하위 재료 아이템 목록 정확히 출력 |
| **외부 평가 조회** | "롤 메타크리틱 전문가 평점 몇 점이야?" | 메타스코어 78점 및 주요 평론가 한줄평 요약 답변 |
| **환각 방지 검증** | "2026년 LCK 우승팀 어디야?" | 미보유 데이터임을 안내하며 거짓 정보 생성 차단 |
