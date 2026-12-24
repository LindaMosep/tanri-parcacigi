// Parcacik = bir kod blogunun (saf adim fonksiyonu) simulasyonu. Kimligi blogun metnidir:
// ayni metin ayni parcacigi (ikizini) bulur. Uc quark: hesap (blogu kosar), hafiza (izler,
// atlanacak noktalar), denetim (hafizaya guvenmeden once blokla karsilastirir).
const PARCACIK = 200, IZ = 32, DENE = 1024, BOYUT = 90000;

export const ayni = (a, b) => {
  if (Object.is(a, b)) return true;
  if (typeof a !== 'object' || typeof b !== 'object' || !a || !b || Array.isArray(a) !== Array.isArray(b)) return false;
  const k = Object.keys(a);
  if (k.length !== Object.keys(b).length) return false;
  for (const x of k) if (!(x in b) || !ayni(a[x], b[x])) return false;
  return true;
};

const metin = (f) => f.toString().split('\n').map((s) => s.trim()).filter(Boolean).join('\n');

// Blok yalniz kendi metninden kurulur: disaridaki degisken, rastgele sayi ve saat gorunmez.
function derle(src) {
  const M = Object.create(null);
  for (const a of Object.getOwnPropertyNames(Math)) if (a !== 'random') M[a] = Math[a];
  try { return new Function('Math', 'Date', 'performance', `'use strict';\nreturn (${src});`)(M); }
  catch { throw new Error('parçacık: blok "(d) => ..." ya da "function ad(d)" biçiminde olmalı.'); }
}

export function havuz(depo = { oku: () => null, yaz: () => {} }) {
  const parcaciklar = new Map(); // blok metni -> parcacik
  let eski = null;
  try { eski = depo.oku(); } catch { /* bozuk kayit */ }

  function bul(f) {
    const src = metin(f);
    let p = parcaciklar.get(src);
    if (p) { p.ikiz++; return p; }
    if (parcaciklar.size >= PARCACIK) parcaciklar.delete(parcaciklar.keys().next().value);
    p = { src, adim: derle(src), izler: [], ikiz: 0, hesaplanan: 0, atlanan: 0 };
    for (const iz of eski?.[src] || []) p.izler.push({ ...iz, noktalar: new Map(iz.noktalar), denendi: false });
    parcaciklar.set(src, p);
    return p;
  }

  // hesap quarki
  const kos = (p, d, n) => {
    for (let i = 0; i < n; i++) {
      d = p.adim(d);
      if (d === undefined) throw new Error('parçacık: blok yeni durumu return etmeli.');
    }
    p.hesaplanan += n;
    return d;
  };

  // denetim quarki: kayittan gelen iz, ilk kullanimda blokla yeniden karsilastirilir.
  function saglam(p, iz) {
    if (iz.denendi) return true;
    const uzak = Math.max(0, ...[...iz.noktalar.keys()].filter((i) => i <= DENE));
    iz.denendi = !uzak || ayni(kos(p, structuredClone(iz.bas), uzak), iz.noktalar.get(uzak));
    return iz.denendi;
  }

  function izBul(p, bas) {
    let k = p.izler.findIndex((z) => ayni(z.bas, bas));
    if (k >= 0 && saglam(p, p.izler[k])) return p.izler[k];
    if (k >= 0) p.izler.splice(k, 1);
    // ayni girdi ayni ciktiyi vermiyorsa atlamak yanlis sonuc uretir: basta yakala
    const bir = kos(p, structuredClone(bas), 1);
    if (!ayni(bir, kos(p, structuredClone(bas), 1))) throw new Error('parçacık: blok aynı girdiye farklı sonuç veriyor, atlanamaz.');
    if (p.izler.length >= IZ) p.izler.shift();
    const iz = { bas: structuredClone(bas), noktalar: new Map(), donem: 0, donemBas: 0, denendi: true };
    p.izler.push(iz);
    return iz;
  }

  // n adim sonraki durum. Atlamalar: kayitli noktadan devam et, donen durumda tur sayisini atla.
  function simule(f, bas, n) {
    if (!Number.isSafeInteger(n) || n < 0) throw new Error('parçacık: adım sayısı 0 ya da büyük tam sayı olmalı.');
    const p = bul(f), iz = izBul(p, bas);
    const hedef = iz.donem && n > iz.donemBas ? iz.donemBas + ((n - iz.donemBas) % iz.donem) : n;
    let i = 0;
    for (const k of iz.noktalar.keys()) if (k <= hedef && k > i) i = k;
    let d = structuredClone(i ? iz.noktalar.get(i) : iz.bas);
    p.atlanan += i + (n - hedef);
    if (i === hedef) return d;
    // Brent: tek bir onceki durumu tutarak tekrar (donem) yakalar.
    let iziBul = structuredClone(d), guc = 1, boy = 0, son = hedef;
    while (i < son) {
      d = kos(p, d, 1); i++; boy++;
      if ((i & (i - 1)) === 0) iz.noktalar.set(i, structuredClone(d));
      if (son !== hedef) continue;
      if (ayni(d, iziBul)) {
        iz.donem = boy; iz.donemBas = i;
        son = i + ((hedef - i) % boy);
        p.atlanan += hedef - son;
      } else if (boy === guc) { iziBul = structuredClone(d); guc *= 2; boy = 0; }
    }
    iz.noktalar.set(i, structuredClone(d)); // donen durumda i, ikinci seferin hedefidir
    // 2'nin kuvvetleri kalir: denetim ve atlama onlara dayanir
    for (const k of iz.noktalar.keys()) { if (iz.noktalar.size <= 64) break; if (!Number.isInteger(Math.log2(k))) iz.noktalar.delete(k); }
    return d;
  }

  // hafiza quarki: JSON'a eksiksiz cevrilebilen izler saklanir, sinir asilinca en eski parcacik dusuyor.
  function sakla() {
    const cikti = { ...eski };
    for (const [src, p] of parcaciklar) {
      const izler = p.izler.map((z) => ({ bas: z.bas, noktalar: [...z.noktalar], donem: z.donem, donemBas: z.donemBas }))
        .filter((z) => { try { return ayni(z, JSON.parse(JSON.stringify(z))); } catch { return false; } });
      delete cikti[src];
      if (izler.length) cikti[src] = izler;
    }
    for (const src of Object.keys(cikti)) { if (JSON.stringify(cikti).length < BOYUT) break; delete cikti[src]; }
    eski = cikti;
    depo.yaz(cikti);
  }

  return {
    simule, sakla,
    liste: () => [...parcaciklar.values()].map(({ src, ikiz, hesaplanan, atlanan }) => ({ blok: src, ikiz, hesaplanan, atlanan })),
  };
}
