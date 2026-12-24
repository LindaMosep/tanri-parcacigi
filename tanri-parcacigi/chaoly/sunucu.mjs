// Chaoly ortak alani. node sunucu.mjs -> http://127.0.0.1:8730  Yalniz bu bilgisayari dinler.
import http from "node:http";
import { existsSync, mkdirSync, readFileSync, realpathSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { bosDurum, katil, tani, gorunum, ISLER, Ret } from "./cekirdek.mjs";

const TUR = { html: "text/html", css: "text/css", js: "text/javascript", ttf: "font/ttf" };
const YUZ = join(import.meta.dirname, "yuz"), YAZI = join(import.meta.dirname, "../../yazi-kurali/Lexend.ttf");
const H = { "x-content-type-options": "nosniff", "cache-control": "no-store", "referrer-policy": "no-referrer",
  "content-security-policy": "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'self' http://127.0.0.1:*; base-uri 'none'; form-action 'none'" };

export function baslat({ port = 8730, veri = process.env.CHAOLY_VERI || join(import.meta.dirname, "veri") } = {}) {
  mkdirSync(veri, { recursive: true, mode: 0o700 });
  const dosyaYolu = join(veri, "durum.json");
  let D = existsSync(dosyaYolu) ? JSON.parse(readFileSync(dosyaYolu, "utf8")) : bosDurum(), P = port;
  const sakla = () => { writeFileSync(dosyaYolu + ".yeni", JSON.stringify(D), { mode: 0o600 }); renameSync(dosyaYolu + ".yeni", dosyaYolu); };
  const son = (res, kod, v, ek) => { res.writeHead(kod, { ...H, "content-type": "application/json; charset=utf-8", ...ek }); res.end(JSON.stringify(v)); };

  function isle(req, res, govde) {
    const adresler = [`127.0.0.1:${P}`, `localhost:${P}`];
    if (!adresler.includes(req.headers.host)) return son(res, 403, { mesaj: "İzin yok" });
    const u = new URL(req.url, "http://x");
    if (req.method === "GET") {
      const ad = u.pathname === "/" ? "index.html" : u.pathname.slice(1);
      if (["index.html", "stil.css", "uygulama.js"].includes(ad) || (ad === "Lexend.ttf" && existsSync(YAZI))) {
        res.writeHead(200, { ...H, "content-type": TUR[ad.split(".").pop()] + (ad.endsWith("ttf") ? "" : "; charset=utf-8") });
        return res.end(readFileSync(ad === "Lexend.ttf" ? YAZI : join(YUZ, ad)));
      }
    }
    const anahtar = /(?:^|; )chaoly=([\w-]+)/.exec(req.headers.cookie || "")?.[1], ben = tani(D, anahtar);
    const cerez = (a, omur = 31536000) => ({ "set-cookie": `chaoly=${a}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${omur}` });
    if (req.method === "GET" && u.pathname === "/api/durum") return ben ? son(res, 200, gorunum(D, ben.id, Object.fromEntries(u.searchParams))) : son(res, 401, { mesaj: "Önce katıl" });
    if (req.method !== "POST") return son(res, 404, { mesaj: "Yok" });
    if (req.headers.origin !== `http://${req.headers.host}` || !/^application\/json/.test(req.headers["content-type"] || "")) return son(res, 403, { mesaj: "İzin yok" });
    let g; try { g = JSON.parse(govde); } catch { /* asagida */ }
    if (!g || typeof g !== "object") return son(res, 400, { mesaj: "Bozuk istek" });
    if (u.pathname === "/api/katil") { const r = katil(D, g); sakla(); return son(res, 200, { anahtar: r.anahtar }, cerez(r.anahtar)); }
    if (u.pathname === "/api/gir") return tani(D, String(g.anahtar || "")) ? son(res, 200, {}, cerez(g.anahtar)) : son(res, 401, { mesaj: "Kod tanınmadı" });
    if (u.pathname === "/api/cik") return son(res, 200, {}, cerez("", 0));
    if (!ben) return son(res, 401, { mesaj: "Önce katıl" });
    const ad = u.pathname.slice(5); if (!Object.hasOwn(ISLER, ad)) return son(res, 404, { mesaj: "Yok" });
    const once = JSON.stringify(D);
    try { ISLER[ad](D, ben.id, g, Date.now()); sakla(); } catch (e) { D = JSON.parse(once); throw e; } // yarim is kalmasin
    return son(res, 200, {});
  }
  const s = http.createServer((req, res) => {
    const p = []; let n = 0;
    req.on("data", c => { n += c.length; if (n > 8192) req.destroy(); else p.push(c); });
    req.on("end", () => { try { isle(req, res, Buffer.concat(p)); } catch (e) { if (e instanceof Ret) son(res, e.kod, { mesaj: e.message }); else { console.error(e); son(res, 500, { mesaj: "Hata" }); } } });
  });
  return new Promise((ok, red) => s.once("error", red).listen(port, "127.0.0.1", () => { P = s.address().port; ok({ adres: `http://127.0.0.1:${P}`, kapat: () => new Promise(r => { s.close(r); s.closeAllConnections(); }) }); }));
}
if (process.argv[1] && realpathSync(process.argv[1]) === import.meta.filename) baslat().then(s => console.log("chaoly " + s.adres));
