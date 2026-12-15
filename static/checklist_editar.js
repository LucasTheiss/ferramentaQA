import { apiFetch } from './api.js'

document.addEventListener('DOMContentLoaded', () => {
    let items = initialItems.map(item => ({ id: item.id.toString(), question: item.question }));
    let severityLevels = initialLevels.map(level => ({ id: level.id.toString(), name: level.nome, time: level.tempo }));

    const addItemButton = document.getElementById('add-item-button');
    const itemsContainer = document.getElementById('items-container');
    const emptyState = document.getElementById('empty-state');
    const addSeverityButton = document.getElementById('add-severity-button');
    const severityNameInput = document.getElementById('severity-name-input');
    const severityTimeInput = document.getElementById('severity-time-input');
    const severityContainer = document.getElementById('severity-levels-container');
    const backButton = document.getElementById('back-button');
    const saveChecklistButton = document.getElementById('save-checklist-button');
    const checklistId = document.getElementById('checklist-id').value;
    
    const deleteChecklistButton = document.getElementById('delete-checklist-button');


    addItemButton.addEventListener('click', addItem);
    itemsContainer.addEventListener('change', handleItemUpdate);
    itemsContainer.addEventListener('click', handleItemClick);
    addSeverityButton.addEventListener('click', addSeverityLevel);
    severityContainer.addEventListener('click', handleSeverityClick);
    backButton.addEventListener('click', handleBackButton);
    saveChecklistButton.addEventListener('click', submitChecklist);
    
    deleteChecklistButton.addEventListener('click', handleDeleteChecklist);


    function addItem() {
        const newId = Date.now().toString()
        items.push({ id: newId, question: '' });
        renderItems();
        requestAnimationFrame(() => {
            document.querySelector(`[data-id="${newId}"]`).querySelector('textarea').focus()
        })    
    }
    
    function removeItem(id) {
        items = items.filter(item => item.id.toString() !== id.toString());
        renderItems();
    }

    function updateItem(id, field, value) {
        const itemIndex = items.findIndex(item => item.id.toString() === id.toString());
        if (itemIndex > -1) items[itemIndex][field] = value;
    }

    function handleItemUpdate(e) {
        const target = e.target.closest('.item-input');
        if (target) updateItem(target.closest('.item-card').dataset.id, target.dataset.field, target.value);
    }

    function handleItemClick(e) {
        const deleteButton = e.target.closest('.delete-item-button');
        if (deleteButton) removeItem(deleteButton.closest('.item-card').dataset.id);
    }

    function addSeverityLevel() {
        const name = severityNameInput.value.trim();
        const time = parseInt(severityTimeInput.value, 10);
        if (name && time > 0) {
            severityLevels.push({ id: Date.now().toString(), name, time });
            severityNameInput.value = ''; severityTimeInput.value = '';
            severityNameInput.focus();
            renderSeverityLevels();
        }
    }

    function removeSeverityLevel(id) {
        severityLevels = severityLevels.filter(level => level.id.toString() !== id.toString());
        renderSeverityLevels();
    }

    function handleSeverityClick(e) {
        const deleteButton = e.target.closest('.delete-severity-button');
        if (deleteButton) removeSeverityLevel(deleteButton.closest('.list-item').dataset.id);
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
        updateSummary();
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
                <textarea class="textarea-field item-input" data-field="question" placeholder="Escreva a pergunta..." rows="2"></textarea>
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
    
    function updateSummary() {
        document.getElementById('summary-total-items').textContent = items.length;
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

        const checklistData = { name, description, category, items, severityLevels };

        const data = await apiFetch(`/editar/${checklistId}`, {
            method: 'POST',
            body: JSON.stringify(checklistData)
        });

        if (data.bool){
            Swal.fire('Sucesso!', data.message, 'success').then(() => { window.location.href = '/'; });
        } else {
            Swal.fire('Erro', data.message, 'error');
        }

    }

    function handleDeleteChecklist() {
        Swal.fire({
            title: 'Você tem certeza?',
            text: "Esta ação é irreversível! Todos os dados do checklist serão perdidos.",
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#d33',
            cancelButtonColor: '#3085d6',
            confirmButtonText: 'Sim, excluir!',
            cancelButtonText: 'Cancelar'
        }).then(async (result) => {
            if (result.isConfirmed) {
                const data = await apiFetch(`/checklist/delete/${checklistId}`, { method: 'DELETE' })
                if (data.bool){
                    Swal.fire(
                        'Excluído!',
                        data.message,
                        'success'
                        ).then(() => {
                            window.location.href = '/'
                        });
                } else {
                    Swal.fire(
                        'Erro!',
                        data.message,
                        'error'
                    )
                }
            }
        })
    }

    renderItems();
    renderSeverityLevels();
});