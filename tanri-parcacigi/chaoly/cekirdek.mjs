// Chaoly ortak alaninin kurallari. Dosya ve ag yok: durum nesnesi alir, degistirir.
import { randomBytes, createHash, randomUUID } from "node:crypto";

export const BASLANGIC = 100, BONUS_ORANI = 0.2, PARA_BONUSU = 5, BONUS_ARASI = 30 * 864e5;
export const TURLER = { para: "Parasal sıkıntı", sorun: "Bir sorunum var", fikir: "Fikir tartışalım", dertlesme: "Konuşmak istiyorum" };
export const bosDurum = () => ({ uyeler: [], esyalar: [], kiralar: [], paylasimlar: [], defter: [] });

export class Ret extends Error { constructor(kod, mesaj) { super(mesaj); this.kod = kod; } }
const ret = (kod, m) => { throw new Ret(kod, m); };
const ozet = x => createHash("sha256").update(x).digest("hex");
const yazi = (x, ad, en = 500) => { const s = typeof x === "string" ? x.trim() : ""; if (!s) ret(400, `${ad} boş`); if (s.length > en) ret(413, `${ad} en çok ${en} harf`); return s; };
// Acik yaziya kart ya da hesap numarasi girmesin (dolandiricilik).
const hesapsiz = s => /\bTR\s?\d{2}(\s?\d){10,}|(\d[ -]?){13,}/i.test(s) ? ret(422, "Hesap ya da kart numarası yazma") : s;
const acik = (x, ad, en) => hesapsiz(yazi(x, ad, en));
export const KRIZ = /intihar|kendimi öldür|ölmek isti|yaşamak istemi|kendime zarar|suicid|kill myself|ฆ่าตัวตาย/i;

