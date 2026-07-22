"use strict";

const state = {
  projects: [],
  current: null,
  dirty: false,
  activeTab: "overview",
  analysis: null,
  simulation: null,
  testRun: null,
  exportPreview: null,
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const elements = {
  sidebar: $("#sidebar"),
  sidebarToggle: $("#sidebar-toggle"),
  projectList: $("#project-list"),
  welcome: $("#welcome"),
  projectWorkspace: $("#project-workspace"),
  saveButton: $("#save-project"),
  saveStatus: $("#save-status"),
  projectDialog: $("#project-dialog"),
  inputDialog: $("#input-dialog"),
  ruleDialog: $("#rule-dialog"),
  confirmDialog: $("#confirm-dialog"),
  toastRegion: $("#toast-region"),
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function deepClone(value) {
  return JSON.parse(JSON.stringify(value));
}

function slugify(value) {
  return String(value || "field")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, "_")
    .replace(/^_+|_+$/g, "") || "field";
}

function formatDate(value) {
  try {
    return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(new Date(value));
  } catch {
    return "Unknown";
  }
}

function valueDisplay(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  if (typeof value === "boolean") return value ? "true" : "false";
  return String(value);
}

function toast(title, message = "", type = "info") {
  const node = document.createElement("div");
  node.className = `toast ${type}`;
  node.innerHTML = `<strong>${escapeHtml(title)}</strong>${message ? `<span>${escapeHtml(message)}</span>` : ""}`;
  elements.toastRegion.append(node);
  window.setTimeout(() => node.remove(), 4200);
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (options.method && options.method !== "GET") headers.set("X-RuleForge-Request", "1");
  const response = await fetch(path, { ...options, headers });
  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch { /* response was not JSON */ }
    throw new Error(message);
  }
  if (response.status === 204) return null;
  const contentType = response.headers.get("content-type") || "";
  return contentType.includes("application/json") ? response.json() : response.text();
}

function setDirty(dirty = true) {
  state.dirty = dirty;
  elements.saveButton.disabled = !state.current || !dirty;
  elements.saveStatus.textContent = dirty ? "Unsaved changes" : "Saved";
}

async function loadProjects(selectId = null) {
  try {
    state.projects = await api("/api/projects");
    renderProjectList();
    if (selectId) {
      await selectProject(selectId);
    } else if (state.current) {
      const fresh = state.projects.find(project => project.id === state.current.id);
      if (fresh) state.current = fresh;
    }
  } catch (error) {
    toast("Could not load projects", error.message, "error");
  }
}

function renderProjectList() {
  if (!state.projects.length) {
    elements.projectList.innerHTML = `<div class="empty-state"><div><span class="empty-icon" aria-hidden="true">＋</span><p>No projects yet.</p></div></div>`;
    return;
  }
  elements.projectList.innerHTML = state.projects.map(project => `
    <button class="project-item ${state.current?.id === project.id ? "active" : ""}" type="button" data-project-id="${escapeHtml(project.id)}">
      <span><strong>${escapeHtml(project.name)}</strong><small>Updated ${escapeHtml(formatDate(project.updated_at))}</small></span>
      <span class="project-count" aria-label="${project.rules.length} rules">${project.rules.length}</span>
    </button>
  `).join("");
}

async function selectProject(projectId) {
  if (state.dirty) {
    try {
      await saveProject(false);
    } catch {
      const proceed = await confirmAction("Discard unsaved changes?", "The current project could not be saved. Continue and discard those changes?", "Discard");
      if (!proceed) return;
    }
  }
  try {
    state.current = await api(`/api/projects/${projectId}`);
    state.analysis = null;
    state.simulation = null;
    state.testRun = null;
    state.exportPreview = null;
    state.activeTab = "overview";
    setDirty(false);
    renderProjectList();
    renderWorkspace();
    elements.sidebar.classList.remove("open");
    elements.sidebarToggle.setAttribute("aria-expanded", "false");
  } catch (error) {
    toast("Could not open project", error.message, "error");
  }
}

function renderWorkspace() {
  if (!state.current) {
    elements.welcome.classList.remove("hidden");
    elements.projectWorkspace.classList.add("hidden");
    elements.saveButton.disabled = true;
    return;
  }
  elements.welcome.classList.add("hidden");
  elements.projectWorkspace.classList.remove("hidden");
  $("#project-title").textContent = state.current.name;
  $("#project-description").textContent = state.current.description || "No description provided.";
  $("#project-version").textContent = `v${state.current.version}`;
  switchTab(state.activeTab, false);
}

function switchTab(tabName, focus = true) {
  state.activeTab = tabName;
  $$('[role="tab"]').forEach(tab => {
    const selected = tab.dataset.tab === tabName;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
  });
  $$('[role="tabpanel"]').forEach(panel => panel.classList.toggle("hidden", panel.dataset.panel !== tabName));
  renderActivePanel();
  if (focus) $(`[data-tab="${tabName}"]`)?.focus();
}

function renderActivePanel() {
  if (!state.current) return;
  const renderers = {
    overview: renderOverview,
    inputs: renderInputs,
    rules: renderRules,
    analysis: renderAnalysis,
    simulator: renderSimulator,
    tests: renderTests,
    export: renderExport,
  };
  renderers[state.activeTab]?.();
}

