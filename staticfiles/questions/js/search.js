document.addEventListener("DOMContentLoaded", function() {
    const searchInput = document.querySelector('.search-input');
    const searchForm = document.querySelector('.search-form');
    if (!searchInput || !searchForm) return;

    let suggestionsBox = document.createElement('div');
    suggestionsBox.className = 'search-suggestions';
    searchForm.style.position = 'relative';
    searchForm.appendChild(suggestionsBox);

    let timeout = null;

    searchInput.addEventListener('input', function() {
        const query = this.value.trim();
     
        clearTimeout(timeout);
        
        if (query.length < 2) {
            suggestionsBox.innerHTML = '';
            suggestionsBox.style.display = 'none';
            return;
        }

        timeout = setTimeout(() => {
            fetch(`/search/suggest/?q=${encodeURIComponent(query)}`)
                .then(response => response.json())
                .then(data => {
                    suggestionsBox.innerHTML = '';
                    if (data.results.length > 0) {
                        suggestionsBox.style.display = 'block';
                        data.results.forEach(item => {
                            const a = document.createElement('a');
                            a.href = `/question/${item.id}/`;
                            a.className = 'suggestion-item';
                            a.textContent = item.title;
                            suggestionsBox.appendChild(a);
                        });
                    } else {
                        suggestionsBox.style.display = 'none';
                    }
                });
        }, 300);
    });

    document.addEventListener('click', function(e) {
        if (!searchForm.contains(e.target)) {
            suggestionsBox.style.display = 'none';
        }
    });
});