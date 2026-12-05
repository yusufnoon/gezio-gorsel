# V8 plan dosyası — standart fırsat Reels'i (firsat_v8.py)
Yusuf 03.12 18:35: "Hepsi artık böyle çıkacak. Direkt kural." Her onaylanan bilet fırsatı için onay hazırlığı planı
Postlar K JSON'una `"v8": {…}` alanı olarak yazar (ya da elle `sablon/v8_plan/<kimlik>.json`); Görsel üret iş akışı plan varsa Reels'i V8 ile üretir (yoksa eski Reels yedek kalır).

## Alanlar
- `kanca`: [satır1 (beyaz), satır2 (turuncu)] — rotaya özel, yaratıcı; tarih/mevsimle ÇELİŞMEZ (Mayıs uçuşuna "bu yaz" yazılmaz).
  Örnekler: "Schengen randevusu beklerken / vizesiz Asya'ya uç!", "Filipinler'e vizesiz gitmek / bu kadar kolay mıydı?",
  "Bali'de 10 gün: / gidiş-dönüş bu fiyata!". Yusuf'un listesi: "Bu yaz Avrupa yerine Asya'ya ne dersin?",
  "Malezya hayalini daha fazla erteleme!", "Asya'ya gitmek düşündüğünden daha kolay!", "Tatil planını değiştirecek bir fırsat bulduk!"
- `sehir` (BÜYÜK HARF, Türkçe), `ulke` (küçük, sağ üstte konum ikonuyla), `bayrak` (flagcdn kodu), `rota` ("IST → MNL")
- `yon`: "TEK YÖN" | "GİDİŞ-DÖNÜŞ" · `aktarma`: "AKTARMASIZ" (direkt: true → yeşil) | "1 AKTARMALI" (direkt: false)
- `fiyat` ("11.730"), `den`: true ise "TL'den" (birden çok tarih/fiyat varsa)
- `tarih`: "9 · 10 · 12 MAYIS" | "17 – 27 MART" (ok işareti → kullanma, yazı tipinde yok)
- `vize`: "Vizesiz" | "Kapıda vize" | "Kimlikle" | "Schengen" … (`vize_iyi`: false ise açık turuncu)
- `ortalama`: "~14.600 TL" ve `ortalama_etiket`: "Mayıs ortalaması" — Skyscanner ay takviminin günlük fiyatlarının ORTALAMASI,
  aktarmasız + aynı yön (tek yön/GD) filtresiyle. Veri yoksa ya da GD takvimi gidiş günleriyse null (satır çıkmaz). Turuncu etiket YOK.
