#!/usr/bin/env python3
"""Kaynak havuzu: agdaki cihazlarin ekran karti bellegi, RAM'i ve diski.
python3 -I kaynak.py ver AD vram=256 ram=512 disk=1024   AD'in havuza actigi pay (MB); yazilmayan 0
python3 -I kaynak.py durum AD                            AD'in gordugu havuz
Pay veren parcacik 'ag.py ac AD' ile acik olmali. Havuz onbellektir: kapanan cihazdaki veri gider."""
import atexit, base64, ctypes, hashlib, json, os, re, secrets, shutil, sys, tempfile, threading
from collections import OrderedDict
from pathlib import Path

BLOK = 512 * 1024                      # ag iletisi 1 MiB ile sinirli; base64 ile sigar
KATMANLAR = ("vram", "ram", "disk")
MB = 1 << 20
PAYDA = {"ram": 2048 * MB, "vram": 512 * MB, "disk": 1024 * MB}   # cihazin kendine kalan bos yer

class Cuda:
    """NVIDIA surucusuyle ekran karti bellegi. Kart yoksa kurulurken OSError verir."""
    def __init__(self):
        self.l = ctypes.CDLL("libcuda.so.1")
        kart, self.ortam = ctypes.c_int(), ctypes.c_void_p()
        self._("cuInit", 0); self._("cuDeviceGet", ctypes.byref(kart), 0)
        self._("cuDevicePrimaryCtxRetain", ctypes.byref(self.ortam), kart)

    def _(self, ad, *a):
        kod = getattr(self.l, ad)(*a)
        if kod: raise OSError(f"{ad}: CUDA hatası {kod}")

    def bos(self):
        self._("cuCtxSetCurrent", self.ortam)
        b, t = ctypes.c_size_t(), ctypes.c_size_t()
        self._("cuMemGetInfo_v2", ctypes.byref(b), ctypes.byref(t))
        return b.value

    def koy(self, veri):
        self._("cuCtxSetCurrent", self.ortam)
        yer = ctypes.c_uint64()
        self._("cuMemAlloc_v2", ctypes.byref(yer), ctypes.c_size_t(len(veri)))
        try: self._("cuMemcpyHtoD_v2", yer, veri, ctypes.c_size_t(len(veri)))
        except OSError: self._("cuMemFree_v2", yer); raise
        return (yer.value, len(veri))

    def al(self, t):
        self._("cuCtxSetCurrent", self.ortam)
        b = ctypes.create_string_buffer(t[1])
        self._("cuMemcpyDtoH_v2", b, ctypes.c_uint64(t[0]), ctypes.c_size_t(t[1]))
        return b.raw

    def sil(self, t):
        self._("cuCtxSetCurrent", self.ortam)
        self._("cuMemFree_v2", ctypes.c_uint64(t[0]))

def paylar(veri_yolu, ad):
    """Cihazin actigi pay (bayt). Dosya yoksa hepsi 0: kimse bu cihaza bir sey koyamaz."""
    try: d = json.loads((Path(veri_yolu) / "kaynak" / f"{ad}.json").read_text())
    except (OSError, ValueError): d = {}
    return {k: max(0, int(d.get(k + "_mb", 0))) * MB for k in KATMANLAR}

