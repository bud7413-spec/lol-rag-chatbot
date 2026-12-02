import os

# Google Gemini API 키 (환경변수 우선, 없으면 실행 시 입력받음)
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

# 모델 및 경로 설정
GEMINI_MODEL = "gemini-3-flash-preview"
EMBEDDING_MODEL = "jhgan/ko-sroberta-multitask"
DATA_PATH = os.path.join("data", "rag_knowledge_dataset.json")
CHROMA_DB_DIR = os.path.join("data", "lol_chroma_db")
TOP_K = 5
