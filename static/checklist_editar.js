import { apiFetch } from './api.js';
import { iniciarFormularioChecklist } from './checklist_form.js';

const { id, itens, niveis } = JSON.parse(document.getElementById('dados-checklist').textContent);

iniciarFormularioChecklist({ itens, niveis, urlSalvar: `/editar/${id}` });

document.getElementById('delete-checklist-button').addEventListener('click', () => {
    Swal.fire({
        title: 'Você tem certeza?',
        text: 'Esta ação é irreversível! O checklist e o histórico de verificações dele serão excluídos.',
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#d33',
        cancelButtonColor: '#3085d6',
        confirmButtonText: 'Sim, excluir!',
        cancelButtonText: 'Cancelar'
    }).then(async (result) => {
        if (!result.isConfirmed) return;
        const data = await apiFetch(`/checklist/delete/${id}`, { method: 'DELETE' });
        if (data.bool) {
            Swal.fire('Excluído!', data.message, 'success').then(() => { window.location.href = '/'; });
        } else {
            Swal.fire('Erro!', data.message, 'error');
        }
    });
});
