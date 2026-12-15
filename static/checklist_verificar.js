import { apiFetch } from "./api.js";

document.addEventListener('DOMContentLoaded', () => {
    const questionsContainer = document.getElementById('questions-container');
    const finishButton = document.getElementById('finish-verification-button');
    const checklistId = document.getElementById('checklist-id').value;

    questionsContainer.addEventListener('change', (e) => {
        if (e.target.classList.contains('answer-select')) {
            const questionCard = e.target.closest('.question-card');
            const severitySelect = questionCard.querySelector('.severity-select');

            if (e.target.value === 'Não') {
                severitySelect.style.display = 'block';
            } else {
                severitySelect.style.display = 'none';
                severitySelect.value = '';
            }
            
            updateApprovalPercentage();
        }
    });

    finishButton.addEventListener('click', submitVerification);

    function updateApprovalPercentage() {
        const allAnswers = document.querySelectorAll('.answer-select');
        let simCount = 0;
        let naoCount = 0;

        allAnswers.forEach(select => {
            if (select.value === 'Sim') {
                simCount++;
            } else if (select.value === 'Não') {
                naoCount++;
            }
        });
        
        const totalConsidered = simCount + naoCount;
        let percentage = 100.0;

        if (totalConsidered > 0) {
            percentage = (simCount / totalConsidered) * 100;
        }

        document.getElementById('approval-percentage').textContent = `${percentage.toFixed(1)}%`;
    }

    async function submitVerification() {
        const allQuestionCards = document.querySelectorAll('.question-card');
        const responses = [];
        let allAnswered = true;

        allQuestionCards.forEach(card => {
            const itemId = card.dataset.itemId;
            const answerSelect = card.querySelector('.answer-select');
            const severitySelect = card.querySelector('.severity-select');
            const answer = answerSelect.value;
            const severityId = severitySelect.value;
            
            if (!answer) {
                allAnswered = false;
            }

            if (answer === 'Não' && !severityId) {
                allAnswered = false;
            }
            
            responses.push({
                itemId: parseInt(itemId),
                answer: answer,
                severityId: severityId ? parseInt(severityId) : null
            });
        });

        if (!allAnswered) {
            Swal.fire('Atenção', 'Por favor, responda a todas as perguntas. Se a resposta for "Não", selecione uma gravidade.', 'warning');
            return;
        }

        const data = await apiFetch(
            `/verificar/${checklistId}`, 
            {
                method: 'POST',
                body: JSON.stringify(responses)
            }
        )
        if (data.bool) {
            Swal.fire('Sucesso!', data.message, 'success').then(() => {
                window.location.href = '/'; 
            });
        } else {
            Swal.fire('Erro', data.message || 'Não foi possível salvar as respostas.', 'error');
        }


    }

    updateApprovalPercentage();
});