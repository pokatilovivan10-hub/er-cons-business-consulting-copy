const quiz = document.querySelector('#er-quiz');
const step = quiz.querySelector('#er-quiz-goal');
const contact = quiz.querySelector('#er-quiz-contact');
const other = quiz.querySelector('#er-other');
const input = other.querySelector('input');
const error = quiz.querySelector('#er-quiz-error');
const selected = () => quiz.querySelector('input[name="er-goal"]:checked');

document.querySelector('#er-open-quiz').addEventListener('click', () => quiz.showModal());
window.addEventListener('keydown', (event) => {
  if (quiz.open && event.key === 'Escape') {
    event.preventDefault();
    quiz.close();
  }
}, true);
quiz.querySelector('.er-quiz-close').addEventListener('click', () => quiz.close());
quiz.addEventListener('click', (event) => {
  if (event.target === quiz) {
    const box = quiz.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) quiz.close();
  }
});
step.addEventListener('change', () => {
  other.hidden = selected()?.value !== 'Свой вариант';
  error.textContent = '';
});
quiz.querySelector('#er-quiz-next').addEventListener('click', () => {
  const goal = other.hidden ? selected()?.value : input.value.trim();
  if (!goal) {
    error.textContent = other.hidden ? 'Выберите цель проекта.' : 'Укажите вашу цель.';
    (other.hidden ? quiz.querySelector('input[name="er-goal"]') : input).focus();
    return;
  }
  const message = 'Здравствуйте! Хочу получить предварительную оценку проекта и полезный материал. Цель проекта: ' + goal;
  for (const id of ['tg', 'wa']) {
    const link = quiz.querySelector('#er-channel-' + id);
    const url = new URL(link.href);
    url.searchParams.set('text', message);
    link.href = url.href;
  }
  step.hidden = true;
  contact.hidden = false;
  quiz.querySelector('#er-channel-tg').focus();
});
quiz.querySelector('#er-quiz-back').addEventListener('click', () => {
  contact.hidden = true;
  step.hidden = false;
  selected()?.focus();
});
