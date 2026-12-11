'use strict';
function matchChip(color) {
  return `<span aria-hidden="true" class="matcher-chip" style="background-color:${esc(color)}"></span>`;
}

function spoolMatchesHtml(target, ranked, limit) {
  const {spool: best, score} = ranked[0];
  const stock = s => `${esc(s.brand || 'Unbranded')} · ${esc(s.type)} · ${esc(grams(s.current_stock_g))} left`;
  const link = s => `<a href="#/filaments/${esc(s.id)}">${esc(s.color_name)}</a>`;
  const sample = (color, caption) => `<div class="match-sample">${matchChip(color)}<strong>${caption}</strong><code>${esc(color)}</code></div>`;
  const others = ranked.slice(1, limit).map(({spool, score}) => `<li>
    ${matchChip(ColorMatch.hex(spool.hex_color))}<div><strong>${link(spool)}</strong>
    <small>${stock(spool)}</small><code>${esc(spool.hex_color)}</code> · ΔE00 ${score.toFixed(2)}</div></li>`);
  return `<p class="match-summary">${ranked.length} ${ranked.length === 1 ? 'spool' : 'spools'} compared · Lower ΔE00 means a closer swatch match.</p>
    <article class="match-best"><h3>Best match</h3><div class="match-comparison">
      ${sample(target, 'Your color')}<strong class="match-score">ΔE00 ${score.toFixed(2)}</strong>
      ${sample(ColorMatch.hex(best.hex_color), link(best))}</div><footer>${stock(best)}</footer></article>
    ${others.length ? `<ol class="match-alternatives" start="2" aria-label="Other matches, closest first">${others.join('')}</ol>` : ''}
    ${ranked.length > limit ? '<button data-on="more">Show more matches</button>' : ''}`;
}

async function viewColorMatcher() {
  $('#app').innerHTML = '<section class="matcher"><h1>Color Matcher</h1><p>Loading inventory…</p></section>';
  const root = $('#app .matcher');
  let inventory, lookups;
  try {
    [inventory, lookups] = await Promise.all([api.get('/api/filaments'), api.get('/api/filaments/lookups')]);
  }
  catch (err) {
    if (root.isConnected) {
      root.innerHTML = `<p>${esc(err.message)}</p><button data-on="retry">Retry loading inventory</button>`;
      wire(root,{retry:viewColorMatcher});
    }
    return;
  }
  if (!root.isConnected) return;
  const entries = inventory.filter(s=>ColorMatch.hex(s.hex_color)).map(spool=>({spool,sample:ColorMatch.lab(ColorMatch.hex(spool.hex_color))}));
  const missing = inventory.length-entries.length;
  const options = names => names
    .map(v=>`<option value="${esc(v)}">${esc(v)}</option>`).join('');
  root.innerHTML = `<h1>Color Matcher</h1><p>Find the closest color in your filament inventory. Finish, lighting and camera white balance can change how a print looks.</p>
    <div class="matcher-panel">
    <section class="matcher-target" aria-labelledby="target-heading"><h2 id="target-heading">Target Color</h2>
      <div class="target-layout"><div class="target-values">
        <span id="match-swatch" aria-hidden="true"></span>
        <div><label for="match-hex">Your color (hex)</label>
          <input id="match-hex" value="#2aa198" aria-describedby="hex-note" spellcheck="false">
          <small id="match-rgb"></small></div>
      </div><div class="target-actions" role="group" aria-label="Choose a target color">
        <button data-on="pick">Pick Color</button><input hidden id="match-picker" type="color" value="#2aa198">
        <button data-on="eye" ${window.isSecureContext && window.EyeDropper ? '' : 'disabled title="Screen sampling is unavailable in this browser or connection."'}>Screen Eyedropper</button>
        <button data-on="photo" title="Choose a local photo, or drop it here">Photo Sample</button><input hidden type="file" accept="image/png,image/jpeg,image/webp">
      </div></div><span id="hex-note" role="status"></span>
      <canvas hidden aria-label="Photo preview: click a pixel to sample its color"></canvas><div class="photo-colors"></div>
    </section>
    <section aria-labelledby="filters-heading"><h2 id="filters-heading">Inventory Filters</h2>
    <label>Brand <select id="match-brand"><option value="">All brands</option>${options(lookups.brands)}</select></label>
    <label>Material <select id="match-type"><option value="">All materials</option>${options(lookups.materials)}</select></label>
    <label><input type="checkbox" id="match-out" checked> Include out-of-stock</label></section>
    </div>
    <section class="matcher-panel" aria-labelledby="closest-heading"><h2 id="closest-heading">Closest spools</h2>${missing ? `<p>${missing} skipped without a valid hex color. Edit their swatches on the <a href="#/filaments">Filaments page</a>.</p>` : ''}
    <div id="match-results" aria-live="polite"></div></section>`;
  const get = id => root.querySelector('#match-'+id);
  const input = get('hex'), picker = get('picker'), results = get('results');
  let limit = 5;
  function render() {
    const target = ColorMatch.hex(input.value);
    input.setAttribute('aria-invalid',String(!target));
    root.querySelector('#hex-note').textContent = target ? '' : 'Enter six hex digits, with or without #.';
    if (!target) { results.replaceChildren(); return; }
    picker.value = target;
    get('swatch').style.backgroundColor = target;
    get('rgb').textContent = `rgb(${target.slice(1).match(/../g).map(v=>parseInt(v,16)).join(', ')})`;
    const filters = {brand:get('brand').value,type:get('type').value,includeOut:get('out').checked};
    const ranked = ColorMatch.rank(entries,target,filters);
    if (!ranked.length) {
      results.textContent = !inventory.length ? 'No inventory yet. Add a spool on the Filaments page.' : !entries.length ? 'No inventory swatches to compare.' : filters.includeOut ? 'No spools match these inventory filters.' : 'No matching spools. Change the filters or include out-of-stock spools.';
      return;
    }
    results.innerHTML = spoolMatchesHtml(target, ranked, limit);
    wire(results,{more:()=>{ limit+=5; render(); }});
  }
  function reset() { limit=5; render(); }
  function select(c) { input.value=c; reset(); }
  const targetBox = root.querySelector('.matcher-target');
  wire(targetBox,{pick:()=>picker.click(), photo:()=>targetBox.querySelector('[type=file]').click(), eye:async()=>{
    try { const pick = await new EyeDropper().open(); if (root.isConnected) select(pick.sRGBHex); }
    catch (err) { if (err.name!=='AbortError' && root.isConnected) toast('Screen eyedropper unavailable.', 'err'); }
  }});
  input.oninput = reset; picker.oninput = ()=>select(picker.value);
  for (const name of ['brand','type','out']) get(name).onchange = reset;
  MatcherPhoto.bind(targetBox,select,matchChip);
  render();
}
