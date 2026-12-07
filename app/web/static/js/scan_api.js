console.log('SCAN SCRIPT LOADED');


function showMessage(message, type) {
    if (typeof message === 'object') {
        message = JSON.stringify(message);
    }

    const block = document.getElementById('status-alert');
    if (!block) return;

    block.innerText = message;
    block.classList.remove('error', 'success');
    block.classList.add(type.startsWith('error') ? 'error' : 'success');   
    block.style.display = 'block';
}

async function readErrorMessage(response) {
    const fallback = `Server error (${response.status})`;

    try {
        const { detail } = await response.json();

        if (typeof detail === "string") return detail;

        if (Array.isArray(detail)) {
            return detail
                .map(item => item.msg.replace("Value error, ", ""))
                .join("; ");
        }
    } catch {
        // тело ответа не JSON: покажем общий текст ниже
    }

    return fallback;
}

function markStepWorking(stepName) {
    const stepEl = document.querySelector(`.step[data-step="${stepName}"]`);
    if (stepEl) {
        stepEl.classList.remove('error'); 
        stepEl.classList.add('active');
    }
}

function markStepError(stepName) {
    const stepEl = document.querySelector(`.step[data-step="${stepName}"]`);
    if (stepEl) {
        stepEl.classList.remove('active');
        stepEl.classList.add('error');
    }
}

function markStepCompleted(stepName) {
    const stepEl = document.querySelector(`.step[data-step="${stepName}"]`);
    if (stepEl) {
        stepEl.classList.remove('active'); 
        stepEl.classList.add('completed');  
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const analyzeForm = document.getElementById('analyzeForm');
    if (!analyzeForm) return;

    analyzeForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // Инитим поля HTML в скрипт чтобы использовать их по назначения
        const errorAlert = document.getElementById('error-alert');
        const successAlert = document.getElementById('success-alert');

        if (errorAlert) {
            errorAlert.style.display = 'none';
            errorAlert.innerText = '';
        }
        if (successAlert) {
            successAlert.style.display = 'none';
            successAlert.innerText = '';
        }
        
        // Показываем прогресс через степпер (гиги за шаги)
        document.querySelectorAll('.step').forEach(el => {
            el.classList.remove('completed', 'active');
        });
        
        try {
            // Собираем тело реквеста
            const payload = {
                repo_url: document.getElementById('repo_url').value,
                branch: document.getElementById('branch_name').value || "main",
                language: document.getElementById('language').value
            };
            
            // Ловим ответку от бэкенда
            const response = await fetch('/static_analyze/scaning', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            
            // Если не ок то выводим ошибку 
            if (!response.ok) {
                showMessage(await readErrorMessage(response), "error-alert");
                return;
            }

            // === ЧТЕНИЕ ПОТОКА (STREAMING) ===
            const reader = response.body.getReader();
            const decoder = new TextDecoder('utf-8');
            let buffer = ''; 

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                let lines = buffer.split('\n');
                
                buffer = lines.pop(); 

                for (let line of lines) {
                    if (line.trim() === '') continue; 
                    
                    try {
                        const data = JSON.parse(line);
                        console.log("Получено событие с сервера:", data);
                        
                        if (data.status === "error") {
                            if (data.step) {
                                markStepError(data.step); 
                            }
                            showMessage(data.message, "error-alert");
                            return; 
                        }

                        if (data.step) {
                            if (data.status === "active") {
                                markStepWorking(data.step);
                            } else if (data.status === "completed") {
                                markStepCompleted(data.step);
                            } 
                        }

                        if (data.message) {
                            showMessage(data.message, "success-alert");     // показываем сообщение любого события
                        }

                        // Финальное событие несёт scan_id: запоминаем, Results в шапке откроет этот скан
                        if (data.scan_id) {
                            localStorage.setItem("last_scan_id", data.scan_id);
                        }

                    } catch (parseErr) {
                        console.error("Ошибка парсинга JSON:", line, parseErr);
                    }
                }
            }
        } catch (err) {
            console.error('Network Error:', err);
            showMessage('Network error or server is unreachable.', "error-alert");
        }
    });
});