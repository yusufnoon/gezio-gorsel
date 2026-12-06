"""Vizesiz Rotalar öne çıkanı: kıta başına bir story. Kaynak: mfa.gov.tr 'Türk Vatandaşlarının Tabi Olduğu Vize Uygulamaları' (05.12.2026 okundu)."""
import os, sys, base64
from playwright.sync_api import sync_playwright

REPO, OUT, BAYRAK = sys.argv[1], sys.argv[2], sys.argv[3]
F = REPO + "/sablon/font/"
LOGO = "data:image/png;base64," + base64.b64encode(open(REPO + "/sablon/logo/gezio_bilet_yatay_koyu_zemin.png", "rb").read()).decode()

def bayrak(k):
    return "data:image/svg+xml;base64," + base64.b64encode(open("%s/%s.svg" % (BAYRAK, k), "rb").read()).decode()

# (kod, ülke, süre hapı, not)
KITA = [
 ("Avrupa", "Avrupa'da <b>vizesiz</b> gidebileceğin yerler", [
  ("rs", "Sırbistan", "90 gün", ""),
  ("ba", "Bosna-Hersek", "90 gün", ""),
  ("mk", "Kuzey Makedonya", "90 gün", ""),
  ("al", "Arnavutluk", "90 gün", ""),
  ("xk", "Kosova", "90 gün", ""),
  ("md", "Moldova", "90 gün", ""),
  ("ge", "Gürcistan", "1 yıl", "Seyahat sigortası zorunlu"),
 ]),
 ("Asya", "Asya'da <b>vizesiz</b> gidebileceğin yerler", [
  ("jp", "Japonya", "90 gün", ""),
  ("kr", "Güney Kore", "90 gün", "Gitmeden K-ETA kaydı"),
  ("th", "Tayland", "30 gün", "Dijital giriş kartı"),
  ("my", "Malezya", "90 gün", ""),
  ("sg", "Singapur", "30 gün", ""),
  ("id", "Endonezya (Bali)", "30 gün", "Çevrim içi giriş bildirimi"),
  ("mv", "Maldivler", "30 gün", "Kapıda ücretsiz vize"),
 ]),
 ("Amerika", "Amerika kıtasında <b>vizesiz</b> gidebileceğin yerler", [
  ("br", "Brezilya", "90 gün", ""),
  ("ar", "Arjantin", "90 gün", ""),
  ("co", "Kolombiya", "90 gün", ""),
  ("pe", "Peru", "90 gün", ""),
  ("cl", "Şili", "90 gün", ""),
  ("pa", "Panama", "3 ay", ""),
  ("cr", "Kosta Rika", "30 gün", ""),
 ]),
 ("Afrika", "Afrika'da <b>vizesiz</b> gidebileceğin yerler", [
  ("ma", "Fas", "90 gün", ""),
  ("tn", "Tunus", "90 gün", ""),
  ("za", "Güney Afrika", "30 gün", ""),
  ("mu", "Mauritius", "30 gün", ""),
  ("sc", "Seyşeller", "Vizesiz", "Gitmeden çevrim içi seyahat izni"),
  ("eg", "Mısır", "Kapıda vize", ""),
  ("tz", "Tanzanya (Zanzibar)", "Kapıda vize", "E-vize de alınabiliyor"),
 ]),
]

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
.ic{position:absolute;left:90px;right:90px;top:400px;height:1090px;display:flex;flex-direction:column;justify-content:center;gap:36px}
h1{font:800 76px/1.05 BG;letter-spacing:-1.5px}
h1 b{color:#FFB13D;font-weight:800}
.kart{background:#fff;border-radius:52px;color:#0E1628;box-shadow:0 30px 70px rgba(8,22,70,.35);padding:22px 44px}
.s{display:flex;align-items:center;gap:26px;padding:15px 0;border-bottom:2px solid #EEF1F7;min-height:94px}
.s:last-child{border-bottom:0}
.s img{flex:0 0 62px;width:62px;height:62px;border-radius:50%%;box-shadow:0 0 0 2px #E3E8F2}
.ad{flex:1;font:700 42px/1.1 BG}
.ad small{display:block;font:500 27px/1.2 IN;color:#6A7388;margin-top:5px}
.sure{flex:0 0 auto;background:#EAF0FF;color:#2557D6;font:700 34px IN;padding:12px 24px;border-radius:30px;white-space:nowrap}
.sure.k{background:#FFF1DC;color:#B96100}
p.alt{font:500 31px/1.35 IN;color:rgba(255,255,255,.86)}
.nokta{position:absolute;left:0;right:0;top:1545px;display:flex;justify-content:center;gap:16px}
.nokta i{width:18px;height:18px;border-radius:50%%;background:rgba(255,255,255,.35)}
.nokta i.a{width:54px;background:#FFB13D}
.son h1{font-size:92px}
.hap{display:inline-block;background:#FE8C01;color:#fff;font:800 44px BG;padding:20px 40px;border-radius:44px}
.son p{font:500 46px/1.32 IN;color:rgba(255,255,255,.94)}
""" % (F, F, F, F)

N = len(KITA) + 1
def nokta(i):
    return '<div class="nokta">%s</div>' % "".join('<i class="%s"></i>' % ("a" if k == i else "") for k in range(N))

S = {}
for i, (ad, h1, ulkeler) in enumerate(KITA):
    satir = "".join(
        '<div class="s"><img src="%s"><div class="ad">%s%s</div><div class="sure%s">%s</div></div>' % (
            bayrak(k), u, ("<small>%s</small>" % n) if n else "", " k" if "vize" in s.lower() and s != "Vizesiz" else "", s)
        for k, u, s, n in ulkeler)
    S["vizesiz_%d_%s" % (i + 1, ad.lower())] = (
        '<html><head><meta charset="utf-8"><style>%s</style></head><body><img class="logo" src="%s"><div class="say">%d / %d</div>'
        '<div class="ic"><h1>%s</h1><div class="kart">%s</div><p class="alt">Umuma mahsus (bordo) pasaport için, Aralık 2026. Kurallar değişebilir; gitmeden önce Dışişleri\'nin sayfasından kontrol et.</p></div>%s</body></html>'
        % (CSS, LOGO, i + 1, N, h1, satir, nokta(i)))

S["vizesiz_%d_son" % N] = (
    '<html><head><meta charset="utf-8"><style>%s</style></head><body class="son"><img class="logo" src="%s"><div class="say">%d / %d</div>'
    '<div class="ic" style="gap:60px"><h1>Bu ülkelere <b>en ucuz biletleri</b> biz buluyoruz</h1>'
    '<p>Vizesiz rotalardaki fırsatları her gün paylaşıyoruz. Linkler WhatsApp kanalımızda.</p>'
    '<div><span class="hap">Takip etmeyi unutma</span></div></div>%s</body></html>' % (CSS, LOGO, N, N, nokta(N - 1)))

os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    for k, h in S.items():
        f = OUT + "/_%s.html" % k
        open(f, "w", encoding="utf-8").write(h)
        pg.goto("file://" + os.path.abspath(f)); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
        print(k, pg.evaluate("[...document.querySelectorAll('h1,.kart,p.alt,.son p')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom)]})"))
        pg.screenshot(path=OUT + "/%s.png" % k)
        os.remove(f)
    b.close()
