# Müzik kataloğu (Yusuf 04.12)
Bütün içeriklerin müziği bölgeye ve havaya göre seçilir (aynı parça her videoda çalmaz).
- Liste ve ölçümler: sablon/muzik_katalog.json (dosya, turler, kaynak, lisans, bpm, beat, vurus = vuruşa oturan başlangıç, video_sn).
- Seçim: gezio_kimlik.muzik_sec(tur, kimlik) → son 8 Reels'te çalanı seçmez; V8 (firsat_v8.py) plan "muzik_tur" ile, özel Reels (ozel_reels.py) ozel.json "muzik_tur" ile.
- Kaynaklar: Mixkit (Stock Music Free License: sosyal medya videosu + reklam serbest, atıf yok; remiks/kayıt/Content ID'ye kaydetme yasak)
  ve Pixabay (Content ID kayıtsız). Parçalar ilk 60 sn, ses seviyesi eşit (-16 LUFS).
- Yeni parça: dosyayı sablon/muzik_katalog/<tür>/ altına koy, ölç (librosa tempo/vuruş, en güçlü 48 vuruşluk pencere), json'a ekle.
- Pixabay müzik sayfaları çok hızlı açılınca Cloudflare insan doğrulaması çıkıyor → az ve yavaş bak; doğrulama Claude tarafından geçilmez.