function renderOverview() {
  const panel = $("#panel-overview");
  const targets = new Set(state.current.rules.flatMap(rule => [...(rule.then || []), ...(rule.else || [])].map(action => action.target).filter(Boolean)));
  panel.innerHTML = `
    <div class="stat-grid">
      <article class="stat-card"><span>Typed inputs</span><strong>${state.current.inputs.length}</strong><small>Values accepted by the rule engine</small></article>
      <article class="stat-card"><span>Decision rules</span><strong>${state.current.rules.length}</strong><small>${state.current.rules.filter(rule => rule.enabled !== false).length} currently enabled</small></article>
      <article class="stat-card"><span>Output fields</span><strong>${targets.size}</strong><small>Values produced by actions</small></article>
      <article class="stat-card"><span>Test cases</span><strong>${state.current.tests.length}</strong><small>Generated and regression scenarios</small></article>
    </div>
    <div class="panel-grid two" style="margin-top:16px">
      <article class="card">
        <div class="card-header"><div><h2>Project details</h2><p>Keep the problem and decision scope clear.</p></div></div>
        <div class="card-body form-grid">
          <label>Project name<input id="overview-name" maxlength="120" value="${escapeHtml(state.current.name)}"></label>
          <label>Description<textarea id="overview-description" rows="4" maxlength="2000">${escapeHtml(state.current.description)}</textarea></label>
        </div>
      </article>
      <article class="card">
        <div class="card-header"><div><h2>Build checklist</h2><p>A clear path from policy to tested code.</p></div></div>
        <div class="card-body">
          ${checklistItem(state.current.inputs.length > 0, "Define typed inputs", "Create the data your rules evaluate.", "inputs")}
          ${checklistItem(state.current.rules.length > 0, "Build decision rules", "Add conditions, actions, and priorities.", "rules")}
          ${checklistItem(Boolean(state.analysis), "Run static analysis", "Detect conflicts and unreachable logic.", "analysis")}
          ${checklistItem(state.current.tests.length > 0, "Generate test cases", "Cover boundaries and interacting inputs.", "tests")}
          ${checklistItem(false, "Export the engine", "Download portable code when the logic is ready.", "export")}
        </div>
      </article>
    </div>
    <article class="card" style="margin-top:16px">
      <div class="card-header"><div><h2>Architecture at a glance</h2><p>Every outcome is deterministic, inspectable, and reproducible.</p></div></div>
      <div class="card-body">
        <div class="rule-logic">
          <div class="logic-block"><strong>1 · Typed data</strong><ul><li>Validation and coercion</li><li>Required-field checks</li><li>Selection constraints</li></ul></div>
          <div class="logic-arrow" aria-hidden="true">→</div>
          <div class="logic-block"><strong>2 · Rule engine</strong><ul><li>Priority-ordered execution</li><li>Nested boolean conditions</li><li>Stateful actions and trace</li></ul></div>
        </div>
        <div class="rule-logic" style="margin-top:10px">
          <div class="logic-block"><strong>3 · Verification</strong><ul><li>Static analysis</li><li>Generated edge cases</li><li>Regression expectations</li></ul></div>
          <div class="logic-arrow" aria-hidden="true">→</div>
          <div class="logic-block"><strong>4 · Portable result</strong><ul><li>Standalone Python</li><li>Standalone JavaScript</li><li>Versioned JSON format</li></ul></div>
        </div>
      </div>
    </article>
  `;
  $("#overview-name").addEventListener("input", event => {
    state.current.name = event.target.value;
    $("#project-title").textContent = event.target.value || "Untitled project";
    setDirty();
  });
  $("#overview-description").addEventListener("input", event => {
    state.current.description = event.target.value;
    $("#project-description").textContent = event.target.value || "No description provided.";
    setDirty();
  });
  $$('[data-go-tab]', panel).forEach(button => button.addEventListener("click", () => switchTab(button.dataset.goTab)));
}

function checklistItem(done, title, description, tab) {
  return `<div class="trace-condition"><span><strong class="${done ? "pass" : ""}">${done ? "✓" : "○"} ${escapeHtml(title)}</strong><br><small>${escapeHtml(description)}</small></span><button class="button ghost small" type="button" data-go-tab="${tab}">Open</button></div>`;
}

function renderInputs() {
  const panel = $("#panel-inputs");
  panel.innerHTML = `
    <article class="card">
      <div class="card-header"><div><h2>Typed inputs</h2><p>Define the facts and values available to every rule.</p></div><button class="button primary" id="add-input-button" type="button">＋ Add input</button></div>
      <div class="card-body flush">
        ${state.current.inputs.length ? `
          <div class="data-table-wrap"><table class="data-table"><thead><tr><th>Field</th><th>Type</th><th>Default</th><th>Required</th><th><span class="sr-only">Actions</span></th></tr></thead><tbody>
            ${state.current.inputs.map((input, index) => `<tr>
              <td><strong>${escapeHtml(input.label || input.name)}</strong><br><small>${escapeHtml(input.name)}</small></td>
              <td><span class="type-chip">${escapeHtml(input.type)}</span></td>
              <td>${escapeHtml(valueDisplay(input.default))}${input.type === "select" ? `<br><small>${escapeHtml((input.options || []).join(", "))}</small>` : ""}</td>
              <td>${input.required ? "Yes" : "No"}</td>
              <td><div class="table-actions"><button class="button ghost small" type="button" data-edit-input="${index}">Edit</button><button class="button ghost small danger-text" type="button" data-delete-input="${index}">Delete</button></div></td>
            </tr>`).join("")}
          </tbody></table></div>` : `
          <div class="empty-state"><div><span class="empty-icon" aria-hidden="true">⌘</span><h2>No inputs yet</h2><p>Add the values your policy needs, such as an order total, account type, date, or approval status.</p><button class="button primary" id="empty-add-input" type="button">Add the first input</button></div></div>`}
      </div>
    </article>
  `;
  $("#add-input-button")?.addEventListener("click", () => openInputDialog());
  $("#empty-add-input")?.addEventListener("click", () => openInputDialog());
  $$('[data-edit-input]', panel).forEach(button => button.addEventListener("click", () => openInputDialog(Number(button.dataset.editInput))));
  $$('[data-delete-input]', panel).forEach(button => button.addEventListener("click", () => deleteInput(Number(button.dataset.deleteInput))));
}