class Depo:
    """Tek cihazin payi. Her blok sahibine aittir; sahibi ve izin verdikleri okur."""
    def __init__(self, veri_yolu, ad):
        self.ad, self.pay, self.kilit = ad, paylar(veri_yolu, ad), threading.Lock()
        self.bloklar, self.dolu, self.cuda, self.yol = {}, dict.fromkeys(KATMANLAR, 0), None, None
        if self.pay["vram"]:
            try: self.cuda = Cuda()
            except OSError: self.pay["vram"] = 0
        if self.pay["disk"]:
            kok = Path(veri_yolu) / "kaynak-depo"; kok.mkdir(parents=True, exist_ok=True)
            self.yol = Path(tempfile.mkdtemp(prefix=ad + "-", dir=kok))
            atexit.register(shutil.rmtree, self.yol, True)   # yalniz bu surecin kendi onbellegi

    def bos(self, katman):
        """Gercekte verilebilecek yer: pay siniri ve cihazin o anki bos yeri, hangisi azsa."""
        kalan = self.pay[katman] - self.dolu[katman]
        if kalan <= 0: return 0
        if katman == "vram": gercek = self.cuda.bos()
        elif katman == "disk": gercek = shutil.disk_usage(self.yol).free
        else: gercek = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) * 1024
        return max(0, min(kalan, gercek - PAYDA[katman]))

    def koy(self, sahip, kimlik, veri, katman, okur=()):
        if not re.fullmatch(r"[0-9a-f]{32}", kimlik) or katman not in KATMANLAR or not 0 < len(veri) <= BLOK:
            raise ValueError("bozuk blok")
        with self.kilit:
            if (sahip, kimlik) in self.bloklar or len(veri) > self.bos(katman): return False
            try:
                if katman == "vram": t = self.cuda.koy(veri)
                elif katman == "ram": t = veri
                else:
                    t = self.yol / secrets.token_hex(16); t.write_bytes(veri)
            except OSError: return False
            self.bloklar[sahip, kimlik] = (katman, t, len(veri), tuple(okur))
            self.dolu[katman] += len(veri)
            return True

    def al(self, isteyen, sahip, kimlik):
        with self.kilit:
            katman, t, _, okur = self.bloklar[sahip, kimlik]
            if isteyen != sahip and isteyen not in okur: raise KeyError(kimlik)
            return self.cuda.al(t) if katman == "vram" else t if katman == "ram" else t.read_bytes()

    def sil(self, sahip, kimlik):
        with self.kilit:
            if (sahip, kimlik) not in self.bloklar: return False
            katman, t, boy, _ = self.bloklar.pop((sahip, kimlik))
            if katman == "vram": self.cuda.sil(t)
            elif katman == "disk": t.unlink(missing_ok=True)
            self.dolu[katman] -= boy
            return True

    def durum(self):
        with self.kilit:
            return {k: {"pay": self.pay[k], "dolu": self.dolu[k], "bos": self.bos(k)} for k in KATMANLAR}

DEPOLAR, _acilis = {}, threading.Lock()

def depo(veri_yolu, ad):
    with _acilis:
        if (str(veri_yolu), ad) not in DEPOLAR: DEPOLAR[str(veri_yolu), ad] = Depo(veri_yolu, ad)
        return DEPOLAR[str(veri_yolu), ad]

def yanit(veri_yolu, ad, isteyen, i):
    """Agdan gelen havuz istegi (ag.py). isteyen TLS kimliginden gelir, iletiden degil."""
    d, ne = depo(veri_yolu, ad), i["ne"]
    if ne == "durum": return d.durum()
    if ne == "koy":
        okur = i.get("okur") or []
        if not isinstance(okur, list) or len(okur) > 32 or not all(isinstance(x, str) for x in okur): raise ValueError("bozuk okur")
        return d.koy(isteyen, i["kimlik"], base64.b64decode(i["veri"], validate=True), i["katman"], okur)
    if ne == "al": return base64.b64encode(d.al(isteyen, i.get("sahip", isteyen), i["kimlik"])).decode()
    if ne == "sil": return d.sil(isteyen, i["kimlik"])
    raise ValueError("bilinmeyen havuz isteği")

