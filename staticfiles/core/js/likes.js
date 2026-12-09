function getCookie(name) {
    const v = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return v ? v.pop() : '';
}

document.querySelectorAll('.vote').forEach(widget => {
    const questionId = widget.dataset.questionId;
    const answerId = widget.dataset.answerId;
    const url = questionId ? '/ajax/question/like/' : '/ajax/answer/like/';
    const objectId = questionId || answerId;

    widget.querySelectorAll('.vote-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (btn.disabled) return;
            const type = btn.classList.contains('vote-up') ? 'like' : 'dislike';
            const resp = await fetch(url, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `object_id=${objectId}&type=${type}`,
            });

            if (resp.status === 403) {
                alert('Войдите, чтобы голосовать.');
                return;
            }
            const data = await resp.json();
            if (data.error) {
                alert('Ошибка: ' + JSON.stringify(data.error));
                return;
            }
            widget.querySelector('.vote-count').textContent = data.rating;
        });
    });

    const correctBtn = widget.querySelector('.correct-btn');
    if (correctBtn) {
        correctBtn.addEventListener('click', async () => {
            const resp = await fetch('/ajax/answer/correct/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `answer_id=${answerId}`,
            });
            if (resp.status === 403) {
                alert('Только автор вопроса может отметить правильный ответ.');
                return;
            }
            const data = await resp.json();
            if (data.ok) {
                location.reload();
            }
        });
    }
});
