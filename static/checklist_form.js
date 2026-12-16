import { apiFetch } from './api.js';

export function iniciarFormularioChecklist({ itens = [], niveis = [], urlSalvar }) {
    let items = itens.map(item => ({ id: String(item.id), question: item.question }));
    let severityLevels = niveis.map(level => ({ id: String(level.id), name: level.nome, time: level.tempo }));
    let ultimoId = 0;
    // Date.now() repetia o id quando dois itens eram criados no mesmo milissegundo
    const novoId = () => `novo-${++ultimoId}`;

    const itemsContainer = document.getElementById('items-container');
    const emptyState = document.getElementById('empty-state');
    const severityNameInput = document.getElementById('severity-name-input');
    const severityTimeInput = document.getElementById('severity-time-input');
    const severityContainer = document.getElementById('severity-levels-container');

    document.getElementById('add-item-button').addEventListener('click', addItem);
    itemsContainer.addEventListener('change', handleItemUpdate);
    itemsContainer.addEventListener('click', handleItemClick);
    document.getElementById('add-severity-button').addEventListener('click', addSeverityLevel);
    severityContainer.addEventListener('click', handleSeverityClick);
    document.getElementById('back-button').addEventListener('click', handleBackButton);
    document.getElementById('save-checklist-button').addEventListener('click', submitChecklist);

    function addItem() {
        const newId = novoId();
        items.push({ id: newId, question: '' });
        renderItems();
        requestAnimationFrame(() => {
            itemsContainer.querySelector(`[data-id="${newId}"] textarea`).focus();
        });
    }

    function removeItem(id) {
        items = items.filter(item => item.id !== id);
        renderItems();
    }

    function handleItemUpdate(e) {
        const target = e.target.closest('.item-input');
        if (!target) return;
        const item = items.find(item => item.id === target.closest('.item-card').dataset.id);
        if (item) item[target.dataset.field] = target.value;
    }

    function handleItemClick(e) {
        const deleteButton = e.target.closest('.delete-item-button');
        if (deleteButton) removeItem(deleteButton.closest('.item-card').dataset.id);
    }

    function addSeverityLevel() {
        const name = severityNameInput.value.trim();
        const time = parseInt(severityTimeInput.value, 10);
        if (name && time > 0) {
            severityLevels.push({ id: novoId(), name, time });
            severityNameInput.value = '';
            severityTimeInput.value = '';
            severityNameInput.focus();
            renderSeverityLevels();
        }
    }

    function handleSeverityClick(e) {
        const deleteButton = e.target.closest('.delete-severity-button');
        if (!deleteButton) return;
        const id = deleteButton.closest('.list-item').dataset.id;
        severityLevels = severityLevels.filter(level => level.id !== id);
        renderSeverityLevels();
    }

    function renderItems() {
        itemsContainer.innerHTML = '';
        if (items.length === 0) {
            itemsContainer.appendChild(emptyState);
            emptyState.style.display = 'block';
        } else {
            emptyState.style.display = 'none';
            items.forEach((item, index) => itemsContainer.appendChild(createItemElement(item, index)));
        }
        document.getElementById('summary-total-items').textContent = items.length;
    }

    function renderSeverityLevels() {
        severityContainer.innerHTML = '';
        severityLevels.forEach(level => severityContainer.appendChild(createSeverityElement(level)));
    }

    function createItemElement(item, index) {
        const div = document.createElement('div');
        div.className = 'item-card';
        div.dataset.id = item.id;
        div.innerHTML = `
            <div class="item-card-header">
                <span class="item-title">Item ${index + 1}</span>
                <button class="button button-danger-ghost delete-item-button">
                    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
            </div>
            <div class="form-group item-question-group">
                <label>Pergunta/Critério</label>
                <textarea class="textarea-field item-input" data-field="question" placeholder="Ex: O sistema exibe mensagem de erro adequada..." rows="2"></textarea>
            </div>`;
        div.querySelector('textarea').value = item.question;
        return div;
    }

    function createSeverityElement(level) {
        const div = document.createElement('div');
        div.className = 'list-item';
        div.dataset.id = level.id;
        div.innerHTML = `
            <div>
                <span class="level-name"></span>
                <span class="time">(${level.time} ${level.time > 1 ? 'dias' : 'dia'})</span>
            </div>
            <button class="button button-danger-ghost delete-severity-button">
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
            </button>`;
        div.querySelector('.level-name').textContent = level.name;
        return div;
    }

    function handleBackButton(e) {
        e.preventDefault();
        Swal.fire({
            title: "Sair sem salvar?", text: "As alterações não salvas serão perdidas.", icon: "warning",
            showCancelButton: true, confirmButtonColor: "#d33", cancelButtonColor: "#3085d6",
            confirmButtonText: "Sim, sair", cancelButtonText: "Cancelar"
        }).then(result => { if (result.isConfirmed) window.location.href = '/'; });
    }

    async function submitChecklist() {
        const name = document.getElementById('checklist-name').value.trim();
        const description = document.getElementById('checklist-description').value.trim();
        const category = document.getElementById('checklist-category').value;

        if (!name) return Swal.fire('Erro', 'O nome do checklist é obrigatório.', 'error');
        if (items.length === 0) return Swal.fire('Erro', 'Adicione pelo menos um item ao checklist.', 'error');
        if (severityLevels.length === 0) return Swal.fire('Erro', 'Adicione pelo menos um nível de gravidade.', 'error');

        const data = await apiFetch(urlSalvar, {
            method: 'POST',
            body: JSON.stringify({ name, description, category, items, severityLevels })
        });

        if (data.bool) {
            Swal.fire('Sucesso!', data.message, 'success').then(() => { window.location.href = '/'; });
        } else {
            Swal.fire('Erro', data.message || 'Ocorreu um erro ao salvar.', 'error');
        }
    }

    renderItems();
    renderSeverityLevels();
}
