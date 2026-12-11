'use strict';
const MatcherPhoto = (() => {
  const rgb = channels => '#' + Array.from(channels, n => n.toString(16).padStart(2,'0')).join('');
  function palette(data) {
    const bins = new Map();
    for (let i=0; i<data.length; i+=4) {
      if (!data[i+3]) continue;
      const [r,g,b] = data.subarray(i,i+3);
      const key = (r>>4)*256+(g>>4)*16+(b>>4);
      const bin = bins.get(key) || {count:0, color:rgb([r,g,b])};
      bin.count++; bins.set(key,bin);
    }
    return [...bins.values()].sort((a,b)=>b.count-a.count).slice(0,6).map(bin=>bin.color);
  }
  function coordinate(position, origin, displaySize, pixels) {
    return Math.max(0, Math.min(pixels-1, Math.floor((position-origin)*pixels/displaySize)));
  }
  function bind(root, select, chip) {
    const canvas = root.querySelector('canvas'), colors = root.querySelector('.photo-colors');
    const picker = root.querySelector('[type=file]');
    let version = 0;
    async function open(file) {
      if (!file) return;
      const job = ++version;
      canvas.hidden = true; canvas.width = canvas.height = 1; colors.replaceChildren();
      if (!['image/png','image/jpeg','image/webp'].includes(file.type) || file.size>12*1024*1024) {
        toast('Choose a PNG, JPEG or WebP up to 12 MiB.', 'err'); return;
      }
      const url = URL.createObjectURL(file);
      try {
        const img = new Image(); img.src = url; await img.decode();
        if (job!==version || !root.isConnected) return;
        if (Math.max(img.width,img.height)>8192 || img.width*img.height>16000000) throw Error('Photo exceeds 8192 pixels per side or 16 megapixels.');
        canvas.width = img.width; canvas.height = img.height;
        canvas.getContext('2d').drawImage(img,0,0);
        const small = document.createElement('canvas'), scale = Math.min(1,96/Math.max(img.width,img.height));
        small.width = Math.max(1,Math.round(img.width*scale)); small.height = Math.max(1,Math.round(img.height*scale));
        const ctx = small.getContext('2d'); ctx.drawImage(img,0,0,small.width,small.height);
        const samples = palette(ctx.getImageData(0,0,small.width,small.height).data);
        colors.innerHTML = samples.map(c=>`<button data-on="sample" data-color="${c}">${chip(c)} ${c}</button>`).join('') || 'No visible colors.';
        wire(colors,{sample:(_,el)=>select(el.dataset.color)}); canvas.hidden = false;
      } catch (err) {
        if (job===version && root.isConnected) toast(err.message || 'Cannot read this photo.', 'err');
      } finally { URL.revokeObjectURL(url); }
    }
    picker.onchange = () => { open(picker.files[0]); picker.value=''; };
    root.ondragover = event => event.preventDefault();
    root.ondrop = event => { event.preventDefault(); open(event.dataTransfer.files[0]); };
    canvas.onclick = event => {
      const rect = canvas.getBoundingClientRect();
      const x = coordinate(event.clientX,rect.left,rect.width,canvas.width);
      const y = coordinate(event.clientY,rect.top,rect.height,canvas.height);
      const data = canvas.getContext('2d').getImageData(x,y,1,1).data;
      if (data[3]) select(rgb(data.subarray(0,3))); else toast('That pixel is transparent.', 'err');
    };
  }
  return {bind,palette,coordinate};
})();
if (typeof module !== 'undefined') module.exports = MatcherPhoto;
