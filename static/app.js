async function sendQuestion() {
    const input = document.getElementById("question-input");
    const chatBox = document.getElementById("chat-box");
    const question = input.value.trim();

    if (!question) return;

    // 사용자 메시지 화면 추가
    const userDiv = document.createElement("div");
    userDiv.className = "message user-msg";
    userDiv.textContent = question;
    chatBox.appendChild(userDiv);

    input.value = "";
    chatBox.scrollTop = chatBox.scrollHeight;

    // 로딩 메시지 표시
    const loadingDiv = document.createElement("div");
    loadingDiv.className = "message bot-msg";
        loadingDiv.textContent = "지식 데이터를 검색하고 답변을 작성하는 중입니다...";
    chatBox.appendChild(loadingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: question })
        });
        const data = await response.json();
        loadingDiv.textContent = data.answer;
    } catch (error) {
        loadingDiv.textContent = "서버 통신 중 오류가 발생했습니다: " + error;
    }
    chatBox.scrollTop = chatBox.scrollHeight;
}