function renderRules() {
  const panel = $("#panel-rules");
  const outputs = [...new Set(state.current.rules.flatMap(rule => [...(rule.then || []), ...(rule.else || [])].map(action => action.target).filter(Boolean)))];
  panel.innerHTML = `
    <div class="panel-grid">
      <article class="card">
        <div class="card-header"><div><h2>Logic map</h2><p>A readable view of data flowing through rules into outputs.</p></div><button class="button primary" id="add-rule-button" type="button">＋ Add rule</button></div>
        <div class="card-body flush"><div class="flow-canvas"><div class="flow-lanes">
          <div class="flow-column"><h3>Inputs</h3><div class="flow-nodes">${state.current.inputs.length ? state.current.inputs.map(input => `<div class="flow-node"><strong>${escapeHtml(input.label || input.name)}</strong><small>${escapeHtml(input.type)} · ${escapeHtml(input.name)}</small></div>`).join("") : `<div class="flow-node"><strong>No inputs</strong><small>Add typed data first</small></div>`}</div></div>
          <div class="flow-column"><h3>Rules</h3><div class="flow-nodes">${state.current.rules.length ? [...state.current.rules].sort((a,b) => (b.priority || 0) - (a.priority || 0)).map(rule => `<div class="flow-node rule"><strong>${escapeHtml(rule.name)}</strong><small>Priority ${escapeHtml(rule.priority || 0)} · ${rule.enabled === false ? "disabled" : `${conditionCount(rule.when)} conditions`}</small></div>`).join("") : `<div class="flow-node rule"><strong>No rules</strong><small>Create a decision rule</small></div>`}</div></div>
          <div class="flow-column"><h3>Outputs</h3><div class="flow-nodes">${outputs.length ? outputs.map(output => `<div class="flow-node output"><strong>${escapeHtml(output)}</strong><small>Produced value</small></div>`).join("") : `<div class="flow-node output"><strong>No outputs</strong><small>Actions create outputs</small></div>`}</div></div>
        </div></div></div>
      </article>
      <div class="rule-list">
        ${state.current.rules.length ? state.current.rules.map((rule, index) => renderRuleCard(rule, index)).join("") : `<article class="card empty-state"><div><span class="empty-icon" aria-hidden="true">◇</span><h2>No rules yet</h2><p>Rules connect conditions to actions. Priorities define execution order when multiple rules match.</p><button class="button primary" id="empty-add-rule" type="button">Create the first rule</button></div></article>`}
      </div>
    </div>
  `;
  $("#add-rule-button")?.addEventListener("click", () => openRuleDialog());
  $("#empty-add-rule")?.addEventListener("click", () => openRuleDialog());
  $$('[data-edit-rule]', panel).forEach(button => button.addEventListener("click", () => openRuleDialog(Number(button.dataset.editRule))));
  $$('[data-copy-rule]', panel).forEach(button => button.addEventListener("click", () => copyRule(Number(button.dataset.copyRule))));
  $$('[data-delete-rule]', panel).forEach(button => button.addEventListener("click", () => deleteRule(Number(button.dataset.deleteRule))));
  $$('[data-toggle-rule]', panel).forEach(button => button.addEventListener("click", () => toggleRule(Number(button.dataset.toggleRule))));
}

function conditionCount(node) {
  if (!node) return 0;
  if (!node.conditions) return 1;
  return node.conditions.reduce((sum, child) => sum + conditionCount(child), 0);
}

function renderRuleCard(rule, index) {
  const conditions = flattenConditions(rule.when || { conditions: [] });
  const actions = rule.then || [];
  return `<article class="rule-card ${rule.enabled === false ? "disabled" : ""}">
    <div class="rule-card-top">
      <div><div style="display:flex;align-items:center;gap:8px"><h3>${escapeHtml(rule.name || "Unnamed rule")}</h3><span class="priority-chip">Priority ${escapeHtml(rule.priority || 0)}</span>${rule.enabled === false ? `<span class="type-chip">Disabled</span>` : ""}</div><p>${escapeHtml(rule.description || "No description")}</p></div>
      <div class="rule-card-actions"><button class="button ghost small" type="button" data-toggle-rule="${index}">${rule.enabled === false ? "Enable" : "Disable"}</button><button class="button ghost small" type="button" data-copy-rule="${index}">Copy</button><button class="button secondary small" type="button" data-edit-rule="${index}">Edit</button><button class="button ghost small danger-text" type="button" data-delete-rule="${index}" aria-label="Delete ${escapeHtml(rule.name)}">×</button></div>
    </div>
    <div class="rule-logic">
      <div class="logic-block"><strong>When ${escapeHtml(rule.when?.mode === "any" ? "any" : "all")}</strong><ul>${conditions.length ? conditions.map(condition => `<li>${escapeHtml(conditionText(condition))}</li>`).join("") : "<li>Always matches</li>"}</ul></div>
      <div class="logic-arrow" aria-hidden="true">→</div>
      <div class="logic-block"><strong>Then</strong><ul>${actions.length ? actions.map(action => `<li>${escapeHtml(actionText(action))}</li>`).join("") : "<li>No action</li>"}</ul></div>
    </div>
  </article>`;
}

function flattenConditions(node) {
  if (!node) return [];
  if (!node.conditions) return [node];
  return node.conditions.flatMap(flattenConditions);
}

function conditionText(condition) {
  const noValue = ["exists", "not_exists", "is_true", "is_false"].includes(condition.operator);
  return `${condition.field || "field"} ${String(condition.operator || "eq").replaceAll("_", " ")}${noValue ? "" : ` ${valueDisplay(condition.value)}`}`;
}

function actionText(action) {
  const value = action.source === "field" ? `value from ${action.field}` : valueDisplay(action.value);
  return `${action.target || "output"} ${String(action.operation || "set").replaceAll("_", " ")} ${value}`;
}

function renderAnalysis() {
  const panel = $("#panel-analysis");
  if (!state.analysis) {
    panel.innerHTML = `<article class="card empty-state"><div><span class="empty-icon" aria-hidden="true">◇</span><h2>Inspect the entire rule system</h2><p>Static analysis detects contradictory outcomes, impossible conditions, dependency cycles, duplicate rules, unknown fields, and unused inputs.</p><button class="button primary" id="run-analysis" type="button">Run static analysis</button></div></article>`;
    $("#run-analysis")?.addEventListener("click", runAnalysis);
    return;
  }
  const result = state.analysis;
  panel.innerHTML = `
    <div class="panel-grid sidebar-layout">
      <article class="card">
        <div class="card-header"><div><h2>Findings</h2><p>${result.findings.length ? `${result.findings.length} issue${result.findings.length === 1 ? "" : "s"} identified.` : "No issues detected."}</p></div><button class="button secondary" id="rerun-analysis" type="button">Run again</button></div>
        <div class="card-body">
          ${result.findings.length ? `<div class="finding-list">${result.findings.map(finding => `<article class="finding ${escapeHtml(finding.severity)}"><div class="finding-top"><h3>${escapeHtml(finding.title)}</h3><span class="severity-chip ${escapeHtml(finding.severity)}">${escapeHtml(finding.severity)}</span></div><p>${escapeHtml(finding.message)}</p>${finding.rule_ids?.length ? `<small>Rules: ${escapeHtml(finding.rule_ids.join(", "))}</small>` : ""}</article>`).join("")}</div>` : `<div class="empty-state"><div><span class="empty-icon pass" aria-hidden="true">✓</span><h3>No static-analysis findings</h3><p>The current rule set passed all implemented structural checks.</p></div></div>`}
        </div>
      </article>
      <div class="panel-grid">
        <article class="card"><div class="card-header"><div><h2>Logic health</h2><p>Weighted by issue severity.</p></div></div><div class="health-wrap"><div class="health-ring" style="--score:${result.health_score}"></div><div class="health-ring-label"><strong>${result.health_score}</strong><small>out of 100</small></div></div></article>
        <article class="card"><div class="card-header"><div><h2>Analysis summary</h2></div></div><div class="card-body">
          <div class="trace-condition"><span>Errors</span><strong class="${result.summary.error ? "fail" : "pass"}">${result.summary.error}</strong></div>
          <div class="trace-condition"><span>Warnings</span><strong>${result.summary.warning}</strong></div>
          <div class="trace-condition"><span>Information</span><strong>${result.summary.info}</strong></div>
          <div class="trace-condition"><span>Dependency edges</span><strong>${result.stats.dependency_edges}</strong></div>
        </div></article>
      </div>
    </div>`;
  $("#rerun-analysis")?.addEventListener("click", runAnalysis);
}

