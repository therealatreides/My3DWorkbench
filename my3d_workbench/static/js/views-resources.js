/* My 3D Workbench — user-managed directory of useful 3D-printing websites. */
"use strict";

function resourceCard(resource) {
  const host = new URL(resource.url).hostname.replace(/^www\./, "");
  return `<a class="resource-card" href="${esc(resource.url)}" target="_blank" rel="noopener noreferrer">
    <span class="resource-card-title">${esc(resource.name)} <span aria-hidden="true">↗</span></span>
    <span class="resource-card-description">${esc(resource.description)}</span>
    <span class="resource-card-host">${esc(host)}</span>
  </a>`;
}

function renderResources(resources, query = "") {
  const terms = query.trim().toLowerCase();
  const matches = resources.filter((resource) =>
    !terms || Object.values(resource).some((value) => value.toLowerCase().includes(terms)));
  const grouped = new Map();
  matches.forEach((resource) => {
    if (!grouped.has(resource.category)) grouped.set(resource.category, []);
    grouped.get(resource.category).push(resource);
  });
  $("#resource-results").innerHTML = grouped.size
    ? [...grouped].map(([category, resources]) => `<section class="resource-section">
        <h2>${esc(category)}</h2><div class="resource-grid">${resources.map(resourceCard).join("")}</div>
      </section>`).join("")
    : '<p class="resource-empty">No resources match that search.</p>';
}

async function viewResources() {
  flashLoading();
  const data = await api.get("/api/resources");
  const resources = data.resources || [];
  $("#app").innerHTML = `
    <div class="toolbar resource-toolbar">
      <div>
        <h1>3D Printing Resources</h1>
        <div class="view-sub">A curated directory of common sites for finding models, preparing prints, learning, and tuning your printer.</div>
      </div>
    </div>
    <label class="resource-search"><span class="sr-only">Search resources</span>
      <input id="resource-query" class="search" type="search" placeholder="Search resources" autocomplete="off">
    </label>
    <div id="resource-results"></div>`;
  const input = $("#resource-query");
  input.addEventListener("input", () => renderResources(resources, input.value));
  renderResources(resources);
}
