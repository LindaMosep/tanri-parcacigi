"use strict";
const $ = id => document.getElementById(id);
// Kullanici yazisi yalniz textContent ile basilir.
const el = (tur, yazi, ...cocuk) => { const e = document.createElement(tur); if (yazi) e.textContent = yazi; e.append(...cocuk.filter(Boolean)); return e; };
let D = null, bolum = "esyalar", son = "";

function soyle(m) { $("mesaj").textContent = m || ""; $("mesaj").hidden = !m; }
async function gonder(uc, g) {
  const r = await fetch("/api/" + uc, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(g) });
  const v = await r.json(); soyle(r.ok ? "" : v.mesaj); return r.ok ? v : null;
}
const dugme = (ad, f) => { const b = el("button", ad); b.type = "button"; b.onclick = f; return b; };
const is = async (uc, g) => { if (await gonder(uc, g)) await yukle(); };

function kutu(ad, ipucu, f) { // tek satirlik form
  const i = el("input"); i.placeholder = ipucu; i.setAttribute("aria-label", ipucu); i.required = true; i.maxLength = 300;
  const form = el("form", "", i, el("button", ad)); form.className = "satir";
  form.onsubmit = e => { e.preventDefault(); f(i.value); }; return form;
}
const DURUM = { istek: "Onay bekliyor", onay: "Onaylandı, teslim bekliyor", teslim: "Kirada", sorun: "Sorun var", bitti: "Bitti", iptal: "İptal" };
const bedel = (n, b) => `${n} ${b === "ortak" ? "ortak birim" : "baht"}`;

function esya(e) {
  const gun = el("input"); gun.type = "number"; gun.min = 1; gun.max = 30; gun.value = 1; gun.setAttribute("aria-label", "Kaç gün");
  return el("li", "", el("h3", e.ad), el("p", `${bedel(e.gunluk, e.birim)} / gün · ${e.benim ? "senin" : e.sahipAd}${e.km && !e.benim ? ` · yaklaşık ${e.km} km` : ""}`), e.aciklama && el("p", e.aciklama),
    e.benim ? el("div", "", el("span", e.kapali ? "Gizli " : e.bosta ? "Yayında " : "Kirada "), dugme(e.kapali ? "Yayınla" : "Gizle", () => is("esyaKapat", { id: e.id })))
      : el("div", "", el("label", "Gün ", gun), dugme("Kirala", () => is("kirala", { id: e.id, gun: gun.value }))));
}
function kira(k) {
  const adim = (ad, a) => dugme(ad, () => is("kira", { id: k.id, adim: a })), s = k.sahibim, d = k.durum;
  const li = el("li", "", el("h3", k.esyaAd), el("p", `${DURUM[d]} · ${k.gun} gün · ${bedel(k.bedel, k.birim)} · ${s ? "kiralayan" : "sahibi"}: ${k.karsi}`),
    k.birim === "baht" && k.acik && el("p", "Ödeme aranızda yapılır; Chaoly ödeme almaz."),
    k.not && el("p", "Sorun: " + k.not), k.cikti && el("p", `Üretilen: ${k.cikti}${k.bonus ? ` · sahibine ${k.bonus} ortak birim bonus` : ""}`));
  const b = el("div", "",
    d === "istek" && s && adim("Onayla", "onayla"), d === "istek" && s && adim("Reddet", "reddet"),
    (d === "onay" || (d === "istek" && !s)) && adim("Vazgeç", "vazgec"),
    d === "onay" && !s && adim("Teslim aldım", "teslimAldim"), d === "teslim" && s && adim("Geri geldi", "geriGeldi"),
    d === "sorun" && !s && adim("Bedeli sahibine bırak", "birak"), d === "sorun" && s && adim("Bedeli iade et", "iadeEt"));
  li.append(b);
  if (d === "teslim") li.append(kutu("Sorun bildir", "Ne oldu?", not => is("kira", { id: k.id, adim: "sorunVar", not })));
  if (d === "bitti" && !s && !k.cikti) li.append(kutu("Yaz", "Bununla ne ürettin?", cikti => is("cikti", { id: k.id, cikti })));
  return li;
}
function yazi(p) {
  return el("li", "", el("h3", `${D.turler[p.tur]}${p.cozuldu ? " · çözüldü" : ""}`), el("p", p.metin), el("p", p.yazanAd),
    p.kriz && el("p", "Yalnız değilsin. Hemen ara: Tayland 1323, Türkiye 112."),
    ...p.cevaplar.map(c => el("blockquote", `${c.yazanAd}: ${c.metin}`)),
    kutu("Cevapla", "Cevabın", metin => is("cevapla", { id: p.id, metin })),
    p.benim ? !p.cozuldu && dugme("Çözüldü", () => is("cozuldu", { id: p.id })) : dugme("Uygunsuz", () => is("bildir", { id: p.id })));
}
const doldur = (id, liste, f, bos) => $(id).replaceChildren(...(liste.length ? liste.map(f) : [el("li", bos)]));

async function yukle(sessiz) {
  const r = await fetch("/api/durum?" + new URLSearchParams({ enlem: $("enlem").value, boylam: $("boylam").value }));
  if (r.status === 401) { $("giris").hidden = false; $("ic").hidden = true; $("ben").textContent = ""; return; }
  const metin = await r.text();
  // Yazi yazilirken liste yenilenip taslak silinmesin.
  if (sessiz && (metin === son || document.activeElement?.closest("ul") || [...document.querySelectorAll("ul input[placeholder]")].some(i => i.value))) return;
  son = metin; D = JSON.parse(metin);
  $("giris").hidden = true; $("ic").hidden = false; $("ben").textContent = `${D.ben.ad} · ${D.ben.bakiye} ortak birim`;
  if (!$("tur").length) $("tur").append(...Object.entries(D.turler).map(([v, a]) => new Option(a, v)));
  doldur("esyaListe", D.esyalar, esya, "Henüz eşya yok. İlkini sen koy.");
  doldur("kiraListe", D.kiralar, kira, "Henüz kiran yok.");
  doldur("yaziListe", D.paylasimlar, yazi, "Henüz paylaşım yok.");
}
function goster(b) { bolum = b; for (const s of document.querySelectorAll("section")) s.hidden = s.id !== b; for (const n of document.querySelectorAll("nav button")) n.setAttribute("aria-current", n.dataset.bolum === b); }

for (const n of document.querySelectorAll("nav button")) n.onclick = () => goster(n.dataset.bolum);
for (const f of document.querySelectorAll("form[data-uc]")) f.onsubmit = async e => {
  e.preventDefault();
  const g = Object.fromEntries(new FormData(f)); if ("konum" in f.dataset) Object.assign(g, { enlem: $("enlem").value, boylam: $("boylam").value });
  const v = await gonder(f.dataset.uc, g); if (!v) return;
  f.reset();
  if (f.dataset.uc === "katil") { $("kod").textContent = `Giriş kodun (bir kez görünür, sakla): ${v.anahtar}`; $("kod").hidden = false; }
  await yukle();
};
$("bul").onclick = () => navigator.geolocation.getCurrentPosition(
  p => { $("enlem").value = p.coords.latitude.toFixed(2); $("boylam").value = p.coords.longitude.toFixed(2); yukle(); },
  () => soyle("Konum alınamadı, elle yaz."));
$("enlem").onchange = $("boylam").onchange = () => yukle();
$("cik").onclick = async () => { await gonder("cik", {}); $("kod").hidden = true; son = ""; await yukle(); };
goster(bolum); yukle(); setInterval(() => yukle(true), 5000);
