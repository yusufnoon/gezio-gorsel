import os, sys, base64
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]
OUT = sys.argv[2]
F = REPO + "/sablon/font/"
LOGO = "data:image/png;base64," + base64.b64encode(open(REPO + "/sablon/logo/gezio_bilet_yatay_koyu_zemin.png", "rb").read()).decode()

CSS = """
@font-face{font-family:BG;src:url(file://%sBricolageGrotesque.ttf);font-weight:200 800}
@font-face{font-family:IN;src:url(file://%sInterDisplay-Medium.otf);font-weight:500}
@font-face{font-family:IN;src:url(file://%sInterDisplay-SemiBold.otf);font-weight:600}
@font-face{font-family:IN;src:url(file://%sInterDisplay-Bold.otf);font-weight:700}
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;overflow:hidden;font-family:IN;color:#fff;
 background:radial-gradient(900px 700px at 85%% 12%%,#4C86FF 0%%,rgba(76,134,255,0) 70%%),radial-gradient(900px 800px at 5%% 95%%,#173BA6 0%%,rgba(23,59,166,0) 70%%),linear-gradient(170deg,#2B63E6 0%%,#2557D6 45%%,#1E48BC 100%%)}
.logo{position:absolute;left:84px;top:250px;height:104px}
.say{position:absolute;right:90px;top:276px;font:700 34px IN;background:rgba(255,255,255,.16);border:2px solid rgba(255,255,255,.28);padding:12px 26px;border-radius:40px}
h1{font:800 92px/1.04 BG;letter-spacing:-2px}
h1 b{color:#FFB13D;font-weight:800}
.ic{position:absolute;left:90px;right:90px;top:410px;height:1050px;display:flex;flex-direction:column;justify-content:center;gap:62px}
.kart{position:relative;background:#fff;border-radius:56px;color:#0E1628;box-shadow:0 30px 70px rgba(8,22,70,.35);padding:54px}
p.alt{font:500 46px/1.32 IN;color:rgba(255,255,255,.94)}
p.alt b{font-weight:700;color:#fff}
.nokta{position:absolute;left:0;right:0;top:1500px;display:flex;justify-content:center;gap:16px}
.nokta i{width:18px;height:18px;border-radius:50%%;background:rgba(255,255,255,.35)}
.nokta i.a{width:54px;background:#FFB13D}
.satir{display:flex;align-items:center;gap:28px;font:600 44px/1.2 IN;padding:26px 0;border-bottom:2px solid #EEF1F7}
.satir:last-child{border-bottom:0}
.tik{flex:0 0 76px;height:76px;border-radius:50%%;background:#E9F8EF;display:flex;align-items:center;justify-content:center}
.no{flex:0 0 76px;height:76px;border-radius:50%%;background:#2557D6;color:#fff;font:800 40px BG;display:flex;align-items:center;justify-content:center}
.rota{display:flex;align-items:center;justify-content:space-between;background:#F3F6FD;border-radius:30px;padding:26px 34px;margin-bottom:20px;font:700 44px BG;color:#0E1628}
.rota:last-child{margin-bottom:0}
.rota span.g{color:#8A93A8;font:600 34px IN}
.hap{display:inline-block;background:#FE8C01;color:#fff;font:800 40px BG;padding:16px 34px;border-radius:40px}
.konfeti i{position:absolute;border-radius:50%%}
""" % (F, F, F, F)

UCAK = '<svg width="54" height="54" viewBox="0 0 24 24"><path d="M21 15.5v-2l-8-5V3.2a1.5 1.5 0 0 0-3 0v5.3l-8 5v2l8-2.5V18l-2 1.5V21l3.5-1 3.5 1v-1.5L13 18v-5z" fill="#FE8C01" transform="rotate(90 12 12)"/></svg>'
TIK = '<svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="#19B36B" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 12.5l5 5L19.5 7"/></svg>'

def sayfa(i, n, h1, govde):
    nokta = "".join('<i class="%s"></i>' % ("a" if k == i else "") for k in range(n)) if n > 1 else ""
    return '<html><head><meta charset="utf-8"><style>%s</style></head><body><img class="logo" src="%s">%s<div class="ic"><h1>%s</h1>%s</div><div class="nokta">%s</div></body></html>' % (
        CSS, LOGO, ('<div class="say">%d / %d</div>' % (i + 1, n)) if n > 1 else "", h1, govde, nokta)

