// script.js

document.addEventListener('DOMContentLoaded', () => {
  // 1) Toast-pop logic
  const toasts = document.querySelectorAll('.toast-item');
  toasts.forEach((toast, i) => {
    // slide in
    setTimeout(() => toast.classList.add('show'), i * 200);

    // slide out after 3s
    setTimeout(() => {
      toast.classList.remove('show');
      toast.classList.add('hide');
      toast.addEventListener('transitionend', () => toast.remove());
    }, 3000 + i * 200);
  });

  // 2) Optional client-side search filter 
  //    (only if you ever want to use JS search instead of server-side)
  const searchForm = document.querySelector('.search-form');
  if (searchForm) {
    searchForm.addEventListener('submit', e => {
      e.preventDefault();
      const input = document.getElementById('searchInput').value.toLowerCase();
      document.querySelectorAll('.job-card').forEach(card => {
        const title   = card.querySelector('.job-title')?.textContent.toLowerCase() || '';
        const company = card.querySelector('.job-company')?.textContent.toLowerCase() || '';
        if (title.includes(input) || company.includes(input)) {
          card.classList.remove('hidden');
        } else {
          card.classList.add('hidden');
        }
      });
    });
  }
});