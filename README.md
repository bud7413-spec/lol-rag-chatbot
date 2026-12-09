### 2.2 지식 구축을 위한 JSON 스키마

수집된 3개 카테고리의 원천 데이터를 단일 벡터 데이터베이스에서 효율적으로 검색하고 출처를 명확히 추적하기 위해 표준화된 JSON 스키마를 정의했다. 원본 API의 JSON 데이터에는 챔피언명, 쿨타임, 스킬 효과 등이 여러 하위 키로 흩어져 있어, 생성형 AI가 문맥을 혼동하지 않고 정확히 이해할 수 있도록 순수 파이썬 문자열 포맷팅(f-string) 코드로 항목별 라벨을 붙여 하나의 읽기 좋은 구조화 텍스트(`content`)로 정리했다.

재가공 스크립트(`data/build_rag_dataset.py`)를 통해 각 문서의 고유 식별자와 메타데이터를 파싱하여 `data/rag_knowledge_dataset.json`으로 변환한 뒤, 임베딩 모듈(`embedding_service.py`)에서 한국어 임베딩 모델(`jhgan/ko-sroberta-multitask`)을 이용해 ChromaDB에 인덱싱했다.

```json
{
  "id": "champion_Ahri",
  "category": "champion",
  "title": "아리 (Ahri) - 구미호",
  "content": "[기준: 16.23.1 패치 (Riot Data Dragon)]\n챔피언명: 아리 (Ahri) - 구미호\n역할군: Mage, Assassin\n배경 스토리: ...\n[스킬 상세 정보]\n• Q - 현혹의 구슬...",
  "metadata": {
    "source": "Riot Data Dragon",
    "file_name": "챔피언_아리.txt",
    "alias": "Ahri",
    "roles": ["Mage", "Assassin"]
  }
}
```

- **AI 미사용 및 순수 코드 기반 데이터 구축 증명:**
  지식 베이스 구축 과정에는 생성형 AI 모델이나 외부 LLM API가 일절 사용되지 않았으며, GitHub 저장소 내 수집·재가공 코드를 통해 이를 명확히 확인할 수 있다.
  - **파이썬 기본 내장 모듈만 사용:** `data/build_rag_dataset.py`는 외부 AI 라이브러리 없이 오직 파이썬 표준 라이브러리(`glob`, `json`, `os`, `re`)만을 임포트하여 동작한다.
  - **순수 정규표현식(Regex) 기반 파싱:** `re.search()` 패턴 매칭을 통해 원본 텍스트에서 챔피언명, 영문 별칭(`alias`), 역할군(`roles`)을 기계적으로 추출해 메타데이터에 매핑한다.
  - **원문 무가공 매핑 (`"content": text.strip()`):** 라이엇 공식 한국어 API(`ko_KR/championFull.json`)에서 수집된 원본 텍스트(`lore`, `cooldownBurn`, `costBurn`, `description` 등)를 AI 요약이나 변형 없이 앞뒤 공백만 제거하여 `content` 필드에 그대로 저장한다.

- **스키마 필드 정의:**
  - `id`: 벡터 DB 중복 적재를 방지하고 검색 결과를 식별하기 위한 고유 문자열 키이다.
  - `category`: 문서를 `champion`, `item`, `rune`으로 분류하는 도메인 구분자이다.
  - `title`: 챔피언명, 아이템명 등 핵심 개체명을 저장하며 하이브리드 검색 시 키워드 매칭 기준으로 활용한다.
  - `content`: 흩어진 공식 원천 JSON 키를 AI가 명확히 해석할 수 있도록 라벨링하여 구조화한 본문 텍스트로, 임베딩 벡터화 대상이자 LLM에 전달되는 핵심 근거 컨텍스트이다.
  - `metadata`: 데이터 출처(`source`), 원본 파일명(`file_name`), 영문 별칭(`alias`) 등 출처 검증용 부가 속성을 보관한다.
