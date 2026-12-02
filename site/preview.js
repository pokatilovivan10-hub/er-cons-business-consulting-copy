// Do not collect contact details or send test requests from the public review copy.
function replacePreviewForms() {
  document.querySelectorAll('form').forEach((form) => {
    const note = document.createElement('p');
    note.style.cssText = 'background:#fff;color:#161616;padding:12px;border-radius:8px;font:16px/1.4 Arial,sans-serif';
    note.append('В демоверсии форма не отправляет заявки. ');
    const link = document.createElement('a');
    link.href = 'https://t.me/ECONS_Lab';
    link.textContent = 'Обсудить проект в Telegram';
    note.append(link);
    form.replaceWith(note);
  });
}
document.addEventListener('submit', (event) => {
  event.preventDefault();
  event.stopImmediatePropagation();
}, true);
replacePreviewForms();
new MutationObserver(replacePreviewForms).observe(document.body, { childList: true, subtree: true });
