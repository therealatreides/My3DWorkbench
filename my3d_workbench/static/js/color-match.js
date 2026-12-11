/* Perceptual matching of sRGB reference swatches, D65 white point. */
'use strict';
const ColorMatch = (() => {
  function hex(value) {
    const s = String(value ?? '').trim();
    return /^#?[a-f\d]{6}$/i.test(s) ? '#' + s.replace('#', '').toLowerCase() : null;
  }
  function lab(color) {
    const [r,g,b] = color.slice(1).match(/../g).map(pair => {
      const v = parseInt(pair,16)/255;
      return v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4;
    });
    const f = t => t > (6/29)**3 ? Math.cbrt(t) : t/(3*(6/29)**2)+4/29;
    const x = f((.4124564*r+.3575761*g+.1804375*b)/.95047);
    const y = f(.2126729*r+.7151522*g+.072175*b);
    const z = f((.0193339*r+.119192*g+.9503041*b)/1.08883);
    return [116*y-16,500*(x-y),200*(y-z)];
  }
  // CIEDE2000 with unit lightness, chroma and hue weights; angles in degrees.
  function delta([l1,a1,b1],[l2,a2,b2]) {
    const rad = Math.PI/180, cos = h => Math.cos(h*rad), sin = h => Math.sin(h*rad);
    const ratio = c => Math.sqrt(c**7/(c**7+25**7));
    const g = (1-ratio((Math.hypot(a1,b1)+Math.hypot(a2,b2))/2))/2;
    const ap1 = a1*(1+g), ap2 = a2*(1+g);
    const c1 = Math.hypot(ap1,b1), c2 = Math.hypot(ap2,b2), c = (c1+c2)/2;
    const hue = (a,b) => (Math.atan2(b,a)/rad+360)%360;
    const h1 = hue(ap1,b1), h2 = hue(ap2,b2), gap = h2-h1;
    const achromatic = c1*c2 === 0;
    const dh = achromatic ? 0 : gap > 180 ? gap-360 : gap < -180 ? gap+360 : gap;
    const h = achromatic ? h1+h2 : Math.abs(gap)<=180 ? (h1+h2)/2 : (h1+h2+(h1+h2<360 ? 360 : -360))/2;
    const t = 1-.17*cos(h-30)+.24*cos(2*h)+.32*cos(3*h+6)-.20*cos(4*h-63);
    const lightOffset = ((l1+l2)/2-50)**2;
    const L = (l2-l1)/(1+.015*lightOffset/Math.sqrt(20+lightOffset));
    const C = (c2-c1)/(1+.045*c);
    const H = 2*Math.sqrt(c1*c2)*sin(dh/2)/(1+.015*c*t);
    const rotation = -2*ratio(c)*sin(60*Math.exp(-(((h-275)/25)**2)));
    return Math.sqrt(L*L+C*C+H*H+rotation*C*H);
  }
  function rank(entries, target, {brand,type,includeOut}) {
    const ref = lab(target);
    return entries.filter(({spool:s}) => (includeOut || s.current_stock_g>0) &&
      (!brand || s.brand===brand) && (!type || s.type===type))
      .map(({spool, sample}) => ({spool, score:delta(ref,sample)}))
      .sort((a,b) => a.score-b.score || a.spool.color_name.localeCompare(b.spool.color_name) || a.spool.id-b.spool.id);
  }
  return {hex,lab,delta,rank};
})();
if (typeof module !== 'undefined') module.exports = ColorMatch;
