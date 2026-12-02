import json
import config
from embedding_service import build_or_load_vectorstore


class LoLRetriever:
    def __init__(self):
        self.vectorstore = build_or_load_vectorstore()
        with open(config.DATA_PATH, "r", encoding="utf-8") as f:
            self.raw_dataset = json.load(f)

    def search(self, query: str, k: int = config.TOP_K) -> str:
        """키워드 우선 매칭 + 벡터 유사도 검색을 결합한 하이브리드 검색"""
        matched_docs = []
        seen_ids = set()

        # 1단계: 챔피언/아이템/룬 고유명사 제목이 질문에 직접 포함된 경우 최우선 추출
        for item in self.raw_dataset:
            title_clean = item["title"].split("(")[0].strip()
            if len(title_clean) >= 2 and title_clean in query:
                source = item.get("metadata", {}).get("source", "DB")
                matched_docs.append(
                    f"[문서 제목: {item['title']} | 출처: {source}]\n{item['content']}"
                )
                seen_ids.add(item["id"])

        # 2단계: 임베딩 벡터 기반 의미 유사도 검색
        vector_results = self.vectorstore.similarity_search(query, k=k)
        for doc in vector_results:
            doc_id = doc.metadata.get("id", "")
            if doc_id not in seen_ids:
                title = doc.metadata.get("title", "제목 없음")
                source = doc.metadata.get("source", "출처 미상")
                matched_docs.append(
                    f"[문서 제목: {title} | 출처: {source}]\n{doc.page_content}"
                )
                seen_ids.add(doc_id)

        return "\n\n----------------------------------------\n\n".join(matched_docs[:k])
