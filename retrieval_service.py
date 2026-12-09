import json
import config
from embedding_service import build_or_load_vectorstore


class LoLRetriever:
    def __init__(self):
        self.vectorstore = build_or_load_vectorstore()
        with open(config.DATA_PATH, "r", encoding="utf-8") as f:
            self.raw_dataset = json.load(f)

    def search(self, query: str, k: int = config.TOP_K) -> str:
        """키워드 우선 매칭 + 하위 아이템 연쇄 검색 + 역할군 기반 다중 카테고리 벡터 검색"""
        matched_docs = []
        seen_ids = set()
        matched_champ_info = ""
        sub_item_names = []

        # 1단계: 챔피언/아이템/룬 고유명사 제목이 질문에 직접 포함된 경우 최우선 추출
        for item in self.raw_dataset:
            title_clean = item["title"].split("(")[0].strip()
            if len(title_clean) >= 2 and title_clean in query:
                source = item.get("metadata", {}).get("source", "DB")
                matched_docs.append(
                    f"[문서 제목: {item['title']} | 출처: {source}]\n{item['content']}"
                )
                seen_ids.add(item["id"])

                if item["category"] == "champion":
                    roles = ", ".join(item.get("metadata", {}).get("roles", []))
                    matched_champ_info = f"{roles} {item['content'][:200]}"
                elif item["category"] == "item":
                    # 아이템 본문에서 '하위 조합 아이템:' 목록 추출
                    for line in item["content"].splitlines():
                        if line.startswith("하위 조합 아이템:"):
                            raw_subs = line.replace("하위 조합 아이템:", "").strip()
                            if raw_subs and raw_subs != "없음":
                                sub_item_names.extend([s.strip() for s in raw_subs.split(",")])

        # 1-2단계: 질문에 '하위', '재료', '조합', '가격', '정보' 등이 포함된 경우 하위 아이템 문서 자동 추가
        item_detail_keywords = ["하위", "재료", "조합", "가격", "정보", "상세"]
        if sub_item_names and any(kw in query for kw in item_detail_keywords):
            for sub_name in sub_item_names:
                for item in self.raw_dataset:
                    if item["category"] == "item" and item["title"].strip() == sub_name:
                        if item["id"] not in seen_ids:
                            source = item.get("metadata", {}).get("source", "DB")
                            matched_docs.append(
                                f"[하위 아이템 문서: {item['title']} | 출처: {source}]\n{item['content']}"
                            )
                            seen_ids.add(item["id"])
                        break

        # 2단계: 빌드/룬/아이템 추천 질문일 경우 챔피언 특성 기반 룬·아이템 추가 검색
        recommend_keywords = ["추천", "빌드", "아이템", "템트리", "룬"]
        if matched_champ_info and any(kw in query for kw in recommend_keywords):
            rune_docs = self.vectorstore.similarity_search(
                matched_champ_info, k=3, filter={"category": "rune"}
            )
            item_docs = self.vectorstore.similarity_search(
                matched_champ_info, k=4, filter={"category": "item"}
            )
            for doc in rune_docs + item_docs:
                doc_id = doc.metadata.get("id", "")
                if doc_id not in seen_ids:
                    title = doc.metadata.get("title", "제목 없음")
                    source = doc.metadata.get("source", "출처 미상")
                    matched_docs.append(
                        f"[문서 제목: {title} | 출처: {source}]\n{doc.page_content}"
                    )
                    seen_ids.add(doc_id)

        # 3단계: 일반 의미 유사도 검색으로 나머지 슬롯 보충
        vector_results = self.vectorstore.similarity_search(query, k=k)
        for doc in vector_results:
            doc_id = doc.metadata.get("id", "")
            if doc_id not in seen_ids and len(matched_docs) < 8:
                title = doc.metadata.get("title", "제목 없음")
                source = doc.metadata.get("source", "출처 미상")
                matched_docs.append(
                    f"[문서 제목: {title} | 출처: {source}]\n{doc.page_content}"
                )
                seen_ids.add(doc_id)

        return "\n\n----------------------------------------\n\n".join(matched_docs)