// Konum yaklasik 1 km'ye yuvarlanir; tam yer hic saklanmaz.
function yer(k) {
  const e = Number(k?.enlem), b = Number(k?.boylam);
  if (k?.enlem === "" || k?.enlem == null || !Number.isFinite(e) || !Number.isFinite(b) || Math.abs(e) > 90 || Math.abs(b) > 180) ret(400, "Konum gerekli");
  return { enlem: Math.round(e * 100) / 100, boylam: Math.round(b * 100) / 100 };
}
export function km(a, b) {
  const r = x => x * Math.PI / 180, h = Math.sin(r(b.enlem - a.enlem) / 2) ** 2 + Math.cos(r(a.enlem)) * Math.cos(r(b.enlem)) * Math.sin(r(b.boylam - a.boylam) / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
}

const uye = (D, id) => D.uyeler.find(u => u.id === id);
export const bakiye = (D, id) => D.defter.reduce((t, k) => t + (k.kime === id ? k.miktar : 0) - (k.kimden === id ? k.miktar : 0), 0);
const aktar = (D, kimden, kime, miktar, neden, zaman) => miktar > 0 && D.defter.push({ kimden, kime, miktar, neden, zaman });

export function katil(D, { ad }, zaman = Date.now()) {
  const a = yazi(ad, "Ad", 40);
  if (D.uyeler.some(u => u.ad.toLocaleLowerCase("tr") === a.toLocaleLowerCase("tr"))) ret(409, "Bu ad alınmış");
  const anahtar = randomBytes(18).toString("base64url"), u = { id: randomUUID(), ad: a, ozet: ozet(anahtar), zaman };
  D.uyeler.push(u); aktar(D, null, u.id, BASLANGIC, "katılım", zaman);
  return { id: u.id, anahtar };
}
export const tani = (D, anahtar) => anahtar ? D.uyeler.find(u => u.ozet === ozet(anahtar)) : undefined;

const KIRADA = ["istek", "onay", "teslim", "sorun"];
const musait = (D, e) => !e.kapali && !D.kiralar.some(k => k.esya === e.id && ["onay", "teslim", "sorun"].includes(k.durum));
const adet = (x, ad, en) => { const n = Number(x); if (!Number.isInteger(n) || n < 1 || n > en) ret(400, `${ad} 1 ile ${en} arasında olmalı`); return n; };

export const ISLER = {
  esyaEkle(D, ben, g, zaman) {
    if (!["ortak", "baht"].includes(g.birim)) ret(400, "Ortak birim ya da baht seç");
    D.esyalar.push({ id: randomUUID(), sahip: ben, ad: acik(g.ad, "Eşya adı", 60), aciklama: g.aciklama ? acik(g.aciklama, "Açıklama") : "", birim: g.birim, gunluk: adet(g.gunluk, "Günlük bedel", 100000), konum: yer(g), zaman });
  },
  esyaKapat(D, ben, g) { const e = D.esyalar.find(x => x.id === g.id && x.sahip === ben) || ret(404, "Eşya yok"); e.kapali = !e.kapali; },
  kirala(D, ben, g, zaman) {
    const e = D.esyalar.find(x => x.id === g.id) || ret(404, "Eşya yok"), gun = adet(g.gun, "Gün", 30);
    if (e.sahip === ben) ret(400, "Kendi eşyan"); if (!musait(D, e)) ret(409, "Şu an müsait değil");
    if (D.kiralar.some(k => k.esya === e.id && k.kiraci === ben && k.durum === "istek")) ret(409, "İsteğin zaten bekliyor");
    const k = { id: randomUUID(), esya: e.id, sahip: e.sahip, kiraci: ben, gun, birim: e.birim, bedel: gun * e.gunluk, durum: "istek", zaman };
    if (k.birim === "ortak") { if (bakiye(D, ben) < k.bedel) ret(409, "Ortak birim yetmiyor"); aktar(D, ben, k.id, k.bedel, "emanet", zaman); } // bedel emanette bekler
    D.kiralar.push(k);
  },
  kira(D, ben, g, zaman) {
    const k = D.kiralar.find(x => x.id === g.id && (x.sahip === ben || x.kiraci === ben)) || ret(404, "Kira yok");
    const sahip = k.sahip === ben, ode = (kime, neden) => k.birim === "ortak" && aktar(D, k.id, kime, k.bedel, neden, zaman);
    const gec = (durum, olur) => { if (!olur) ret(409, "Bu adım şu an yapılamaz"); k.durum = durum; };
    switch (g.adim) {
      case "onayla": if (!D.esyalar.some(e => e.id === k.esya && musait(D, e))) ret(409, "Eşya müsait değil"); gec("onay", sahip && k.durum === "istek"); break;
      case "reddet": gec("iptal", sahip && k.durum === "istek"); ode(k.kiraci, "geri"); break;
      case "vazgec": gec("iptal", k.durum === "onay" || (!sahip && k.durum === "istek")); ode(k.kiraci, "geri"); break;
      case "teslimAldim": gec("teslim", !sahip && k.durum === "onay"); break;
      case "geriGeldi": gec("bitti", sahip && k.durum === "teslim"); ode(k.sahip, "kira"); break;
      case "sorunVar": gec("sorun", k.durum === "teslim"); k.not = acik(g.not, "Sorun", 300); break;
      // Anlasmazlikta kimse kendine odeyemez: kiraci sahibine birakir ya da sahip kiraciya iade eder.
      case "birak": gec("bitti", !sahip && k.durum === "sorun"); ode(k.sahip, "kira"); break;
      case "iadeEt": gec("iptal", sahip && k.durum === "sorun"); ode(k.kiraci, "geri"); break;
      default: ret(400, "Bilinmeyen adım");
    }
  },
  // Kiralayan esyayla bir sey urettiyse sahibi bonus kazanir. Iki hesapla birim basilmasin diye ayni ikiliye 30 gunde bir.
  cikti(D, ben, g, zaman) {
    const k = D.kiralar.find(x => x.id === g.id && x.kiraci === ben && x.durum === "bitti") || ret(404, "Bitmiş kira yok");
    if (k.cikti) ret(409, "Zaten yazdın");
    k.cikti = acik(g.cikti, "Çıktı", 300);
    const yakin = D.kiralar.some(x => x.sahip === k.sahip && x.kiraci === ben && x.bonusZamani && zaman - x.bonusZamani < BONUS_ARASI);
    k.bonus = yakin ? 0 : k.birim === "ortak" ? Math.ceil(k.bedel * BONUS_ORANI) : PARA_BONUSU;
    if (k.bonus) { k.bonusZamani = zaman; aktar(D, null, k.sahip, k.bonus, "bonus", zaman); }
  },
  paylas(D, ben, g, zaman) {
    if (!Object.hasOwn(TURLER, g.tur)) ret(400, "Tür seç");
    D.paylasimlar.push({ id: randomUUID(), yazan: ben, tur: g.tur, metin: acik(g.metin, "Yazı", 1000), adsiz: !!g.adsiz, cevaplar: [], bildiren: [], zaman });
  },
  cevapla(D, ben, g, zaman) {
    const p = D.paylasimlar.find(x => x.id === g.id) || ret(404, "Yazı yok");
    p.cevaplar.push({ yazan: ben, metin: acik(g.metin, "Cevap", 1000), zaman });
  },
  cozuldu(D, ben, g) { const p = D.paylasimlar.find(x => x.id === g.id && x.yazan === ben) || ret(404, "Yazı yok"); p.cozuldu = true; },
  bildir(D, ben, g) { const p = D.paylasimlar.find(x => x.id === g.id) || ret(404, "Yazı yok"); if (!p.bildiren.includes(ben)) p.bildiren.push(ben); },
};

// Uyenin gorecegi hal: baskasinin konumu ve anahtar ozeti hic cikmaz.
export function gorunum(D, ben, konum) {
  const ad = id => uye(D, id)?.ad || "?";
  let burasi; try { burasi = yer(konum); } catch { /* konumsuz liste */ }
  const uzak = e => burasi ? Math.max(1, Math.ceil(km(burasi, e.konum))) : null;
  return {
    ben: { id: ben, ad: ad(ben), bakiye: bakiye(D, ben) }, turler: TURLER,
    esyalar: D.esyalar.filter(e => e.sahip === ben || musait(D, e)).map(e => ({ id: e.id, ad: e.ad, aciklama: e.aciklama, birim: e.birim, gunluk: e.gunluk, sahipAd: ad(e.sahip), benim: e.sahip === ben, kapali: !!e.kapali, bosta: musait(D, e), km: uzak(e) }))
      .sort((a, b) => (a.km ?? 1e9) - (b.km ?? 1e9)),
    kiralar: D.kiralar.filter(k => k.sahip === ben || k.kiraci === ben).map(k => ({ id: k.id, esyaAd: D.esyalar.find(e => e.id === k.esya)?.ad, sahibim: k.sahip === ben, karsi: ad(k.sahip === ben ? k.kiraci : k.sahip), gun: k.gun, bedel: k.bedel, birim: k.birim, durum: k.durum, acik: KIRADA.includes(k.durum), not: k.not, cikti: k.cikti, bonus: k.bonus })).reverse(),
    paylasimlar: D.paylasimlar.filter(p => p.bildiren.length < 3 && !p.bildiren.includes(ben)).map(p => ({ id: p.id, tur: p.tur, metin: p.metin, yazanAd: p.adsiz ? "Adsız" : ad(p.yazan), benim: p.yazan === ben, cozuldu: !!p.cozuldu, kriz: KRIZ.test(p.metin),
      cevaplar: p.cevaplar.map(c => ({ yazanAd: p.adsiz && c.yazan === p.yazan ? "Adsız" : ad(c.yazan), metin: c.metin })) })).reverse(),
  };
}