async function runAnalysis() {
  if (!state.current) return;
  await ensureSaved();
  const button = $("#run-analysis") || $("#rerun-analysis");
  if (button) { button.disabled = true; button.textContent = "Analyzing…"; }
  try {
    state.analysis = await api(`/api/projects/${state.current.id}/analyze`, { method: "POST", body: "{}" });
    renderAnalysis();
    toast("Analysis complete", `${state.analysis.findings.length} findings`, "success");
  } catch (error) {
    toast("Analysis failed", error.message, "error");
  }
}

function renderSimulator() {
  const panel = $("#panel-simulator");
  if (!state.current.inputs.length) {
    panel.innerHTML = `<article class="card empty-state"><div><span class="empty-icon" aria-hidden="true">⌘</span><h2>Add inputs before simulating</h2><p>The simulator needs typed values to evaluate the rules.</p><button class="button primary" id="sim-go-inputs" type="button">Open inputs</button></div></article>`;
    $("#sim-go-inputs")?.addEventListener("click", () => switchTab("inputs"));
    return;
  }
  panel.innerHTML = `
    <div class="simulator-grid">
      <article class="card"><div class="card-header"><div><h2>Scenario inputs</h2><p>Run one decision through the engine.</p></div></div><form class="card-body input-stack" id="simulator-form">
        ${state.current.inputs.map(input => simulatorField(input)).join("")}
        <button class="button primary" type="submit">Run scenario</button>
      </form></article>
      <article class="card"><div class="card-header"><div><h2>Execution result</h2><p>Every rule and action is traceable.</p></div></div><div class="card-body" id="simulator-result">
        ${state.simulation ? renderSimulationResult(state.simulation) : `<div class="empty-state"><div><span class="empty-icon" aria-hidden="true">▶</span><h3>No scenario run yet</h3><p>Enter values and run the rule engine to inspect outputs and the execution trace.</p></div></div>`}
      </div></article>
    </div>`;
  $("#simulator-form").addEventListener("submit", runSimulation);
}

function simulatorField(input) {
  const id = `sim-${input.name}`;
  if (input.type === "boolean") {
    return `<label>${escapeHtml(input.label || input.name)}<select id="${escapeHtml(id)}" name="${escapeHtml(input.name)}"><option value="true" ${input.default === true ? "selected" : ""}>True</option><option value="false" ${input.default === false ? "selected" : ""}>False</option></select></label>`;
  }
  if (input.type === "select") {
    return `<label>${escapeHtml(input.label || input.name)}<select id="${escapeHtml(id)}" name="${escapeHtml(input.name)}">${(input.options || []).map(option => `<option value="${escapeHtml(option)}" ${option === input.default ? "selected" : ""}>${escapeHtml(option)}</option>`).join("")}</select></label>`;
  }
  const type = input.type === "number" ? "number" : input.type === "date" ? "date" : "text";
  return `<label>${escapeHtml(input.label || input.name)}<input id="${escapeHtml(id)}" name="${escapeHtml(input.name)}" type="${type}" value="${escapeHtml(input.default ?? "")}" ${input.required ? "required" : ""} ${type === "number" ? "step=\"any\"" : ""}></label>`;
}