class Kaynak:
    """Nesne verisini havuza yerlestirir. ciz() cagrilan nesne bu cihazin ekran kartina tasinir;
    yer yoksa en uzun suredir cizilmeyen nesne RAM'e, komsuya ya da diske iner."""
    def __init__(self, veri_yolu, ad):
        import ag                      # ag.py bu dosyayi iceri alir; dongu olmasin
        self.ag, self.ad, self.veri_yolu = ag, ad, veri_yolu
        self.kendi = depo(veri_yolu, ad)
        self.nesneler = OrderedDict()  # ad -> [{kimlik, yer, katman, oz}]; sondaki en yeni cizilen

    def komsular(self):
        return [h for h in self.ag.uyeler() if h != self.ad]

    def _sor(self, yer, ne, **ek):
        return self.ag.sor(self.ad, yer, {"tur": "kaynak", "ne": ne, **ek})

    def adaylar(self, en_hizli):
        """Hizli olandan yavasa: kendi ekran karti, RAM, disk; sonra komsularin RAM, ekran karti, diski."""
        sira = [(self.ad, k) for k in KATMANLAR] + [(h, k) for k in ("ram", "vram", "disk") for h in self.komsular()]
        izinli = KATMANLAR[KATMANLAR.index(en_hizli):]
        return [(y, k) for y, k in sira if k in izinli]

    def _blok_koy(self, veri, en_hizli, kapali):
        kimlik = secrets.token_hex(16)
        for yer, katman in self.adaylar(en_hizli):
            if yer in kapali: continue
            try:
                if yer == self.ad: oldu = self.kendi.koy(self.ad, kimlik, veri, katman)
                else: oldu = self._sor(yer, "koy", kimlik=kimlik, katman=katman, veri=base64.b64encode(veri).decode())
            except (OSError, ValueError, KeyError): kapali.add(yer); continue
            if oldu: return {"kimlik": kimlik, "yer": yer, "katman": katman, "oz": hashlib.sha256(veri).hexdigest()}
        return None

    def _blok_al(self, b):
        try:
            if b["yer"] == self.ad: veri = self.kendi.al(self.ad, self.ad, b["kimlik"])
            else: veri = base64.b64decode(self._sor(b["yer"], "al", kimlik=b["kimlik"]))
        except KeyError: raise OSError(f"{b['yer']} bloğu artık tutmuyor")
        if hashlib.sha256(veri).hexdigest() != b["oz"]: raise OSError(f"{b['yer']} bozuk veri verdi")
        return veri

    def _blok_sil(self, b):
        try:
            if b["yer"] == self.ad: self.kendi.sil(self.ad, b["kimlik"])
            else: self._sor(b["yer"], "sil", kimlik=b["kimlik"])
        except (OSError, ValueError, KeyError): pass   # kapali cihazin verisi zaten gider

    def koy(self, isim, veri, katman="ram"):
        """Nesneyi en hizli 'katman'dan baslayarak yerlestirir. Sigmazsa hicbir sey degismez."""
        if not veri: raise ValueError("boş nesne")
        yeni, kapali = [], set()
        for i in range(0, len(veri), BLOK):
            b = self._blok_koy(veri[i:i + BLOK], katman, kapali)
            if not b:
                for x in yeni: self._blok_sil(x)
                raise MemoryError("havuzda yer yok")
            yeni.append(b)
        self.sil(isim)
        self.nesneler[isim] = yeni

    def al(self, isim):
        return b"".join(self._blok_al(b) for b in self.nesneler[isim])

    def sil(self, isim):
        for b in self.nesneler.pop(isim, []): self._blok_sil(b)

    def nerede(self, isim):
        s = {}
        for b in self.nesneler[isim]: s[b["yer"], b["katman"]] = s.get((b["yer"], b["katman"]), 0) + 1
        return s

    def _indir(self, haric):
        """En eski cizilen nesnenin ekran kartindaki bloklarini asagi tasir. Tasinacak yoksa False."""
        for isim, L in self.nesneler.items():
            if isim == haric: continue
            tasindi = False
            for n, b in enumerate(L):
                if (b["yer"], b["katman"]) != (self.ad, "vram"): continue
                yeni = self._blok_koy(self._blok_al(b), "ram", set())
                if not yeni: break
                self._blok_sil(b); L[n] = yeni; tasindi = True   # once yeni kopya, sonra eskisi
            if tasindi: return True
        return False

    def ciz(self, isim):
        """Nesnenin tamamini bu cihazin ekran kartina getirir; (adres, boy) listesi doner.
        Sigmazsa None: nesne havuzda kalir, al() ile okunur."""
        L = self.nesneler[isim]
        self.nesneler.move_to_end(isim)
        boy = lambda b: self.kendi.bloklar[self.ad, b["kimlik"]][2]
        for n, b in enumerate(L):
            if (b["yer"], b["katman"]) == (self.ad, "vram"): continue
            veri, kimlik = self._blok_al(b), secrets.token_hex(16)
            while not self.kendi.koy(self.ad, kimlik, veri, "vram"):
                if not self._indir(isim): return None
            self._blok_sil(b)
            L[n] = {**b, "kimlik": kimlik, "yer": self.ad, "katman": "vram"}
        return [(self.kendi.bloklar[self.ad, b["kimlik"]][1][0], boy(b)) for b in L]

def main(a):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import ag
    if len(a) < 2 or a[0] not in ("ver", "durum"): raise SystemExit(__doc__)
    komut, ad, ek = a[0], a[1], a[2:]
    if ad not in ag.uyeler(): raise SystemExit(f"{ad} matriste yok.")
    if komut == "ver":
        if not all(re.fullmatch(r"(vram|ram|disk)=\d{1,7}", x) for x in ek): raise SystemExit(__doc__)
        d = {k + "_mb": int(v) for k, v in (x.split("=") for x in ek)}
        (ag.VERI / "kaynak").mkdir(parents=True, exist_ok=True)
        (ag.VERI / "kaynak" / f"{ad}.json").write_text(json.dumps(d))
        return print(f"{ad} payı yazıldı: {d or 'hepsi 0'}. Açık parçacık yeniden açılınca alır.")
    for h in ag.uyeler():
        try: d = ag.sor(ad, h, {"tur": "kaynak", "ne": "durum"})
        except (OSError, ValueError, KeyError): print(f"{h}: kapalı ya da havuzu bilmiyor"); continue
        print(f"{h}: " + ", ".join(f"{k} {v['dolu'] // MB}/{v['pay'] // MB} MB" for k, v in d.items()))

if __name__ == "__main__":
    main(sys.argv[1:])
