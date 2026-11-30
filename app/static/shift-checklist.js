const checklist = document.getElementById('shift-checklist');

checklist.addEventListener('change', (event) => {
  const answer = event.target;
  if (answer.type !== 'radio') return;

  const note = answer.closest('fieldset').querySelector('textarea');
  note.required = answer.value === 'yox';
});
