/* Lens calculator in guides/choose-camera-lens.html (thin-lens formulas) */
document.querySelectorAll('[data-calc="lens"]').forEach(form => {
  const tr = form.closest('[lang]').lang === 'tr';
  const fmt = (v, d) => v.toLocaleString(tr ? 'tr-TR' : 'en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const put = (k, s) => { form.querySelector(`[data-out="${k}"]`).textContent = s; };
  const run = () => {
    const [fov, def, px, pp, wd, n] = ['fov', 'def', 'px', 'pp', 'wd', 'n'].map(k => parseFloat(form.elements[k].value));
    if (![fov, def, px, pp, wd, n].every(v => v > 0)) {
      ['dp', 'mm', 'f', 'dof', 'air'].forEach(k => put(k, '–'));
      put('note', tr ? 'Bütün alanlara sıfırdan büyük bir sayı girin.' : 'Enter a number above zero in every field.');
      return;
    }
    const mm = fov / px, m = px * pp / 1000 / fov, dp = def / mm, air = 2.44 * 0.55 * n * (1 + m) / pp;
    put('dp', fmt(dp, 1));
    put('mm', fmt(mm, 3) + ' mm');
    put('f', fmt(wd * m / (1 + m), 1) + ' mm');
    put('dof', fmt(2 * n * pp / 1000 * (1 + m) / (m * m), 1) + ' mm');
    put('air', fmt(air, 1) + (tr ? ' piksel' : ' pixels'));
    const need = Math.ceil(fov / def * 3 - 1e-9);
    put('note', dp < 3 ? (tr ? `Kusura 3 pikselden az düşüyor. En az ${fmt(need, 0)} yatay piksel gerekir.` : `Fewer than 3 pixels on the defect. You need at least ${fmt(need, 0)} horizontal pixels.`)
      : air > 4 ? (tr ? 'Diyafram çok kısık: kırınım görüntüyü yumuşatır.' : 'The aperture is very small: diffraction softens the image.')
      : (tr ? 'Kusura en az 3 piksel düşüyor.' : 'At least 3 pixels cover the defect.'));
  };
  form.addEventListener('input', run);
  run();
});

/* Shared wiring: numbers in the page language, one output element per name */
function calcForm(name, run) {
  document.querySelectorAll(`[data-calc="${name}"]`).forEach(form => {
    const tr = form.closest('[lang]').lang === 'tr';
    const fmt = (v, d) => v.toLocaleString(tr ? 'tr-TR' : 'en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
    const go = () => {
      const out = run(k => form.elements[k].value.trim(), tr, fmt);
      form.querySelectorAll('[data-out]').forEach(e => { e.textContent = out[e.dataset.out] || '–'; });
    };
    form.addEventListener('input', go);
    go();
  });
}

/* Subnet calculator in guides/camera-network-subnet.html */
calcForm('ip', (v, tr, fmt) => {
  const num = s => /^\d{1,3}(\.\d{1,3}){3}$/.test(s) && s.split('.').every(x => x <= 255) ? s.split('.').reduce((a, x) => a * 256 + +x, 0) : null;
  const dot = n => [24, 16, 8, 0].map(b => Math.floor(n / 2 ** b) % 256).join('.');
  const a = num(v('a')), b = num(v('b')), p = Number(v('p'));
  if (a === null || v('p') === '' || !Number.isInteger(p) || p < 1 || p > 30) return { note: tr ? 'Geçerli bir adres ve 1 ile 30 arasında bir ön ek girin.' : 'Enter a valid address and a prefix from 1 to 30.' };
  const size = 2 ** (32 - p), net = Math.floor(a / size) * size, other = b === null ? null : Math.floor(b / size) * size;
  const edge = a === net || a === net + size - 1;
  return {
    net: dot(net) + '/' + p, first: dot(net + 1), last: dot(net + size - 2), bc: dot(net + size - 1), n: fmt(size - 2, 0), mask: dot(2 ** 32 - size),
    note: edge ? (tr ? 'Bu adres bir cihaza verilemez: ağın kendisi ya da yayın adresi.' : 'This address cannot be given to a device: it is the network or broadcast address.')
      : other === null ? (tr ? 'İkinci adres geçerli değil.' : 'The second address is not valid.')
      : other === net ? (tr ? 'Aynı ağdalar, doğrudan konuşurlar.' : 'They are on the same network and talk directly.')
      : (tr ? `İkinci cihaz ${dot(other)}/${p} ağında. Araya yönlendirici gerekir.` : `The second device is on ${dot(other)}/${p}. A router is needed in between.`)
  };
});

/* Bandwidth calculator in guides/gige-camera-setup.html: 1 Gbit/s, 36 bytes of IP/UDP/GVSP and 38 bytes of Ethernet overhead per packet */
calcForm('gige', (v, tr, fmt) => {
  const [w, h, bit, fps, cam, mtu] = ['w', 'h', 'bit', 'fps', 'cam', 'mtu'].map(k => parseFloat(v(k)));
  if (![w, h, bit, fps, cam].every(x => x > 0) || !(mtu >= 576 && mtu <= 9216)) return { note: tr ? 'Sıfırdan büyük sayılar ve 576 ile 9216 arasında bir paket boyu girin.' : 'Enter numbers above zero and a packet size from 576 to 9216.' };
  const eff = (mtu - 36) / (mtu + 38), one = w * h * bit / 1e6, need = one * fps * cam / eff, max = 1000 * eff / (one * cam), use = need / 10;
  return {
    mb: fmt(need, 0) + ' Mbit/s', max: fmt(max, 1) + (tr ? ' kare/sn' : ' fps'), use: tr ? '%' + fmt(use, 0) : fmt(use, 0) + '%',
    note: use > 100 ? (tr ? '1 gigabit kabloya sığmıyor.' : 'It does not fit in a 1-gigabit cable.') : use > 85 ? (tr ? 'Sığıyor, ama pay çok az.' : 'It fits, but with very little margin.') : (tr ? '1 gigabit kabloya payıyla sığıyor.' : 'It fits in a 1-gigabit cable with margin.')
  };
});