def rotalar():
    r = [("İstanbul", "Tokyo"), ("Antalya", "Kopenhag"), ("Ankara", "Dubai")]
    return "".join('<div class="rota"><span>%s</span>%s<span>%s</span></div>' % (a, UCAK, b) for a, b in r)

S = {}
# ---------- NASIL ÇALIŞIR ----------
S["nasil_1"] = sayfa(0, 3, "Her gün <b>yüzlerce rotanın</b> fiyatını takip ediyoruz",
    '<div class="kart">%s</div><p class="alt">Yakın, uzak, vizeli, vizesiz. <b>Türkiye çıkışlı</b> uçuşlara her gün bakıyoruz.</p>' % rotalar())
S["nasil_2"] = sayfa(1, 3, "Bulduğumuz her fiyatı <b>tek tek kontrol ediyoruz</b>",
    '<div class="kart">'
    '<div class="satir"><div class="tik">%s</div>Bilet gerçekten satışta mı?</div>'
    '<div class="satir"><div class="tik">%s</div>Ayın en ucuz günlerinden mi?</div>'
    '<div class="satir"><div class="tik">%s</div>Bagaj, aktarma, vize net mi?</div>'
    '</div><p class="alt">Emin olmadığımız fiyatı <b>paylaşmıyoruz.</b></p>' % (TIK, TIK, TIK))
S["nasil_3"] = sayfa(2, 3, "Sadece <b>gerçekten ucuz</b> olanı paylaşıyoruz",
    '<div class="kart">'
    '<div class="satir"><div class="no">1</div>Fırsatı burada görürsün</div>'
    '<div class="satir"><div class="no">2</div>Link WhatsApp kanalımızda</div>'
    '<div class="satir"><div class="no">3</div>Bileti doğrudan siteden alırsın</div>'
    '</div><p class="alt"><b>Bilet satmıyoruz.</b> Biz buluruz, sen takip etmeyi unutma.</p>')

# ---------- 1.000 ----------
KONF = '<div class="konfeti">' + "".join(
    '<i style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;background:%s"></i>' % t for t in [
        (60, 55, 26, 26, "#FE8C01"), (800, 70, 20, 20, "#2557D6"), (835, 150, 30, 30, "#FFB13D"), (120, 150, 18, 18, "#19B36B"),
        (415, 35, 16, 16, "#19B36B"), (840, 240, 22, 22, "#FE8C01"), (50, 235, 18, 18, "#2557D6"), (640, 40, 16, 16, "#2557D6")]) + '</div>'
S["bin_1"] = sayfa(0, 2, "Hedefimiz <b>1.000 takipçi</b>",
    '<div class="kart" style="height:480px;text-align:center"><div style="font:800 250px/1 BG;color:#2557D6;letter-spacing:-8px;margin-top:38px">1.000</div><div style="font:600 46px IN;color:#5B6478;margin-top:18px">takipçide Instagram kanalımız açılıyor' + KONF + '</div></div>' +
    '<p class="alt">Kanal açılınca fırsatlar <b>önce oraya</b> düşecek.</p>')
S["bin_2"] = sayfa(1, 2, "Tüm kampanyalara <b>çok daha hızlı</b> ulaşacaksınız",
    '<div class="kart">'
    '<div class="satir"><div class="tik">%s</div>Havayolu kampanyaları</div>'
    '<div class="satir"><div class="tik">%s</div>Günün en ucuz biletleri</div>'
    '<div class="satir"><div class="tik">%s</div>Linkler tek dokunuşla</div>'
    '</div><p class="alt" style="text-align:center"><span class="hap">Takip etmeyi unutma</span></p>' % (TIK, TIK, TIK))

