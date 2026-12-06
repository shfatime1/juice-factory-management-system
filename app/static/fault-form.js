const faultForm = document.getElementById('fault-form');
const zone = faultForm.elements.zona_kodu;
const equipment = faultForm.elements.qurgu_tag;
const component = faultForm.elements.komponent_tag;
const faultType = faultForm.elements.nov_kodu;

function filterOptions(select, attribute, value) {
  for (const option of select.options) {
    if (!option.value) continue;
    const available = Boolean(value) && option.dataset[attribute] === value;
    if (!available && option.selected) select.value = '';
    option.hidden = !available;
    option.disabled = !available;
  }
}

function updateChoices() {
  filterOptions(equipment, 'zone', zone.value);
  filterOptions(component, 'equipment', equipment.value);
  filterOptions(faultType, 'category', component.selectedOptions[0]?.dataset.category);
}

faultForm.addEventListener('change', updateChoices);
updateChoices();
