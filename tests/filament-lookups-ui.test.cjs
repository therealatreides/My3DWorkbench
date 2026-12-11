const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require.resolve('../my3d_workbench/static/js/views-filaments.js'), 'utf8');

test('editing a spool without a hex color shows no swatch until a color is chosen', () => {
  const controls = new Map();
  const $ = id => {
    if (!controls.has(id)) controls.set(id, Object.assign(new EventTarget(), {value: '', style: {}}));
    return controls.get(id);
  };
  const ctx = vm.createContext({window: {}, $, esc: String, openModal: () => ({}), api: {get: async () => ({})}});
  vm.runInContext(source + '\nfilamentForm({id: 1, hex_color: ""});', ctx);
  const picker = $('#hex-pick'), choose = $('#hex-choose'), input = $('#hex-input'), swatch = $('#hex-swatch');
  function assertBlank() {
    assert.equal(input.value, '');
    assert.equal(picker.hidden, true);
    assert.equal(swatch.hidden, true);
    assert.equal(choose.hidden, false);
  }
  assertBlank();
  picker.value = '#888888'; picker.dispatchEvent(new Event('input'));
  assert.equal(input.value, '#888888');
  assert.equal(picker.hidden, false);
  assert.equal(swatch.hidden, false);
  input.value = ''; input.dispatchEvent(new Event('input'));
  assertBlank();
});

function field(value) {
  const control = () => Object.assign(new EventTarget(), {value: ''});
  return Object.assign(control(), {value, nextElementSibling: control()});
}

test('saved choices initialize without replacing typed or existing values and remain editable', async () => {
  const type = field('PLA'), brand = field('Just typed');
  const modal = {isConnected: true, querySelector: id => id === '#fil-type' ? type : brand};
  const ctx = vm.createContext({window: {}, modal, esc: s => s, api: {get: async url => {
    assert.equal(url, '/api/filaments/lookups');
    return {materials: ['PLA','Silk'], brands: ['Saved brand']};
  }}});
  await vm.runInContext(source + '\nloadFilamentLookupChoices(modal)', ctx);
  assert.equal(type.nextElementSibling.value, 'PLA');
  assert.match(type.nextElementSibling.innerHTML, /value="Silk"/);
  assert.equal(brand.value, 'Just typed');
  const select = brand.nextElementSibling;
  assert.equal(select.disabled, false);
  select.value = 'Saved brand'; select.dispatchEvent(new Event('change'));
  assert.equal(brand.value, 'Saved brand');
  brand.value = 'Another brand'; brand.dispatchEvent(new Event('input'));
  assert.equal(select.value, '');
  assert.equal(brand.value, 'Another brand');
});
