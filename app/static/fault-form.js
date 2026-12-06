function filterOptions(select, attribute, value) {
  for (const option of select.options) {
    if (!option.value) continue;
    const available = Boolean(value) && option.dataset[attribute] === value;
    if (!available && option.selected) select.value = '';
    option.hidden = !available;
    option.disabled = !available;
  }
}

const faultForm = document.getElementById('fault-form');
if (faultForm) {
  const zone = faultForm.elements.zona_kodu;
  const equipment = faultForm.elements.qurgu_tag;
  const component = faultForm.elements.komponent_tag;
  const faultType = faultForm.elements.nov_kodu;

  function updateChoices() {
    filterOptions(equipment, 'zone', zone.value);
    filterOptions(component, 'equipment', equipment.value);
    filterOptions(faultType, 'category', component.selectedOptions[0]?.dataset.category);
  }

  faultForm.addEventListener('change', updateChoices);
  updateChoices();
}

const apiForm = document.querySelector('form[data-fault-api]');
if (apiForm) {
  const button = apiForm.querySelector('button[type="submit"]');
  const error = document.getElementById('fault-error');

  apiForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    error.hidden = true;

    const fields = new FormData(apiForm);
    const headers = {'Accept': 'application/json', 'X-CSRF-Token': fields.get('csrf_token')};
    fields.delete('csrf_token');
    const payload = Object.fromEntries(fields);
    const options = {method: 'POST', headers};
    if (Object.keys(payload).length) {
      headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(payload);
    }

    try {
      const response = await fetch(apiForm.action, options);
      if (response.redirected) {
        window.location.assign(response.url);
        return;
      }
      if (!response.ok) {
        const page = new DOMParser().parseFromString(await response.text(), 'text/html');
        error.textContent = page.querySelector('p')?.textContent || `Sorğu alınmadı (${response.status}).`;
        error.hidden = false;
        return;
      }

      if (apiForm.dataset.cardBase) {
        const data = await response.json();
        window.location.assign(apiForm.dataset.cardBase + data.nasazliq.id);
      } else {
        window.location.reload();
      }
    } catch {
      error.textContent = 'Serverlə əlaqə alınmadı. Yenidən cəhd et.';
      error.hidden = false;
    } finally {
      button.disabled = false;
    }
  });
}
