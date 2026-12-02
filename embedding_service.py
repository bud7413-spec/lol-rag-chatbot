import json
import os
import shutil
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
import config


def get_embedding_model():
    return HuggingFaceEmbeddings(
        model_name=config.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )


def build_or_load_vectorstore():
    embeddings = get_embedding_model()

    # 이미 구축된 벡터 DB가 있으면 바로 로드
    if os.path.exists(config.CHROMA_DB_DIR) and os.listdir(config.CHROMA_DB_DIR):
        return Chroma(
            persist_directory=config.CHROMA_DB_DIR,
            embedding_function=embeddings
        )

    # 없으면 data/rag_knowledge_dataset.json에서 임베딩 대상 내용을 읽어 새로 구축
    print("⏳ 벡터 데이터베이스(ChromaDB)를 새로 구축하는 중...")
    with open(config.DATA_PATH, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    documents = []
    for item in raw_data:
        # 임베딩할 대상 텍스트 구성 (제목 + 카테고리 + 본문 내용)
        embed_text = f"[{item['category'].upper()}] {item['title']}\n{item['content']}"
        doc = Document(
            page_content=embed_text,
            metadata={
                "id": item["id"],
                "category": item["category"],
                "title": item["title"],
                "source": item.get("metadata", {}).get("source", "Riot Data Dragon")
            }
        )
        documents.append(doc)

    shutil.rmtree(config.CHROMA_DB_DIR, ignore_errors=True)
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=config.CHROMA_DB_DIR
    )
    print(f"✅ 총 {len(documents)}건 임베딩 및 벡터 DB 구축 완료!")
    return vectorstore
