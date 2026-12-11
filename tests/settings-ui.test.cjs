// Run with node --test tests/settings-ui.test.cjs (no browser packages needed).
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const vm = require('node:vm');

function loadView(globals) {
  const ctx = vm.createContext(globals);
  for (const script of ['core.js', 'views-settings.js']) {
    const path = join(__dirname, '../my3d_workbench/static/js', script);
    vm.runInContext(readFileSync(path, 'utf8'), ctx, { filename: path });
  }
  return ctx;
}

test('legacy free-form currency cannot insert markup in formatted prices', () => {
  const ctx = loadView({ document: { addEventListener() {} } });
  assert.equal(ctx.money(12, '<b>'), ctx.money(12, 'USD'));
  assert.match(ctx.money(12, 'EUR'), /^EUR /);
});

test('reset warns about edits to another setting before sending the request', async () => {
  let click, prompt;
  const button = { addEventListener: (_, cb) => { click = cb; } };
  const app = { querySelectorAll: sel => sel === '.del-set' ? [button] : [] };
  const row = { dataset: { key: 'currency_code' }, querySelector: () => ({ value: 'EUR' }) };
  const ctx = loadView({
    document: { addEventListener() {}, querySelector: () => app, querySelectorAll: () => [row] },
    confirm: msg => { prompt = msg; return false; },
    data: { settings: [{ key: 'currency_code', value: 'USD' }, { key: 'maintenance_period_days', value: '45' }],
      numeric_keys: [], machine_rate: { source: 'override', rate_per_hr: 1 } },
  });
  vm.runInContext('settingsData = data; renderSettings(data)', ctx);
  await click({ target: { closest: () => ({ dataset: { key: 'maintenance_period_days' } }) } });
  assert.match(prompt, /Other unsaved changes/);
});
