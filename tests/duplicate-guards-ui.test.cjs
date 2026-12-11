const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const read = (name) => fs.readFileSync(require.resolve('../my3d_workbench/static/js/' + name), 'utf8');
const core = read('core.js'), filaments = read('views-filaments.js'), models = read('forms-model.js');

function sandbox() {
  const ctx = vm.createContext({
    window: {}, document: {addEventListener() {}, querySelector: () => null},
    URLSearchParams, setTimeout, console, Promise,
  });
  vm.runInContext(core, ctx);
  return ctx;
}

const deferred = () => { let resolve; const promise = new Promise((r) => { resolve = r; }); return {promise, resolve}; };
const form = () => ({dataset: {}, buttons: [{disabled: false}, {disabled: false}],
  querySelectorAll() { return this.buttons; }});

test('submitOnce runs one save at a time and re-enables the buttons afterwards', async () => {
  const ctx = sandbox(), f = form(), gate = deferred();
  let runs = 0;
  ctx.f = f; ctx.task = async () => { runs++; await gate.promise; return 'saved'; };
  const first = vm.runInContext('submitOnce(f, task)', ctx);
  const hung = new Promise((r) => setTimeout(() => r('second save was not rejected'), 100));
  const second = await Promise.race([vm.runInContext('submitOnce(f, task)', ctx), hung]);   // the double click
  assert.equal(second, undefined);
  assert.deepEqual(f.buttons.map((b) => b.disabled), [true, true]);
  gate.resolve();
  assert.equal(await first, 'saved');
  assert.equal(runs, 1);
  assert.deepEqual(f.buttons.map((b) => b.disabled), [false, false]);
  assert.equal(f.dataset.busy, undefined);
});

test('submitOnce re-enables the form when the save fails', async () => {
  const ctx = sandbox(), f = form();
  ctx.f = f; ctx.task = async () => { throw new Error('boom'); };
  await assert.rejects(vm.runInContext('submitOnce(f, task)', ctx), /boom/);
  assert.deepEqual(f.buttons.map((b) => b.disabled), [false, false]);
  ctx.task = async () => 'again';
  assert.equal(await vm.runInContext('submitOnce(f, task)', ctx), 'again');
});

test('confirmNoMatch asks only when something matches, and never blocks on a failed check', async () => {
  const ctx = sandbox(), asked = [];
  ctx.confirm = (message) => { asked.push(message); return false; };
  ctx.describe = (matches) => 'dup ' + matches.length;
  const answer = (get) => { ctx.get = get; vm.runInContext('api.get = get', ctx); };
  answer(async () => []);
  assert.equal(await vm.runInContext('confirmNoMatch("/x", describe)', ctx), true);
  answer(async () => { throw new Error('offline'); });
  assert.equal(await vm.runInContext('confirmNoMatch("/x", describe)', ctx), true);
  assert.deepEqual(asked, []);
  answer(async () => [{id: 1}, {id: 2}]);
  assert.equal(await vm.runInContext('confirmNoMatch("/x", describe)', ctx), false);
  assert.deepEqual(asked, ['dup 2']);
});

/* Drive a real form handler with a fake modal: submit twice in a row. */
async function formHarness(source, openCall, fields, formId) {
  const ctx = sandbox();
  const controls = new Map();
  const el = (id) => controls.get(id) || controls.set(id, Object.assign(new EventTarget(), {
    value: '', style: {}, dataset: {}, checked: false, hidden: false, disabled: false,
    querySelectorAll: () => [], querySelector: () => null})).get(id);
  const theForm = el(formId);
  const calls = {post: [], put: [], confirms: [], toasts: [], urls: []};
  const gate = deferred();
  Object.assign(ctx, {
    FormData: class { get(key) { return fields[key]; } set() {} }, viewFilaments() {}, viewModels() {},
    confirm: (m) => { calls.confirms.push(m); return true; },
    stubs: {
      toast: (m, k) => calls.toasts.push([m, k]), closeModal() {}, wire() {},
      openModal: () => ({querySelector: (sel) => el(sel), querySelectorAll: () => []}),
      get: async (url) => { calls.urls.push(url); return ctx.matches || []; },
      post: async (url) => { calls.post.push(url); await gate.promise; return {}; },
      put: async (url) => { calls.put.push(url); await gate.promise; return {}; },
    },
  });
  vm.runInContext(source, ctx);
  vm.runInContext(`toast = stubs.toast; closeModal = stubs.closeModal; wire = stubs.wire;
    openModal = stubs.openModal; api.get = stubs.get; api.post = stubs.post; api.put = stubs.put;`, ctx);
  await vm.runInContext(openCall, ctx);
  return {ctx, theForm, calls, gate, el};
}
const settle = () => new Promise((r) => setTimeout(r, 20));

test('double-submitting the filament form creates one spool', async () => {
  const fields = {brand: 'Acme', color_name: 'Blue', type: 'PLA'};
  const {theForm, calls, gate} = await formHarness(filaments, 'filamentForm()', fields, '#fil-form');
  theForm.dispatchEvent(Object.assign(new Event('submit'), {preventDefault() {}}));
  theForm.dispatchEvent(Object.assign(new Event('submit'), {preventDefault() {}}));
  await settle(); gate.resolve(); await settle();
  assert.deepEqual(calls.post, ['/api/filaments']);
});

test('the filament form warns about a matching spool and honours Cancel', async () => {
  const fields = {brand: 'Acme', color_name: 'Blue', type: 'PLA'};
  const h = await formHarness(filaments, 'filamentForm({id: 3})', fields, '#fil-form');
  h.ctx.matches = [{id: 7, current_stock_g: 300}];
  h.ctx.confirm = (m) => { h.calls.confirms.push(m); return false; };
  h.theForm.dispatchEvent(Object.assign(new Event('submit'), {preventDefault() {}}));
  await settle(); h.gate.resolve(); await settle();
  assert.equal(h.calls.put.length + h.calls.post.length, 0);
  assert.match(h.calls.confirms[0], /#7, 300 g left/);
  const check = h.calls.urls.find((u) => u.includes('/matches'));
  assert.match(check, /^\/api\/filaments\/matches\?.*editing_id=3/);
  assert.match(check, /brand=Acme/);
});

test('double-submitting the model form creates one model', async () => {
  const fields = {name: 'Benchy'};
  const {theForm, calls, gate, ctx} = await formHarness(models, 'modelForm()', fields, '#model-form');
  theForm.dispatchEvent(Object.assign(new Event('submit'), {preventDefault() {}}));
  theForm.dispatchEvent(Object.assign(new Event('submit'), {preventDefault() {}}));
  await settle(); gate.resolve(); await settle();
  assert.deepEqual(calls.post, ['/api/models']);
  assert.match(calls.urls.find((u) => u.includes('/matches')), /^\/api\/models\/matches\?name=Benchy/);
});
