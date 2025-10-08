export async function apiFetch(url, options = {}) {
    const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

    const defaultHeaders = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrfToken
    };

    const config = {
        ...options,
        headers: {
            ...defaultHeaders,
            ...options.headers,
        },
    };

    try {
        const response = await fetch(url, config);
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ message: 'Erro desconhecido.' }));
            throw new Error(errorData.message || `Erro ${response.status}`);
        }
        
   
        if (response.status === 204) { 
            return { bool: true, message: 'Operação realizada com sucesso.' };
        }

        return await response.json();

    } catch (error) {
        console.error('API Fetch Error:', error);
        return { bool: false, message: error.message || 'Não foi possível comunicar com o servidor.' };
    }
}