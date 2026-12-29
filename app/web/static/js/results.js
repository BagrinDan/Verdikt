const LABEL = { high: "high confidence", medium: "medium confidence", low: "low confidence" };
const ICON = { real: "✖", unknown: "?", false_positive: "✔" };
const SOURCE = { codeql: "CodeQL", cwe: "CWE", owasp: "OWASP" };
const STATUS = { real: "real", unknown: "undetermined", false_positive: "false positive" };
const $ = id => document.getElementById(id);

let findings = [];
let scanId = null;

function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
}

function rowOf(f) {
    const r = el("div", "row " + f.verdict);
    r.dataset.id = f.id;
    const info = el("div", "info");
    info.append(el("div", "title", f.rule), el("div", "where", f.file));
    r.append(el("div", "icon", ICON[f.verdict]), info,
             el("span", "conf", f.confidence ? LABEL[f.confidence] : ""),
             el("span", "status", STATUS[f.verdict]));
    if (f.verdict === "false_positive") r.append(el("div", "reason", f.why || ""));
    r.onclick = () => openDrawer(f.id);
    return r;
}

// Чанк, который получил Advisor. Номер совпадает с [n] в его промпте
function refOf(c, i) {
    const doc = c.doc_id.split("/").pop().replaceAll("_", " ");
    const prefix = `${c.doc_id} / ${c.title}\n`;         // эта строка повторяет заголовок
    const text = c.text.startsWith(prefix) ? c.text.slice(prefix.length) : c.text;

    const r = el("div", "ref"), title = el("div", "ref-title");
    title.append(el("span", "conf", SOURCE[c.source] || c.source), `[${i + 1}] ${doc} · ${c.title}`);
    title.title = c.doc_id;
    r.append(title, el("pre", "", text));
    return r;
}

function render() {
    const q = $("search").value.toLowerCase(), flt = $("filter").value;
    const main = findings.filter(f => f.verdict !== "false_positive" &&
        (flt === "all" || f.verdict === flt) && (f.file + f.rule).toLowerCase().includes(q));
    const fps = findings.filter(f => f.verdict === "false_positive");

    $("n-total").textContent = findings.length;
    $("n-real").textContent = findings.filter(f => f.verdict === "real").length;
    $("n-unknown").textContent = findings.filter(f => f.verdict === "unknown").length;
    $("n-fp").textContent = fps.length;

    $("findings").replaceChildren(...main.map(rowOf));
    $("fp-findings").replaceChildren(...fps.map(rowOf));
    $("fp-summary").textContent = `Probably false positives (${fps.length}): kept for review, not deleted`;
}

async function openDrawer(id) {
    const row = findings.find(x => x.id === id), fp = row.verdict === "false_positive";
    document.querySelectorAll(".row").forEach(r => r.classList.toggle("sel", r.dataset.id === id));
    let f;
    try {
        const r = await fetch(`/api/results/${encodeURIComponent(scanId)}/${encodeURIComponent(id)}`);
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        f = await r.json();
    } catch (e) {
        f = { ...row, advice: "", code: "Could not load details: " + e.message, stats: {} };
    }
    $("d-rule").textContent = f.rule;
    $("d-file").textContent = f.file;
    $("d-cwe").textContent = f.cwe || "";
    $("d-why").textContent = f.why || "";
    $("d-advice").textContent = f.advice || "";
    const chunks = f.chunks || [];
    $("d-refs-title").textContent = `References (${chunks.length})`;
    $("d-refs").replaceChildren(...chunks.map(refOf));
    $("d-refs").closest("details").hidden = !chunks.length;      // RAG не работал или старый скан
    $("d-code").textContent = f.code || "";
    $("d-salieri").textContent = f.stats.detector || "";
    $("d-amadeus").textContent = f.stats.advisor || "";
    // у ложных срабатываний нет совета: прячем совет, пометку и блок Amadeus
    $("d-advice").closest("details").hidden = fp;
    $("d-amadeus").closest("details").hidden = fp;
    document.querySelector(".note").hidden = fp;
    $("drawer").hidden = false;
    $("layout").classList.add("open");
}

function closeDrawer() {
    $("drawer").hidden = true;
    $("layout").classList.remove("open");
    document.querySelectorAll(".row.sel").forEach(r => r.classList.remove("sel"));
}

async function load() {
    const params = new URLSearchParams(location.search);
    scanId = params.get("scan_id");
    if (!scanId) {
        // ссылка Results в шапке без параметра: берём последний скан и делаем адрес полным
        scanId = localStorage.getItem("last_scan_id");
        if (!scanId) return [];
        history.replaceState(null, "", `/results?scan_id=${encodeURIComponent(scanId)}`);
    }
    const r = await fetch(`/api/results/${encodeURIComponent(scanId)}`);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
}

(async function init() {
    try {
        findings = await load();
    } catch (e) {
        $("empty").textContent = "Could not load results: " + e.message;
        return;
    }
    if (!findings.length) return;                 // остаётся пустое состояние
    $("empty").hidden = true;
    $("layout").hidden = false;
    $("search").oninput = render;
    $("filter").onchange = render;
    $("drawer-close").onclick = closeDrawer;
    render();
})();