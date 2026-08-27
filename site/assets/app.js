const fallback = {
  status: "passed",
  run: { id: "local-preview", url: "#", commit: "sample", generated_at: "Local preview" },
  coverage: 82.4,
  gate: "PASSED",
  findings: { total: 3, critical: 0, high: 1, medium: 1, low: 1 },
  pipeline: [
    { number: "01", name: "Build", description: "Compile & package", status: "passed", icon: "▣" },
    { number: "02", name: "Tests", description: "Unit & coverage", status: "passed", icon: "✓" },
    { number: "03", name: "Security", description: "SAST · SCA · IaC", status: "passed", icon: "◉" },
    { number: "04", name: "DAST", description: "OWASP ZAP", status: "passed", icon: "⌁" },
    { number: "05", name: "Deploy", description: "Image & Pages", status: "passed", icon: "↥" },
    { number: "06", name: "Release", description: "Merge gate", status: "passed", icon: "◆" }
  ],
  tools: [
    { id: "sonar", name: "SonarQube", scope: "Source quality", status: "passed", findings: { critical: 0, high: 0, medium: 1, low: 0 }, report: "reports/sonarqube.html" },
    { id: "snyk", name: "Snyk", scope: "Dependencies & code", status: "passed", findings: { critical: 0, high: 1, medium: 0, low: 0 }, report: "reports/snyk.html" },
    { id: "trivy", name: "Trivy", scope: "Filesystem & image", status: "passed", findings: { critical: 0, high: 0, medium: 0, low: 1 }, report: "reports/trivy.html" },
    { id: "zap", name: "OWASP ZAP", scope: "Runtime exposure", status: "passed", findings: { critical: 0, high: 0, medium: 0, low: 0 }, report: "reports/zap.html" }
  ],
  artifact_url: "#"
};

const $ = (id) => document.getElementById(id);
const esc = (value) => String(value ?? "").replace(/[&<>\"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c]));
const statusLabel = (value) => value === "passed" ? "Passed" : value === "warning" ? "Review" : value === "failed" ? "Failed" : "Skipped";
const statusClass = (value) => value === "passed" ? "" : value === "warning" ? "warn" : value === "failed" ? "fail" : "warn";

function render(data) {
  const findings = data.findings || {};
  $("metric-health").textContent = data.status === "passed" ? "100%" : "Review";
  $("metric-findings").textContent = findings.total ?? 0;
  $("metric-critical").textContent = `${(findings.critical || 0) + (findings.high || 0)} high / critical`;
  $("metric-coverage").textContent = `${Number(data.coverage || 0).toFixed(1)}%`;
  $("metric-gate").textContent = data.gate || "—";
  $("run-status").textContent = `${statusLabel(data.status)} · run ${data.run?.id || "—"}`;
  $("run-link").href = data.run?.url || "#";
  $("github-link").href = data.repository_url || "https://github.com";
  $("artifact-link").href = data.artifact_url || "#";
  $("commit-label").textContent = `Commit ${data.run?.commit || "—"}`;
  $("generated-label").textContent = `Generated ${data.run?.generated_at || "—"}`;
  $("footer-revision").textContent = data.run?.commit || "local preview";
  $("security-summary").textContent = `${findings.total ?? 0} findings · ${findings.critical || 0} critical`;

  $("pipeline-list").innerHTML = (data.pipeline || []).map((stage) => `
    <article class="pipeline-step">
      <span class="step-status ${statusClass(stage.status)}"></span>
      <div class="pipeline-index">${esc(stage.number)}</div>
      <div class="pipeline-icon">${esc(stage.icon || "•")}</div>
      <h3>${esc(stage.name)}</h3><p>${esc(stage.description)}</p>
    </article>`).join("");

  $("security-grid").innerHTML = (data.tools || []).map((tool) => {
    const f = tool.findings || {};
    return `<article class="security-card">
      <div class="security-card-top"><span class="tool-logo ${esc(tool.id)}">${esc(tool.name.slice(0, 3).toUpperCase())}</span><span class="tool-status ${statusClass(tool.status)}">${statusLabel(tool.status)}</span></div>
      <h3>${esc(tool.name)}</h3><p>${esc(tool.scope)}</p>
      <div class="severity-row"><span class="severity critical">C ${f.critical || 0}</span><span class="severity high">H ${f.high || 0}</span><span class="severity medium">M ${f.medium || 0}</span><span class="severity low">L ${f.low || 0}</span></div>
    </article>`;
  }).join("");

  $("evidence-body").innerHTML = (data.tools || []).map((tool) => {
    const f = tool.findings || {};
    const total = (f.critical || 0) + (f.high || 0) + (f.medium || 0) + (f.low || 0);
    return `<tr><td><span class="evidence-tool"><span class="mini-logo ${esc(tool.id)}">${esc(tool.name.slice(0, 3).toUpperCase())}</span>${esc(tool.name)}</span></td>
      <td>${esc(tool.scope)}</td><td><span class="result-pill ${statusClass(tool.status)}"><i></i>${statusLabel(tool.status)}</span></td><td>${total}</td>
      <td><span class="table-links"><a href="${esc(tool.report || "#")}" target="_blank" rel="noreferrer">HTML ↗</a></span></td></tr>`;
  }).join("");
}

fetch("data/summary.json", { cache: "no-store" }).then((response) => {
  if (!response.ok) throw new Error("summary unavailable");
  return response.json();
}).then(render).catch(() => render(fallback));
