// node sina.mjs
import assert from 'node:assert/strict';
import { havuz } from './atlama.js';

let kayit = null;
const depo = { oku: () => kayit, yaz: (v) => { kayit = JSON.parse(JSON.stringify(v)); } };
const h = havuz(depo);
const duz = (f, d, n) => { for (let i = 0; i < n; i++) d = f(d); return d; };

// Atlanan sonuc tek tek hesapla ayni.
const tur = (d) => ({ x: (d.x + 7) % 1000 });
for (const n of [0, 1, 2, 999, 1000, 1001, 12345, 5000, 3]) assert.deepEqual(h.simule(tur, { x: 3 }, n), duz(tur, { x: 3 }, n), `n=${n}`);
// Once kuyruk, sonra tur: donem yine dogru yakalanir.
const kuyruk = (d) => ({ x: d.x < 50 ? d.x + 1 : 50 + ((d.x - 49) % 13) });
for (const n of [10, 49, 50, 63, 500, 100000, 77]) assert.deepEqual(h.simule(kuyruk, { x: 0 }, n), duz(kuyruk, { x: 0 }, n), `n=${n}`);
// Tekrar etmeyen blok: kalinan yerden devam.
const artan = (d) => d + 1;
assert.equal(h.simule(artan, 0, 5000), 5000);
assert.equal(h.simule(artan, 0, 6000), 6000);
let p = h.liste().find((x) => x.blok.includes('d + 1') && !x.blok.includes('x'));
assert.equal(p.hesaplanan, 6002); // 2 denetim adimi
assert.equal(p.ikiz, 1);
// Girintisi farkli ayni blok ayni parcaciktir.
h.simule(new Function('return (d) => d + 1')(), 0, 6000);
assert.equal(h.liste().length, 3);
// Milyarlarca adim atlanir.
assert.deepEqual(h.simule(tur, { x: 3 }, 1e12), { x: (3 + 7 * (1e12 % 1000)) % 1000 });
// Dis degisken, rastgele sayi: atlanmaz, hata verir.
const k = 2;
assert.throws(() => h.simule((d) => d + k, 0, 5));
assert.throws(() => h.simule((d) => d + Math.random(), 0, 5));
assert.throws(() => h.simule((d) => { d.x++; }, { x: 0 }, 5), /return/);
// Girdi degistirilmez.
const bas = { x: 1 };
h.simule((d) => { d.x++; return d; }, bas, 10);
assert.deepEqual(bas, { x: 1 });

// Sonraki calistirmada ikiz kayittan gelir.
h.sakla();
const h2 = havuz(depo);
assert.equal(h2.simule(artan, 0, 6000), 6000);
assert.ok(h2.liste()[0].hesaplanan < 1100);
// Bozuk kayit denetimden gecemez, yeniden hesaplanir.
for (const iz of kayit['(d) => d + 1']) iz.noktalar = iz.noktalar.map(([i]) => [i, -1]);
assert.equal(havuz(depo).simule(artan, 0, 6000), 6000);

// Kare kare ilerlerken kucuk noktalar silinmez: denetim hep yapilabilir.
kayit = null;
const h4 = havuz(depo);
for (let n = 1; n <= 300; n++) assert.equal(h4.simule(artan, 0, n), n);
h4.sakla();
assert.ok(kayit['(d) => d + 1'][0].noktalar.some(([i]) => i === 1));

// Donen simulasyonun ikinci seferi yalniz denetim kadar hesaplar.
kayit = null;
const uzun = (d) => (d + 7) % 30011;
const h5 = havuz(depo);
const s5 = h5.simule(uzun, 0, 1e6);
h5.sakla();
const h6 = havuz(depo);
assert.equal(h6.simule(uzun, 0, 1e6), s5);
assert.equal(s5, 7e6 % 30011);
assert.ok(h6.liste()[0].hesaplanan <= 1024);

// Olcum
const agir = (d) => { let x = d.x; for (let i = 0; i < 200; i++) x = (x * 48271) % 2147483647; return { x }; };
const olc = (f) => { const b = performance.now(); f(); return performance.now() - b; };
const h3 = havuz();
const ilk = olc(() => h3.simule(agir, { x: 1 }, 20000)), ikinci = olc(() => h3.simule(agir, { x: 1 }, 20000));
const tek = olc(() => duz(agir, { x: 1 }, 20000));
console.log(`gecti. 20000 adim: duz ${tek.toFixed(1)} ms, ilk ${ilk.toFixed(1)} ms, ikiz ${ikinci.toFixed(2)} ms`);