- `kontrol`: "Fiyatlar 3 Aralık'ta kontrol edildi" (son canlı kontrol günü)
- `bilet_video`: şehrin İMZA çekimi (tek çekim, sahne boyu) {kaynak, id, bas}
- `yerler`: 5 yer {ad, kaynak, id, bas} — ad YALNIZCA görüntünün o yer olduğu doğrulanmışsa (Pexels sayfa açıklaması/konumu,
  Pixabay etiketi). Emin değilsen genel ad ("Bali kıyıları", "Pirinç terasları"). Yapay zekâ / çizim / hediyelik görüntü yok;
  aynı görüntü iki kez yok; yanlış ülke yok (ör. Pixabay'de "Kuala Lumpur" etiketli Singapur camii çıktı).
- `otel`: {baslik: "Bölge · varış: 10 · 11 · 13 Mayıs", not: "2 kişilik oda, 1 gece · ...", oteller: [Ekonomik seçim (en ucuz, 7,5+),
  Kaliteli seçim (en yüksek puanlı)] {etiket, ad, puan "★ 8,9", fiyat, alt "1 gece · 2 kişi"}}. Otel fiyatı = uçağın İNDİĞİ
  gecelerin ortalaması (çok tarihli fırsatta her varış gecesi kontrol edilir); yoksa notta hangi geceye ait olduğu yazılır.
- `otel_video`, `son_video`: şehrin güzel genel çekimleri (sokak/otobüs gibi alakasız görüntü yok)
- `muzik_tur` (ZORUNLU, Yusuf 04.12): bölgenin havasına göre müzik türü → parça sablon/muzik_katalog.json'dan seçilir, son 8 Reels'te çalan
  tekrar seçilmez, sahne geçişleri parçanın kendi vuruşuna oturur (video ~19–30 sn). Türler:
  `dj` (gece hayatı, metropol, parti: Bangkok, Dubai, Ibiza, Berlin, Kuala Lumpur, Manila) · `lounge` / `tropik` (sahil, ada, plaj: Bali, Maldivler, Phuket)
  · `piyano` (huzur, sessizlik, kar, doğa: Tromsø, Hallstatt, İzlanda, Kapadokya) · `akustik` (kasaba, kırsal, sıcak) · `ambient` (doğa manzarası)
  · `noel` (Aralık Noel pazarları) · bölgesel: `akdeniz` (Yunan/İtalya/Kıbrıs sahili), `orta_dogu` (ud), `asya` (Bali, Japonya), `kuzey`, `orta_avrupa`, `dunya`.
  Hareketiyle ünlü yer → dj; sessizliği/huzuruyla anılan yer → piyano. Aynı türü üst üste kullanmamaya çalış.
- isteğe bağlı (elle): `muzik` (sablon'a göre yol; verilirse katalog seçimi yapılmaz), `muzik_vurus`, `beat`

## Değişmeyen marka dili (bilet + tatil, bütün içeriklerde)
Bricolage Grotesque başlıklar (beyaz + turuncu), Barlow Condensed rakamlar, Inter metin; turuncu fiyat; cam kart;
Gezio bildirimleri (yarı saydam koyu cam, aynı köşe/yazı/giriş-çıkış); konum ikonu + yer adı; perdeli uçak camı geçişi;
Gezio zili ses logosu; son sayfa "Gitmek istediğin şehri yorumlara yaz, en ucuzunu bulup senin için paylaşalım!" + WhatsApp şeridi;
güvenli alan x 90–940, y 230–1480. Havayolu Reels'te yazılmaz, açıklamada olur.
- `rozet` (Yusuf 04.12): kart sol üst köşesinde yan etiket. "FIRSAT" = doğrulanmış fırsat (dolu turuncu); "UYGUN" = yedek ya da sıradan güne göre %25'ten az ucuz (koyu cam, turuncu yazı). Boş = etiket yok.
- `ortalama` + `ortalama_etiket`: "~1.822 TL" + "Şubat'ta normalde" (Sky takvimi "siradan"); kartta fiyatın üstünde kırmızı-turuncu çizgiyle üstü çizili. Veri yoksa null, uydurma yok, yüzde yok.

## 05.12 kuralları (Yusuf) — öncekilerle çelişirse BUNLAR geçerli
- `rozet` KALDIRILDI: fırsat Reels'inde FIRSAT / UYGUN köşe etiketi çizilmez; alan yazılmaz (yazılırsa yok sayılır).
- `kanca` KISA: satır başına en fazla 24 karakter (2–4 kelime), iki satır. Örnek: "Noel'de Stockholm, / Antalya'dan aktarmasız!",
  "Phuket'e vizesiz kaç, / gidiş-dönüş bu fiyata!", "Londra'da Noel ışıkları, / Antalya'dan aktarmasız!". Uzunsa üretici UYARI yazar.
- `bilet_video` (ilk ekran) KESİNLİKLE HAREKETLİ VİDEO: `"foto": true` yasak. Görüntü uçuş TARİHİ ve MEVSİMİYLE uyumlu olur:
  Aralık/Noel fırsatında o ülkenin karlı ya da Noel ışıklı çekimi (yazlık yeşillik, kano, plaj YOK); yaz fırsatında yaz çekimi.
  O şehre ait mevsimlik video yoksa: o şehrin mevsimi belli etmeyen çekimi (gece ışıkları, mimari). Asla başka şehir/ülke.
  Arama: Pexels arama sayfası (pexels.com/search/videos/<şehir> winter|christmas|snow/) → ID; Pixabay: "Video aday" iş akışı.
- NETLİK: klip seçerken ≥1440p (tercihen 2160p) ve net çekim; yatay 1080p klip dikey kırpılınca bulanır (kaçın). Üretici her kaynağın
  keskinliğini ölçer (gezio_kimlik.netlik_olc, eşik NETLIK_ESIK), yumuşak klibi hafif keskinleştirir ve bilet_reel_pro.json "netlik"e yazar;
  `python kalite_kontrol.py <kimlik>` raporunda "DÜŞÜK" çıkan klip mümkünse değiştirilir.
- KART YERİ (Yusuf 05.12 18:04): kapaktaki fırsat kartı ESKİ yerinde, x 140–940 (değiştirilmez); otel kartları x 90–900. Fırsat ekranı 8 vuruş ≈ 4 sn.
- TASARIM DEĞİŞİKLİĞİ KURALI (Yusuf 05.12): hiçbir tasarım/yerleşim değişikliği Yusuf'a tek örnekte gösterilip onay alınmadan bütün içeriklere uygulanmaz.
- YERLER = BÖLGENİN EN ÜNLÜ YERLERİ (Yusuf 05.12 18:38: "Phuket'e Patong Beach'i, Walking Street'i nasıl koymazsın? Sana her zaman en ünlü yerlerini koy diyorum"):
  önce o şehir denince akla ilk gelen 5 yer listelenir (Phuket: Patong Plajı, Bangla Road gece hayatı, Big Buddha, Wat Chalong, Phi Phi/Promthep…),
  görüntü ONLARA aranır; "kıyılar / koylar / turkuaz sular" gibi genel adlar yalnız ünlü yer için ücretsiz görüntü bulunamazsa kullanılır ve
  bulunamayan ünlü yer Postlar J notuna yazılır (Yusuf bilsin). Gece hayatıyla ünlü yerde gece hayatı sahnesi mutlaka aranır.
- KAPAK KARTI B BOYUTU (Yusuf onayı 05.12 18:38): kart %10 büyük (kart_olcek 1.10, üst-ortadan); otel kartları x 100–980, ortada (Instagram butonlarına göre şekil alınmaz).