# ---------- KANAL ----------
WA = '<svg width="92" height="92" viewBox="0 0 24 24"><circle cx="12" cy="12" r="12" fill="#25D366"/><path d="M6.500 7.500h11a1.200 1.200 0 0 1 1.200 1.200v6a1.200 1.200 0 0 1-1.200 1.200h-5.500l-3.200 2.600v-2.600h-2.300a1.200 1.200 0 0 1-1.200-1.200v-6a1.200 1.200 0 0 1 1.200-1.200z" fill="#fff"/><circle cx="9" cy="11.700" r="1" fill="#25D366"/><circle cx="12" cy="11.700" r="1" fill="#25D366"/><circle cx="15" cy="11.700" r="1" fill="#25D366"/></svg>'
S["kanal_1"] = sayfa(0, 2, "Bilet linkleri <b>WhatsApp kanalımızda</b>",
    '<div class="kart"><div style="display:flex;align-items:center;gap:30px">%s<div><div style="font:800 54px BG">Gezio Fırsatlar</div><div style="font:600 36px IN;color:#5B6478;margin-top:6px">WhatsApp kanalı</div></div></div>'
    '<div style="background:#F3F6FD;border-radius:30px;padding:34px;margin-top:40px;font:600 40px/1.35 IN">Paylaştığımız her fırsatın linki burada. Dokun, doğrudan bilete git.</div></div>'
    '<p class="alt">Ücretsiz. Numaran <b>diğer takipçilere görünmez.</b></p>' % WA)
S["kanal_2"] = sayfa(1, 2, "Kanala <b>3 dokunuşta</b> katıl",
    '<div class="kart">'
    '<div class="satir"><div class="no">1</div>Profilimizdeki linke dokun</div>'
    '<div class="satir"><div class="no">2</div>"Kanalı takip et"e bas</div>'
    '<div class="satir"><div class="no">3</div>Zili aç, fırsatı kaçırma</div>'
    '</div><p class="alt">Ucuz bilet hızlı tükenir. <b>İlk gören alır.</b></p>')

# ---------- KAPAKLAR ----------
IK = {
 "kapak_nasil": '<circle cx="92" cy="92" r="52"/><path d="M130 130l44 44"/><path d="M68 93l17 17 31-34" stroke="#FFB13D"/>',
 "kapak_vizesiz": '<rect x="46" y="22" width="108" height="156" rx="14"/><circle cx="100" cy="84" r="27" stroke="#FFB13D"/><path d="M73 84h54M100 57v54" stroke="#FFB13D"/><path d="M74 142h52"/>',
 "kapak_kanal": '<path d="M30 84v32h26l56 36V48L56 84z"/><path d="M134 76c9 7 9 41 0 48M152 58c21 16 21 68 0 84" stroke="#FFB13D"/><path d="M52 118l10 44"/>',
 "kapak_bin": '<rect x="34" y="84" width="132" height="90" rx="10"/><rect x="24" y="56" width="152" height="30" rx="8"/><path d="M100 56v118" stroke="#FFB13D"/><path d="M100 56c-12-34-52-28-38-6 6 8 22 6 38 6zM100 56c12-34 52-28 38-6-6 8-22 6-38 6z" stroke="#FFB13D"/>',
 "kapak_sizden": '<path d="M100 166C40 124 24 96 24 70c0-38 52-52 76-12 24-40 76-26 76 12 0 26-16 54-76 96z"/><path d="M78 100l16 16 30-32" stroke="#FFB13D"/>',
}
KCSS = "*{margin:0}body{width:1080px;height:1920px;background:radial-gradient(620px 620px at 50% 50%,#3D76F5 0%,#2557D6 62%,#2050C8 100%)}svg{position:absolute;left:340px;top:760px}"
for k, v in IK.items():
    S[k] = '<html><head><style>%s</style></head><body><svg width="400" height="400" viewBox="0 0 200 200" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">%s</svg></body></html>' % (KCSS, v)

os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    for k, h in S.items():
        f = OUT + "/_%s.html" % k
        open(f, "w", encoding="utf-8").write(h)
        pg.goto("file://" + os.path.abspath(f)); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
        # taşma kontrolü
        tas = pg.evaluate("[...document.querySelectorAll('.ic')].map(e=>{const r=e.getBoundingClientRect();return [e.className||e.tagName,Math.round(r.top),Math.round(r.bottom)]})")
        print(k, tas)
        pg.screenshot(path=OUT + "/%s.png" % k)
        os.remove(f)
    b.close()
