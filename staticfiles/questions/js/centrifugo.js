document.addEventListener("DOMContentLoaded", function() {
    if (!window.IS_AUTHENTICATED || !window.CENTRIFUGO_TOKEN) {
        return;
    }

    const centrifuge = new Centrifuge("ws://localhost:8001/connection/websocket", {
        token: window.CENTRIFUGO_TOKEN
    });

    const questionIdElement = document.getElementById("question-id");
    if (!questionIdElement) return;
    const questionId = questionIdElement.value;

    const sub = centrifuge.newSubscription(`questions:${questionId}`);

    sub.on("publication", function(ctx) {
        const answer = ctx.data;
        
        if (answer.author_id == window.CURRENT_USER_ID) return;

        const urlParams = new URLSearchParams(window.location.search);
        const currentPage = parseInt(urlParams.get("page") || "1");
        const lastPage = parseInt(document.getElementById("last-page-num")?.value || "1");

        if (currentPage === lastPage) {
            const answersContainer = document.getElementById("answers-list");
            
            if (answersContainer.querySelector('.no-answers')) {
                answersContainer.innerHTML = "";
            }

            const newAnswerHtml = `
                <div class="content-question" id="answer-${answer.id}">
                    <div class="content-question-side">
                        <img src="/static/core/img/avatar.png" alt="avatar" class="content-question-avatar">
                        
                        <div class="vote" data-answer-id="${answer.id}">
                            <button type="button" class="vote-btn vote-up">▲</button>
                            <span class="vote-count">${answer.rating}</span>
                            <button type="button" class="vote-btn vote-down">▼</button>
                        </div>
                    </div>

                    <div class="content-question-right">
                        <div class="content-question-body">
                            <p>${answer.text}</p>
                        </div>
                        <div class="content-question-footer">
                            <span>${answer.author}</span>
                            <span class="question-time">Только что</span>
                        </div>
                    </div>
                </div>
            `;

            answersContainer.insertAdjacentHTML('beforeend', newAnswerHtml);
            
            document.getElementById(`answer-${answer.id}`).scrollIntoView({ behavior: 'smooth' });
            
        } 
        else {
            alert(`Пользователь ${answer.author} только что оставил новый ответ! Обновите страницу, чтобы увидеть его.`);
        }
    });

    sub.subscribe();
    centrifuge.connect();
});
