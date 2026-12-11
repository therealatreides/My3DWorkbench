const test = require('node:test');
const assert = require('node:assert/strict');
const {hex,lab,delta,rank} = require('../my3d_workbench/static/js/color-match.js');
const {palette,coordinate} = require('../my3d_workbench/static/js/matcher-photo.js');

test('CIEDE2000 agrees with Sharma, Wu & Dalal reference pairs in both directions',()=>{
  for (const [a,b,expected] of [
    [[50,2.6772,-79.7751],[50,0,-82.7485],2.0425],
    [[50,3.1571,-77.2803],[50,0,-82.7485],2.8615],
    [[50,0,0],[50,-1,2],2.3669],
    [[50,2.49,-.001],[50,-2.49,.0011],7.2195],
  ]) for (const value of [delta(a,b),delta(b,a)]) assert.ok(Math.abs(value-expected)<.00005,`${value} vs ${expected}`);
});
test('closest spools features the winner once and paginates the remaining cards', () => {
  const source = require('node:fs').readFileSync(require.resolve('../my3d_workbench/static/js/views-color-matcher.js'), 'utf8');
  const render = require('node:vm').runInNewContext(source + '\nspoolMatchesHtml', {esc:String, grams:String, ColorMatch:{hex}});
  const ranked = Array.from({length:6}, (_,i)=>({score:i, spool:{id:i+1, color_name:`Spool ${i+1}`, hex_color:'#123456', type:'PLA', current_stock_g:100}}));
  const page = render('#123456', ranked, 5);
  assert.match(page, /6 spools compared/);
  assert.match(page, /ΔE00 0\.00/);
  assert.equal(page.split('href="#\/filaments\/1"').length, 2);
  assert.equal((page.match(/<li>/g) || []).length, 4);
  assert.match(page, /Show more matches/);
  assert.doesNotMatch(render('#123456', ranked, 10), /Show more matches/);
  assert.doesNotMatch(render('#123456', ranked.slice(0,1), 5), /match-alternatives/);
});

test('hex validation and D65 conversion',()=>{
  assert.equal(hex('00Ff00'),'#00ff00');
  for (const v of ['',null,'#fff','00000z','0000000']) assert.equal(hex(v),null);
  assert.deepEqual(lab('#000000'),[0,0,0]);
  assert.ok(Math.abs(lab('#ff0000')[0]-53.24)<.01);
  assert.ok(Math.abs(delta(lab('#000000'),lab('#ffffff'))-100)<.001);
});
test('stock, brand and material filters; exact matches tie by name then id',()=>{
  const entries = [[4,'B','PLA',1],[3,'A','PLA',5],[2,'A','PLA',5],[1,'A','PETG',0],[5,'A','PLA',3]].map(([id,color_name,type,current_stock_g])=>({spool:{id,color_name,type,current_stock_g,brand:id===5?'Other':'Acme'},sample:lab(id===5?'#ffffff':'#000000')}));
  const ids = f=>rank(entries,'#000000',f).map(e=>e.spool.id);
  assert.deepEqual(ids({}),[2,3,4,5]); assert.deepEqual(ids({includeOut:true,type:'PETG'}),[1]);
  assert.deepEqual(ids({brand:'Other'}),[5]); assert.equal(rank(entries,'#000000',{})[0].score,0);
});
test('photo palette prioritizes common colors and ignores transparent pixels',()=>{
  assert.deepEqual(palette(Uint8Array.from([0,0,0,0, 0,0,255,255, 255,0,0,255, 255,0,0,255])),['#ff0000','#0000ff']);
});
test('display coordinates map to source pixels at multiple scales and clamp at edges',()=>{
  for(const size of [8,40,160]) assert.equal(coordinate(10+.75*size,10,size,4),3);
  assert.equal(coordinate(110,10,100,4),3); assert.equal(coordinate(0,10,100,4),0);
});
