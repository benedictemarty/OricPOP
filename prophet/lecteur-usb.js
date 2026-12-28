// ── USB drive of the LOCI (storage « 1: ») ───────────────────────────────
// ?usb=<file.zip>, or, for a tape opened from a Prophet package (/files/<id>/<n>/x.tap),
// the .zip of that package: unpacked into /usb before main(), then --loci-usb.
// No .zip in the package: nothing changes. In memory only: rebuilt at each load, writes are lost.
var LOCI_USB_DIR = '/usb';
var urlUsb = new URLSearchParams(location.search).get('usb') || '';
function usbUrl(){
  if (urlUsb) return Promise.resolve(urlUsb);
  var m = /^\/files\/([^\/]+)\/\d+\//.exec(urlMedia);
  if (!m) return Promise.resolve('');
  return fetch('/app/' + m[1], { headers: { Accept: 'application/json' } })
    .then(function(r){ return r.ok ? r.json() : null; }).then(function(p){
      var files = (p && p.versions && p.versions[0] && p.versions[0].files) || [];
      for (var i = 0; i < files.length; i++) if (/\.zip$/i.test(files[i].name))
        return '/files/' + m[1] + '/' + i + '/' + encodeURIComponent(files[i].name);
      return '';
    });
}
// Entries of a ZIP archive (stored or deflate; no ZIP64, no encryption): [{name, data}]
function unzip(buf){
  var v = new DataView(buf), u8 = new Uint8Array(buf), e = buf.byteLength - 22, out = [];
  while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) return Promise.reject(new Error('not a ZIP archive'));
  var n = v.getUint16(e + 10, true), p = v.getUint32(e + 16, true);
  for (var i = 0; i < n; i++) {
    if (v.getUint32(p, true) !== 0x02014b50) return Promise.reject(new Error('damaged ZIP directory'));
    var method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true);
    var name = new TextDecoder().decode(u8.subarray(p + 46, p + 46 + nl)), h = v.getUint32(p + 42, true);
    p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
    if (/\/$/.test(name) || name.split('/').indexOf('..') >= 0) continue;
    if (method !== 0 && method !== 8) return Promise.reject(new Error('ZIP method ' + method + ': ' + name));
    var d = h + 30 + v.getUint16(h + 26, true) + v.getUint16(h + 28, true);
    out.push({ name: name, method: method, raw: u8.subarray(d, d + size) });
  }
  return Promise.all(out.map(function(f){
    if (f.method === 0) return { name: f.name, data: f.raw };
    return new Response(new Blob([f.raw]).stream().pipeThrough(new DecompressionStream('deflate-raw')))
      .arrayBuffer().then(function(b){ return { name: f.name, data: new Uint8Array(b) }; });
  }));
}
function usbMount(done){
  usbUrl().then(function(url){
    if (!url) return;
    return fetch(url).then(function(r){ if(!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(unzip).then(function(files){
        try{ FS.mkdir(LOCI_USB_DIR); }catch(e){}
        files.forEach(function(f){
          var dir = LOCI_USB_DIR;
          f.name.split('/').slice(0, -1).forEach(function(d){ dir += '/' + d; try{ FS.mkdir(dir); }catch(e){} });
          FS.writeFile(LOCI_USB_DIR + '/' + f.name, f.data);
        });
        // The simulated modem would take USB port 1 and push the drive to « 2: »: removed.
        for (var o of ['--serial', '--serial-buffer']) { var k = args.indexOf(o); if (k >= 0) args.splice(k, 2); }
        modem = false;
        args.push('--loci-usb', LOCI_USB_DIR);
        console.log('LOCI USB drive: ' + files.length + ' files');
      });
  }).catch(function(e){ console.warn('LOCI USB drive:', e); }).then(done);
}
