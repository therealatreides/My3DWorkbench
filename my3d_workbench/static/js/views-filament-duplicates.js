/* My 3D Workbench — views-filament-duplicates.js: review and merge duplicate spools. */
"use strict";

/* Which copy to suggest keeping: the one with the most stock, then the oldest. */
function suggestedKeeper(group) {
  return group.reduce((best, f) => (f.current_stock_g > best.current_stock_g ? f : best));
}

function duplicateSpoolRow(f, groupIndex, keeperId) {
  const swatch = f.hex_color ? `<span class="swatch swatch-lg" style="background:${esc(f.hex_color)}"></span> ` : "";
  const models = f.model_count === 1 ? "1 model" : `${f.model_count} models`;
  return `<label class="dup-spool">
      <input type="radio" name="keep-${groupIndex}" value="${f.id}"${f.id === keeperId ? " checked" : ""}>
      <span>${swatch}<b>Keep #${f.id}</b> · ${esc(grams(f.current_stock_g))} left ·
        ${esc(money(f.cost_per_spool))} per ${esc(grams(f.spool_weight_g))} spool · used by ${esc(models)}</span>
    </label>`;
}

function duplicateGroupHtml(group, index) {
  const first = group[0];
  const title = [first.brand || "No brand", first.color_name, first.type].map(esc).join(" · ");
  const keeper = suggestedKeeper(group);
  return `<section class="dup-group" data-group="${index}">
      <h3>${title}</h3>
      ${group.map((f) => duplicateSpoolRow(f, index, keeper.id)).join("")}
      <button class="danger" data-on="merge" data-group="${index}">Remove ${group.length - 1} other${group.length === 2 ? "" : "s"}</button>
    </section>`;
}

async function filamentDuplicatesModal() {
  const modal = openModal(`
    <div class="modal-head"><h2>Find duplicate filaments</h2>
      <button class="icon" data-close aria-label="Close">✕</button></div>
    <p class="view-sub">Spools with the same brand, color name and type (ignoring capitalization and extra spaces).
      Pick the copy to keep; the others are deleted, and models that used them switch to the kept spool.</p>
    <label class="dup-option"><input type="checkbox" id="dup-add-stock">
      Add the removed spools' remaining stock to the kept spool</label>
    <div id="dup-body"><div class="loading">Searching…</div></div>
    <div class="modal-foot"><button data-close>Close</button></div>`, true);
  const body = $("#dup-body", modal), addStock = $("#dup-add-stock", modal);
  let groups = [];

  async function load() {
    try {
      groups = await api.get("/api/filaments/duplicates");
    } catch (err) {
      if (modal.isConnected) body.innerHTML = `<p>${esc(err.message)}</p>`;
      return;
    }
    if (!modal.isConnected) return;
    body.innerHTML = groups.length
      ? `<p><b>${groups.length}</b> duplicate group${groups.length === 1 ? "" : "s"} found.</p>` + groups.map(duplicateGroupHtml).join("")
      : "<p>No duplicates found.</p>";
    wire(body, { merge: (_e, button) => merge(button) });
  }

  async function merge(button) {
    const index = Number(button.dataset.group), group = groups[index];
    const keepId = Number(body.querySelector(`input[name="keep-${index}"]:checked`).value);
    const removeIds = group.filter((f) => f.id !== keepId).map((f) => f.id);
    const label = [group[0].brand, group[0].color_name, group[0].type].filter(Boolean).join(" ");
    if (!confirm(`Keep #${keepId} and permanently delete ${removeIds.length} duplicate spool(s) of ${label}?`)) return;
    button.disabled = true;
    try {
      await api.post("/api/filaments/duplicates/merge",
        { keep_id: keepId, remove_ids: removeIds, add_stock: addStock.checked });
      toast("Duplicates removed.", "ok");
      viewFilaments();            // refresh the list behind the dialog
    } catch (err) {
      toast(err.message, "err");
    }
    if (modal.isConnected) await load();
  }

  await load();
}
