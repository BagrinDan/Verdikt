// Окно настроек: GET /api/models и /api/settings при открытии, PUT /api/settings по Save.
(() => {
    const dlg = document.getElementById("settings-dialog");
    const msg = document.getElementById("settings-msg");
    const saveButton = document.getElementById("settings-save");
    const presetSelect = document.getElementById("set-preset");
    const detectorSelect = document.getElementById("set-detector");
    const advisorSelect = document.getElementById("set-advisor");
    const ragCheckbox = document.getElementById("set-rag");
    const ragMsg = document.getElementById("set-rag-msg");

    function fillSelect(select, names, current) {
        select.textContent = "";
        for (const name of names) {
            const option = document.createElement("option");
            option.value = name;
            option.textContent = name;          // только текст, не HTML
            select.append(option);
        }
        if (names.includes(current)) select.value = current;
    }

    // База RAG негодная: галочка снята и неактивна, рядом причина. error = null, если база годная
    function showRag(useRag, error) {
        ragCheckbox.checked = useRag && !error;
        ragCheckbox.disabled = Boolean(error);
        ragMsg.textContent = error ? "RAG is not available: " + error : "";
        ragMsg.hidden = !error;
    }

    // Не удалось спросить - галочку не блокируем: при сохранении базу всё равно проверит сервер
    async function fetchRagError() {
        try {
            const res = await fetch("/rag/status");
            return res.ok ? (await res.json()).base_error : null;
        } catch (e) {
            return null;
        }
    }

    async function openSettings() {
        msg.textContent = "Loading...";
        saveButton.disabled = true;             // пока данные не загружены, сохранять нечего
        fillSelect(detectorSelect, [], "");
        fillSelect(advisorSelect, [], "");
        dlg.showModal();

        try {
            const [modelsRes, profileRes, ragError] = await Promise.all([
                fetch("/api/models"), fetch("/api/settings"), fetchRagError(),
            ]);
            if (!modelsRes.ok || !profileRes.ok) throw new Error("server error");

            const names = (await modelsRes.json()).map(m => m.name).filter(n => !n.includes("embed"));
            const profile = await profileRes.json();

            presetSelect.value = profile.preset;
            showRag(profile.use_rag, ragError);
            fillSelect(detectorSelect, names, profile.detector_model);
            fillSelect(advisorSelect, names, profile.advisor_model);

            const missing = [profile.detector_model, profile.advisor_model].filter(n => !names.includes(n));
            msg.textContent = missing.length ? "Not installed in Ollama: " + missing.join(", ") : "";
            saveButton.disabled = names.length === 0;
        } catch (e) {
            msg.textContent = "Cannot load settings. Is Ollama running?";
        }
    }

    async function saveSettings() {
        const body = {
            preset: presetSelect.value,
            detector_model: detectorSelect.value,
            advisor_model: advisorSelect.value,
            use_rag: ragCheckbox.checked,
        };
        saveButton.disabled = true;
        try {
            const res = await fetch("/api/settings", {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });
            if (res.ok) {
                dlg.close();
                window.loadRagStatus?.();       // метка RAG есть только на странице Scan
                return;
            }
            const error = await res.json().catch(() => ({}));
            msg.textContent = typeof error.detail === "string" ? error.detail : "Cannot save settings";
        } catch (e) {
            msg.textContent = "Server is not reachable";
        } finally {
            saveButton.disabled = false;
        }
    }

    document.getElementById("settings-open").addEventListener("click", openSettings);
    document.getElementById("settings-cancel").addEventListener("click", () => dlg.close());
    saveButton.addEventListener("click", saveSettings);
    // клик по затемнённому фону; щелчки по отступам внутри окна его не закрывают
    dlg.addEventListener("mousedown", e => {
        if (e.target !== dlg) return;
        const r = dlg.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dlg.close();
    });
})();
