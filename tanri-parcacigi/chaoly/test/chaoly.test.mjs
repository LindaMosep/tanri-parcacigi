import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { bosDurum, katil, ISLER, bakiye, gorunum } from "../cekirdek.mjs";
import { baslat } from "../sunucu.mjs";

const kur = () => { const D = bosDurum(), [a, b] = ["Ali", "Bea"].map(ad => katil(D, { ad }).id); ISLER.esyaEkle(D, a, { ad: "Matkap", birim: "ortak", gunluk: 10, enlem: 13.7563, boylam: 100.5018 }, 1); return { D, a, b, e: D.esyalar[0].id }; };
const kirala = (D, b, e) => { ISLER.kirala(D, b, { id: e, gun: 2 }, 2); return D.kiralar.at(-1).id; };
const adim = (D, kim, id, ...L) => ISLER.kira(D, kim, { id, adim: L[0], not: L[1] }, 3);

test("kira, iade, cikti bonusu; ayni ikiliye 30 gunde bir", () => {
  const { D, a, b, e } = kur(), k = kirala(D, b, e);
  assert.equal(bakiye(D, b), 80); assert.equal(bakiye(D, a), 100);
  adim(D, a, k, "onayla"); adim(D, b, k, "teslimAldim"); adim(D, a, k, "geriGeldi");
  assert.equal(bakiye(D, a), 120);
  ISLER.cikti(D, b, { id: k, cikti: "Raf yaptım" }, 4); assert.equal(bakiye(D, a), 124);
  assert.throws(() => ISLER.cikti(D, b, { id: k, cikti: "bir daha" }, 5));
  const k2 = kirala(D, b, e); adim(D, a, k2, "onayla"); adim(D, b, k2, "teslimAldim"); adim(D, a, k2, "geriGeldi");
  ISLER.cikti(D, b, { id: k2, cikti: "Dolap" }, 6); assert.equal(D.kiralar[1].bonus, 0);
});
test("red ve vazgecmede token geri doner", () => {
  const { D, a, b, e } = kur();
  adim(D, a, kirala(D, b, e), "reddet"); adim(D, b, kirala(D, b, e), "vazgec");
  assert.equal(bakiye(D, b), 100);
});
test("sorunda kimse bedeli kendine alamaz", () => {
  const { D, a, b, e } = kur(), k = kirala(D, b, e);
  adim(D, a, k, "onayla"); adim(D, b, k, "teslimAldim"); adim(D, b, k, "sorunVar", "Bozuk geldi");
  assert.throws(() => adim(D, a, k, "birak")); assert.throws(() => adim(D, b, k, "iadeEt")); assert.throws(() => adim(D, a, k, "geriGeldi"));
  adim(D, a, k, "iadeEt"); assert.equal(bakiye(D, b), 100);
});
test("konum ve adsizlik sizmaz, hesap numarasi yazilamaz, 3 bildirim gizler", () => {
  const { D, a, b } = kur();
  const G = gorunum(D, b, { enlem: 13.76, boylam: 100.6 });
  assert.ok(G.esyalar[0].km >= 10); assert.doesNotMatch(JSON.stringify(G), /100\.5|enlem|ozet/);
  ISLER.paylas(D, a, { tur: "dertlesme", metin: "Yaşamak istemiyorum", adsiz: "on" }, 1);
  const p = gorunum(D, b).paylasimlar[0]; assert.equal(p.yazanAd, "Adsız"); assert.equal(p.kriz, true);
  assert.throws(() => ISLER.paylas(D, a, { tur: "para", metin: "TR12 0006 4000 0011 2345 6789 01" }, 1), /numarası/);
  for (const ad of ["C", "D", "E"]) ISLER.bildir(D, katil(D, { ad }).id, { id: D.paylasimlar[0].id });
  assert.equal(gorunum(D, b).paylasimlar.length, 0);
});
test("sunucu: katilmadan veri yok, yabanci koken yazamaz, yeniden acilinca veri durur", async () => {
  const veri = mkdtempSync(join(tmpdir(), "chaoly-")); let s = await baslat({ port: 0, veri });
  const yaz = (uc, g, ek = {}) => fetch(s.adres + "/api/" + uc, { method: "POST", headers: { "content-type": "application/json", origin: s.adres, ...ek }, body: JSON.stringify(g) });
  assert.equal((await fetch(s.adres + "/api/durum")).status, 401);
  assert.equal((await yaz("katil", { ad: "Ali" }, { origin: "http://kotu.ornek" })).status, 403);
  const r = await yaz("katil", { ad: "Ali" }), cookie = r.headers.get("set-cookie").split(";")[0];
  assert.equal((await yaz("esyaEkle", { ad: "x" }, { cookie })).status, 400);
  assert.equal((await yaz("paylas", { tur: "fikir", metin: "Merhaba" }, { cookie })).status, 200);
  await s.kapat(); s = await baslat({ port: 0, veri });
  const d = await (await fetch(s.adres + "/api/durum", { headers: { cookie } })).json();
  assert.equal(d.paylasimlar.length, 1); assert.equal(d.esyalar.length, 0); await s.kapat();
});