async function runSimulation(event) {
  event.preventDefault();
  await ensureSaved();
  const form = new FormData(event.currentTarget);
  const values = {};
  for (const input of state.current.inputs) {
    const raw = form.get(input.name);
    if (input.type === "boolean") values[input.name] = raw === "true";
    else if (input.type === "number" && raw !== "") values[input.name] = Number(raw);
    else values[input.name] = raw;
  }
  const button = $("button[type=submit]", event.currentTarget);
  button.disabled = true;
  button.textContent = "Running…";
  try {
    state.simulation = await api(`/api/projects/${state.current.id}/execute`, { method: "POST", body: JSON.stringify({ inputs: values, initial_outputs: {} }) });
    $("#simulator-result").innerHTML = renderSimulationResult(state.simulation);
  } catch (error) {
    toast("Simulation failed", error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Run scenario";
  }
}

function renderSimulationResult(result) {
  if (!result.ok) {
    return `<div class="result-banner"><h3 class="fail">Input validation failed</h3><ul>${result.errors.map(error => `<li>${escapeHtml(error)}</li>`).join("")}</ul></div>`;
  }
  const outputEntries = Object.entries(result.outputs || {});
  return `
    <div class="result-banner"><h3>${result.conflicts?.length ? "Completed with conflicts" : "Scenario completed"}</h3><p>${result.fired_rules?.length || 0} of ${state.current.rules.filter(rule => rule.enabled !== false).length} enabled rules matched.</p></div>
    <div class="output-grid">${outputEntries.length ? outputEntries.map(([key, value]) => `<div class="output-item"><small>${escapeHtml(key)}</small><strong>${escapeHtml(valueDisplay(value))}</strong></div>`).join("") : `<div class="output-item"><small>Outputs</small><strong>No values produced</strong></div>`}</div>
    ${result.conflicts?.length ? `<div class="finding-list" style="margin-top:14px">${result.conflicts.map(conflict => `<article class="finding error"><div class="finding-top"><h3>Runtime conflict</h3><span class="severity-chip error">error</span></div><p>${escapeHtml(conflict.message)}</p></article>`).join("")}</div>` : ""}
    <div class="trace-list"><h3>Execution trace</h3>${result.trace.map((trace, index) => `<details class="trace-item" ${index === 0 ? "open" : ""}><summary><span>${escapeHtml(trace.rule_name)}</span><span class="${trace.passed ? "pass" : "fail"}">${trace.passed ? "Matched" : "Skipped"}</span></summary><div class="trace-detail">
      <strong>Conditions</strong>${trace.conditions.length ? trace.conditions.map(condition => `<div class="trace-condition"><span>${escapeHtml(condition.field)} ${escapeHtml(condition.operator)} ${escapeHtml(valueDisplay(condition.expected))}<br><small>Actual: ${escapeHtml(valueDisplay(condition.actual))}</small></span><strong class="${condition.passed ? "pass" : "fail"}">${condition.passed ? "Pass" : "Fail"}</strong></div>`).join("") : `<p>No conditions; rule always matches.</p>`}
      ${trace.actions.length ? `<strong style="display:block;margin-top:12px">Actions</strong>${trace.actions.map(action => `<div class="trace-action"><span>${escapeHtml(action.target)} · ${escapeHtml(action.operation)}</span><span>${escapeHtml(valueDisplay(action.before))} → <strong>${escapeHtml(valueDisplay(action.after))}</strong></span></div>`).join("")}` : ""}
    </div></details>`).join("")}</div>`;
}

function renderTests() {
  const panel = $("#panel-tests");
  panel.innerHTML = `
    <article class="card">
      <div class="card-header"><div><h2>Automated verification</h2><p>Generate boundary and pairwise cases, capture expected outputs, and run regressions.</p></div><div class="inline-controls"><button class="button secondary" id="generate-tests" type="button">Generate tests</button><button class="button secondary" id="capture-baselines" type="button" ${state.current.tests.length ? "" : "disabled"}>Capture baselines</button><button class="button primary" id="run-tests" type="button" ${state.current.tests.length ? "" : "disabled"}>Run tests</button></div></div>
      <div class="card-body">
        ${state.testRun ? renderTestSummary(state.testRun) : ""}
        ${state.current.tests.length ? `<div class="data-table-wrap"><table class="data-table"><thead><tr><th>Test</th><th>Category</th><th>Inputs</th><th>Expected</th><th>Status</th><th><span class="sr-only">Actions</span></th></tr></thead><tbody>
          ${state.current.tests.map((test, index) => {
            const result = state.testRun?.results?.find(item => item.id === test.id);
            return `<tr><td><strong>${escapeHtml(test.name)}</strong></td><td><span class="type-chip">${escapeHtml(test.category || "custom")}</span></td><td><small>${escapeHtml(JSON.stringify(test.inputs))}</small></td><td><small>${Object.keys(test.expected || {}).length ? escapeHtml(JSON.stringify(test.expected)) : "Not captured"}</small></td><td>${result ? `<span class="status-chip ${escapeHtml(result.status)}">${escapeHtml(result.status)}</span>` : "—"}</td><td><div class="table-actions"><button class="button ghost small" type="button" data-capture-test="${index}">Capture</button><button class="button ghost small danger-text" type="button" data-delete-test="${index}">Delete</button></div></td></tr>`;
          }).join("")}
        </tbody></table></div>` : `<div class="empty-state"><div><span class="empty-icon" aria-hidden="true">✓</span><h3>No test cases</h3><p>Generate cases from input types and rule boundaries. RuleForge also combines important inputs to expose interactions.</p><button class="button primary" id="empty-generate-tests" type="button">Generate test suite</button></div></div>`}
      </div>
    </article>`;
  $("#generate-tests")?.addEventListener("click", generateTests);
  $("#empty-generate-tests")?.addEventListener("click", generateTests);
  $("#run-tests")?.addEventListener("click", runAllTests);
  $("#capture-baselines")?.addEventListener("click", captureAllBaselines);
  $$('[data-capture-test]', panel).forEach(button => button.addEventListener("click", () => captureTest(Number(button.dataset.captureTest))));
  $$('[data-delete-test]', panel).forEach(button => button.addEventListener("click", () => {
    state.current.tests.splice(Number(button.dataset.deleteTest), 1);
    state.testRun = null;
    setDirty();
    renderTests();
  }));
}

function renderTestSummary(result) {
  return `<div class="test-summary">
    <div><span>Passed</span><strong class="pass">${result.counts.passed}</strong></div>
    <div><span>Failed</span><strong class="${result.counts.failed ? "fail" : ""}">${result.counts.failed}</strong></div>
    <div><span>Observed</span><strong>${result.counts.observed}</strong></div>
    <div><span>Invalid</span><strong class="${result.counts.invalid ? "fail" : ""}">${result.counts.invalid}</strong></div>
    <div><span>Rule coverage</span><strong>${result.rule_coverage}%</strong></div>
  </div><div class="progress-track" aria-label="Rule coverage ${result.rule_coverage} percent"><div class="progress-bar" style="width:${result.rule_coverage}%"></div></div>`;
}

async function generateTests() {
  await ensureSaved();
  try {
    const result = await api(`/api/projects/${state.current.id}/tests/generate?limit=60`, { method: "POST", body: "{}" });
    state.current.tests = result.tests;
    state.current.version = result.version;
    state.testRun = null;
    setDirty(false);
    renderTests();
    renderProjectList();
    toast("Test suite generated", `${result.count} cases created`, "success");
  } catch (error) {
    toast("Could not generate tests", error.message, "error");
  }
}

async function runAllTests() {
  await ensureSaved();
  try {
    state.testRun = await api(`/api/projects/${state.current.id}/tests/run`, { method: "POST", body: JSON.stringify({ tests: state.current.tests }) });
    renderTests();
    const failures = state.testRun.counts.failed + state.testRun.counts.invalid;
    toast("Test run complete", failures ? `${failures} cases need attention` : `${state.current.tests.length} cases completed`, failures ? "error" : "success");
  } catch (error) {
    toast("Test run failed", error.message, "error");
  }
}

async function captureTest(index, rerender = true) {
  const test = state.current.tests[index];
  if (!test) return;
  const execution = await api(`/api/projects/${state.current.id}/execute`, { method: "POST", body: JSON.stringify({ inputs: test.inputs, initial_outputs: {} }) });
  if (!execution.ok) throw new Error(execution.errors.join("; "));
  test.expected = deepClone(execution.outputs);
  setDirty();
  if (rerender) renderTests();
}

async function captureAllBaselines() {
  await ensureSaved();
  const button = $("#capture-baselines");
  button.disabled = true;
  try {
    for (let index = 0; index < state.current.tests.length; index += 1) {
      button.textContent = `Capturing ${index + 1}/${state.current.tests.length}`;
      await captureTest(index, false);
    }
    await saveProject(false);
    renderTests();
    toast("Baselines captured", "Expected outputs saved for every valid scenario.", "success");
  } catch (error) {
    toast("Baseline capture stopped", error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Capture baselines";
  }
}

function renderExport() {
  const panel = $("#panel-export");
  panel.innerHTML = `
    <div class="export-grid">
      ${exportCard("{ }", "Portable JSON", "Save the complete project, rules, inputs, settings, and tests.", "json")}
      ${exportCard("Py", "Standalone Python", "A dependency-free evaluator that can be imported into a Python service.", "python")}
      ${exportCard("JS", "JavaScript module", "An ES module evaluator for Node.js, browser apps, or edge functions.", "javascript")}
    </div>
    <article class="card" style="margin-top:16px">
      <div class="card-header"><div><h2>Export preview</h2><p>Inspect generated code before downloading it.</p></div></div>
      <div class="card-body">${state.exportPreview ? `<pre class="code-preview"><code>${escapeHtml(state.exportPreview)}</code></pre>` : `<div class="empty-state"><div><span class="empty-icon" aria-hidden="true">↗</span><h3>Select a format</h3><p>Preview or download a portable representation of your rule system.</p></div></div>`}</div>
    </article>`;
  $$('[data-preview-export]', panel).forEach(button => button.addEventListener("click", () => previewExport(button.dataset.previewExport)));
  $$('[data-download-export]', panel).forEach(button => button.addEventListener("click", () => downloadExport(button.dataset.downloadExport)));
}

function exportCard(icon, title, description, format) {
  return `<article class="export-card"><span class="export-icon" aria-hidden="true">${escapeHtml(icon)}</span><h3>${escapeHtml(title)}</h3><p>${escapeHtml(description)}</p><div class="inline-controls"><button class="button secondary small" type="button" data-preview-export="${format}">Preview</button><button class="button primary small" type="button" data-download-export="${format}">Download</button></div></article>`;
}

async function previewExport(format) {
  await ensureSaved();
  try {
    state.exportPreview = await api(`/api/projects/${state.current.id}/export?format=${format}`);
    renderExport();
  } catch (error) {
    toast("Export preview failed", error.message, "error");
  }
}

async function downloadExport(format) {
  await ensureSaved();
  window.location.href = `/api/projects/${state.current.id}/export?format=${format}`;
}

async function ensureSaved() {
  if (state.dirty) await saveProject(false);
}

async function saveProject(showToast = true) {
  if (!state.current || !state.dirty) return state.current;
  elements.saveButton.disabled = true;
  elements.saveStatus.textContent = "Saving…";
  try {
    const updated = await api(`/api/projects/${state.current.id}`, {
      method: "PUT",
      body: JSON.stringify({
        name: state.current.name || "Untitled project",
        description: state.current.description || "",
        inputs: state.current.inputs,
        rules: state.current.rules,
        tests: state.current.tests,
        settings: state.current.settings || {},
        version: state.current.version,
      }),
    });
    state.current = updated;
    const index = state.projects.findIndex(project => project.id === updated.id);
    if (index >= 0) state.projects[index] = deepClone(updated);
    setDirty(false);
    $("#project-version").textContent = `v${updated.version}`;
    renderProjectList();
    if (showToast) toast("Project saved", "All changes are stored.", "success");
    return updated;
  } catch (error) {
    elements.saveStatus.textContent = "Save failed";
    elements.saveButton.disabled = false;
    toast("Could not save project", error.message, "error");
    throw error;
  }
}

function openProjectDialog() {
  $("#project-form").reset();
  elements.projectDialog.showModal();
  window.setTimeout(() => $("#new-project-name").focus(), 0);
}

async function createProjectFromDialog(event) {
  event.preventDefault();
  const name = $("#new-project-name").value.trim();
  if (!name) return;
  const submit = $("#create-project-submit");
  submit.disabled = true;
  try {
    const template = $('input[name="template"]:checked', event.currentTarget)?.value || "blank";
    const project = await api("/api/projects", {
      method: "POST",
      body: JSON.stringify({ name, description: $("#new-project-description").value.trim(), template }),
    });
    elements.projectDialog.close();
    await loadProjects(project.id);
    toast("Project created", project.name, "success");
  } catch (error) {
    toast("Could not create project", error.message, "error");
  } finally {
    submit.disabled = false;
  }
}

async function createDemo() {
  try {
    const project = await api("/api/demo", { method: "POST", body: "{}" });
    await loadProjects(project.id);
    toast("Example created", "Explore its analysis, simulator, and generated tests.", "success");
  } catch (error) {
    toast("Could not create example", error.message, "error");
  }
}

function openInputDialog(index = null) {
  const editing = index !== null;
  const input = editing ? state.current.inputs[index] : { label: "", name: "", type: "number", default: 0, required: true, options: [] };
  $("#input-dialog-title").textContent = editing ? "Edit input" : "Add input";
  $("#input-index").value = editing ? String(index) : "";
  $("#input-label").value = input.label || "";
  $("#input-name").value = input.name || "";
  $("#input-type").value = input.type || "number";
  $("#input-default").value = input.default ?? "";
  $("#input-options").value = (input.options || []).join(", ");
  $("#input-required").checked = input.required !== false;
  updateInputOptionsVisibility();
  elements.inputDialog.showModal();
  window.setTimeout(() => $("#input-label").focus(), 0);
}

function updateInputOptionsVisibility() {
  $("#input-options-wrap").classList.toggle("hidden", $("#input-type").value !== "select");
}

function parseInputDefault(raw, type) {
  if (type === "number") return raw === "" ? 0 : Number(raw);
  if (type === "boolean") return ["true", "1", "yes", "on"].includes(String(raw).toLowerCase());
  return raw;
}

function saveInputFromDialog(event) {
  event.preventDefault();
  const indexRaw = $("#input-index").value;
  const index = indexRaw === "" ? null : Number(indexRaw);
  const name = $("#input-name").value.trim();
  const duplicate = state.current.inputs.some((input, inputIndex) => input.name === name && inputIndex !== index);
  if (duplicate) {
    toast("Field name already exists", "Use a unique field name.", "error");
    return;
  }
  const type = $("#input-type").value;
  const input = {
    label: $("#input-label").value.trim(),
    name,
    type,
    default: parseInputDefault($("#input-default").value, type),
    required: $("#input-required").checked,
    options: type === "select" ? $("#input-options").value.split(",").map(value => value.trim()).filter(Boolean) : [],
  };
  if (index === null) state.current.inputs.push(input);
  else state.current.inputs[index] = input;
  state.analysis = null;
  state.testRun = null;
  setDirty();
  elements.inputDialog.close();
  renderInputs();
}

async function deleteInput(index) {
  const input = state.current.inputs[index];
  const usedBy = state.current.rules.filter(rule => flattenConditions(rule.when || {}).some(condition => condition.field === input.name));
  const message = usedBy.length
    ? `This input is referenced by ${usedBy.length} rule(s). Deleting it will create analysis errors until those rules are updated.`
    : "This input will be permanently removed from the project.";
  if (await confirmAction(`Delete ${input.label || input.name}?`, message, "Delete input")) {
    state.current.inputs.splice(index, 1);
    state.analysis = null;
    state.testRun = null;
    setDirty();
    renderInputs();
  }
}

function openRuleDialog(index = null) {
  const editing = index !== null;
  const rule = editing ? deepClone(state.current.rules[index]) : {
    id: crypto.randomUUID(), name: "", description: "", priority: 100, enabled: true,
    when: { mode: "all", conditions: [] }, then: [], else: [],
  };
  $("#rule-dialog-title").textContent = editing ? "Edit rule" : "Add rule";
  $("#rule-index").value = editing ? String(index) : "";
  $("#rule-name").value = rule.name || "";
  $("#rule-description").value = rule.description || "";
  $("#rule-priority").value = rule.priority ?? 100;
  $("#rule-enabled").checked = rule.enabled !== false;
  $("#rule-mode").value = rule.when?.mode || "all";
  renderConditionBuilder(flattenConditions(rule.when || { conditions: [] }));
  renderActionBuilder(rule.then || [], "#action-builder");
  renderActionBuilder(rule.else || [], "#else-action-builder");
  elements.ruleDialog.dataset.ruleId = rule.id;
  elements.ruleDialog.showModal();
  window.setTimeout(() => $("#rule-name").focus(), 0);
}

function inputOptions(selected = "") {
  return state.current.inputs.map(input => `<option value="${escapeHtml(input.name)}" ${input.name === selected ? "selected" : ""}>${escapeHtml(input.label || input.name)} (${escapeHtml(input.name)})</option>`).join("");
}

function operatorOptions(selected = "eq") {
  const operators = [
    ["eq", "equals"], ["neq", "does not equal"], ["gt", "greater than"], ["gte", "at least"], ["lt", "less than"], ["lte", "at most"],
    ["contains", "contains"], ["not_contains", "does not contain"], ["starts_with", "starts with"], ["ends_with", "ends with"],
    ["in", "is one of"], ["not_in", "is not one of"], ["is_true", "is true"], ["is_false", "is false"], ["exists", "exists"], ["not_exists", "does not exist"],
    ["before", "before date"], ["after", "after date"], ["between", "between"], ["regex", "matches regex"],
  ];
  return operators.map(([value, label]) => `<option value="${value}" ${value === selected ? "selected" : ""}>${label}</option>`).join("");
}

function renderConditionBuilder(conditions = []) {
  const builder = $("#condition-builder");
  builder.innerHTML = conditions.length ? conditions.map(conditionRow).join("") : `<p class="builder-empty">No conditions. This rule will always match.</p>`;
  bindBuilderButtons(builder);
}

function conditionRow(condition = {}) {
  return `<div class="builder-row condition-row">
    <select class="condition-field" aria-label="Condition field">${inputOptions(condition.field)}</select>
    <select class="condition-operator" aria-label="Condition operator">${operatorOptions(condition.operator || "eq")}</select>
    <input class="condition-value" aria-label="Condition value" value="${escapeHtml(formatEditorValue(condition.value))}" placeholder="Value">
    <button class="icon-button remove-builder-row" type="button" aria-label="Remove condition">×</button>
  </div>`;
}

function renderActionBuilder(actions = [], selector = "#action-builder") {
  const builder = $(selector);
  builder.innerHTML = actions.length ? actions.map(actionRow).join("") : `<p class="builder-empty">No actions yet.</p>`;
  bindBuilderButtons(builder);
}

function actionRow(action = {}) {
  const operations = [["set", "Set"], ["append", "Append"], ["increment", "Increment"], ["decrement", "Decrement"], ["multiply", "Multiply"]];
  return `<div class="builder-row action-row">
    <input class="action-target" aria-label="Action target" value="${escapeHtml(action.target || "")}" placeholder="output_field">
    <select class="action-operation" aria-label="Action operation">${operations.map(([value,label]) => `<option value="${value}" ${value === (action.operation || "set") ? "selected" : ""}>${label}</option>`).join("")}</select>
    <input class="action-value" aria-label="Action value" value="${escapeHtml(formatEditorValue(action.value))}" placeholder="Value">
    <button class="icon-button remove-builder-row" type="button" aria-label="Remove action">×</button>
  </div>`;
}

function bindBuilderButtons(root) {
  $$(".remove-builder-row", root).forEach(button => button.addEventListener("click", () => {
    button.closest(".builder-row").remove();
    if (!root.querySelector(".builder-row")) root.innerHTML = `<p class="builder-empty">No items.</p>`;
  }));
}

function formatEditorValue(value) {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value) || typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function parseLooseValue(raw, inputType = null, operator = null) {
  const trimmed = raw.trim();
  if (["is_true", "is_false", "exists", "not_exists"].includes(operator)) return null;
  if (operator === "in" || operator === "not_in" || operator === "between") {
    if (trimmed.startsWith("[")) {
      try { return JSON.parse(trimmed); } catch { /* fallback below */ }
    }
    return trimmed.split(",").map(value => parseLooseValue(value, inputType));
  }
  if (inputType === "number" || /^-?\d+(\.\d+)?$/.test(trimmed)) return Number(trimmed);
  if (trimmed === "true") return true;
  if (trimmed === "false") return false;
  if (trimmed === "null") return null;
  if ((trimmed.startsWith("{") && trimmed.endsWith("}")) || (trimmed.startsWith("[") && trimmed.endsWith("]"))) {
    try { return JSON.parse(trimmed); } catch { return trimmed; }
  }
  return trimmed;
}

function saveRuleFromDialog(event) {
  event.preventDefault();
  const indexRaw = $("#rule-index").value;
  const index = indexRaw === "" ? null : Number(indexRaw);
  const conditions = $$(".condition-row", $("#condition-builder")).map(row => {
    const field = $(".condition-field", row).value;
    const operator = $(".condition-operator", row).value;
    const input = state.current.inputs.find(item => item.name === field);
    return { field, operator, value: parseLooseValue($(".condition-value", row).value, input?.type, operator) };
  });
  const collectActions = selector => $$(".action-row", $(selector)).map(row => ({
    target: slugify($(".action-target", row).value),
    operation: $(".action-operation", row).value,
    value: parseLooseValue($(".action-value", row).value),
  })).filter(action => action.target);
  const actions = collectActions("#action-builder");
  const elseActions = collectActions("#else-action-builder");
  const rule = {
    id: elements.ruleDialog.dataset.ruleId || crypto.randomUUID(),
    name: $("#rule-name").value.trim(),
    description: $("#rule-description").value.trim(),
    priority: Number($("#rule-priority").value || 0),
    enabled: $("#rule-enabled").checked,
    when: { mode: $("#rule-mode").value, conditions },
    then: actions,
    else: elseActions,
  };
  if (index === null) state.current.rules.push(rule);
  else state.current.rules[index] = rule;
  state.analysis = null;
  state.simulation = null;
  state.testRun = null;
  setDirty();
  elements.ruleDialog.close();
  renderRules();
}

function copyRule(index) {
  const copy = deepClone(state.current.rules[index]);
  copy.id = crypto.randomUUID();
  copy.name = `${copy.name} copy`;
  state.current.rules.splice(index + 1, 0, copy);
  state.analysis = null;
  setDirty();
  renderRules();
}

function toggleRule(index) {
  state.current.rules[index].enabled = state.current.rules[index].enabled === false;
  state.analysis = null;
  setDirty();
  renderRules();
}

async function deleteRule(index) {
  const rule = state.current.rules[index];
  if (await confirmAction(`Delete ${rule.name}?`, "This rule and its actions will be permanently removed.", "Delete rule")) {
    state.current.rules.splice(index, 1);
    state.analysis = null;
    state.simulation = null;
    state.testRun = null;
    setDirty();
    renderRules();
  }
}

async function deleteCurrentProject() {
  if (!state.current) return;
  const confirmed = await confirmAction(`Delete ${state.current.name}?`, "This removes the project, rules, and tests. This action cannot be undone.", "Delete project");
  if (!confirmed) return;
  try {
    await api(`/api/projects/${state.current.id}`, { method: "DELETE" });
    state.current = null;
    state.dirty = false;
    state.analysis = null;
    await loadProjects();
    renderWorkspace();
    toast("Project deleted", "The project was removed.", "success");
  } catch (error) {
    toast("Could not delete project", error.message, "error");
  }
}

function confirmAction(title, message, actionLabel = "Confirm") {
  return new Promise(resolve => {
    $("#confirm-title").textContent = title;
    $("#confirm-message").textContent = message;
    $("#confirm-action").textContent = actionLabel;
    const closeHandler = () => {
      elements.confirmDialog.removeEventListener("close", closeHandler);
      resolve(elements.confirmDialog.returnValue === "confirm");
    };
    elements.confirmDialog.addEventListener("close", closeHandler);
    elements.confirmDialog.showModal();
  });
}

function initializeTheme() {
  const saved = localStorage.getItem("ruleforge-theme");
  const preferred = window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  document.documentElement.dataset.theme = saved || preferred;
}

function toggleTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("ruleforge-theme", next);
  toast("Theme changed", `${next[0].toUpperCase()}${next.slice(1)} mode enabled.`);
}

function bindGlobalEvents() {
  $("#new-project").addEventListener("click", openProjectDialog);
  $("#welcome-new").addEventListener("click", openProjectDialog);
  $("#load-demo").addEventListener("click", createDemo);
  $("#welcome-demo").addEventListener("click", createDemo);
  $("#project-form").addEventListener("submit", createProjectFromDialog);
  $("#input-form").addEventListener("submit", saveInputFromDialog);
  $("#rule-form").addEventListener("submit", saveRuleFromDialog);
  $("#input-type").addEventListener("change", updateInputOptionsVisibility);
  $("#input-label").addEventListener("input", event => {
    if (!$("#input-name").dataset.edited) $("#input-name").value = slugify(event.target.value);
  });
  $("#input-name").addEventListener("input", event => { event.target.dataset.edited = "true"; });
  $("#add-condition").addEventListener("click", () => {
    const builder = $("#condition-builder");
    $(".builder-empty", builder)?.remove();
    builder.insertAdjacentHTML("beforeend", conditionRow({ field: state.current.inputs[0]?.name || "", operator: "eq", value: "" }));
    bindBuilderButtons(builder);
  });
  $("#add-action").addEventListener("click", () => {
    const builder = $("#action-builder");
    $(".builder-empty", builder)?.remove();
    builder.insertAdjacentHTML("beforeend", actionRow({ target: "result", operation: "set", value: "" }));
    bindBuilderButtons(builder);
  });
  $("#add-else-action").addEventListener("click", () => {
    const builder = $("#else-action-builder");
    $(".builder-empty", builder)?.remove();
    builder.insertAdjacentHTML("beforeend", actionRow({ target: "result", operation: "set", value: "" }));
    bindBuilderButtons(builder);
  });
  elements.projectList.addEventListener("click", event => {
    const button = event.target.closest("[data-project-id]");
    if (button) selectProject(button.dataset.projectId);
  });
  $("#tabs").addEventListener("click", event => {
    const tab = event.target.closest("[data-tab]");
    if (tab) switchTab(tab.dataset.tab);
  });
  $("#tabs").addEventListener("keydown", event => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    const tabs = $$('[role="tab"]', event.currentTarget);
    const currentIndex = tabs.indexOf(document.activeElement);
    let nextIndex = currentIndex;
    if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % tabs.length;
    if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + tabs.length) % tabs.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = tabs.length - 1;
    event.preventDefault();
    switchTab(tabs[nextIndex].dataset.tab);
  });
  elements.saveButton.addEventListener("click", () => saveProject());
  $("#delete-project").addEventListener("click", deleteCurrentProject);
  $("#theme-toggle").addEventListener("click", toggleTheme);
  elements.sidebarToggle.addEventListener("click", () => {
    const open = elements.sidebar.classList.toggle("open");
    elements.sidebarToggle.setAttribute("aria-expanded", String(open));
  });
  document.addEventListener("click", event => {
    const closeButton = event.target.closest("[data-close-dialog]");
    if (closeButton) closeButton.closest("dialog")?.close("cancel");
  });
  window.addEventListener("beforeunload", event => {
    if (state.dirty) {
      event.preventDefault();
      event.returnValue = "";
    }
  });
}

async function init() {
  initializeTheme();
  bindGlobalEvents();
  await loadProjects();
  renderWorkspace();
}

init();
