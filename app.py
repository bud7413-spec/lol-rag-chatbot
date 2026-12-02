import os
import webbrowser
from threading import Timer
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import config
from retrieval_service import LoLRetriever
from llm_service import generate_answer

app = FastAPI(title="LoL RAG 지식 백과사전 챗봇")

# static 폴더 정적 파일 마운트
app.mount("/static", StaticFiles(directory="static"), name="static")

# 검색기 초기화
retriever = LoLRetriever()


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@app.get("/")
def read_root():
    return FileResponse("static/index.html")


@app.post("/ask", response_model=AskResponse)
def ask_question(req: AskRequest):
    user_question = req.question.strip()
    if not user_question:
        return AskResponse(answer="질문을 입력해 주세요.")

    context = retriever.search(user_question)
    answer = generate_answer(user_question, context)
    return AskResponse(answer=answer)


def open_browser():
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    if not config.GOOGLE_API_KEY and not os.environ.get("GOOGLE_API_KEY"):
        key_input = input("Google Gemini API 키를 입력하세요: ").strip()
        os.environ["GOOGLE_API_KEY"] = key_input
        config.GOOGLE_API_KEY = key_input

    Timer(1.5, open_browser).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
