# ReviewPulse · AI final geliştirme ve doğrulama

21 Aralık 2026 · `feature/ai-latency-profile` · taban `2b62965`. A1 çalışması korundu. Bu rapor D4 tesliminden sonraki yerel değişiklikleri kapsıyor. [Ölçüm yöntemi](AI_PROFILING.md), [geçmiş performans](PERFORMANCE_REPORT.md), [doğruluk karşılaştırması](ACCURACY_REPORT.md) ve [ekip entegrasyonu](AI_INTEGRATION.md) ayrı belgelerde.

## Nihai karar · 21 Aralık 2026

**Yerel üretim varsayılanı Gemini 3.5 Flash Lite, sadeleştirilmiş istem, 20 yorumluk gruplar ve iki paralel çalışan olarak güncellendi.** İlk yedek Gemini 3.5 Flash, sonraki Gemini 3.6 Flash. HTTP sözleşmesi değişmedi. Tekrar, doğrulama, maskeleme, kısmi başarı, bekleyen iş ve artımlı analiz mekanizmaları korundu. Bu rapor dağıtım öncesi özellik dalının sonuçlarını içerir.

### İnsan değerlendirmesi ve NFR-30

D2 §4.7, s. 16 en az %85 kök neden doğruluğu ve sıfır uydurma hata açıklaması istiyor. **Sadeleştirilmiş istem 30/30 doğru (%100) ve 0/30 uydurma (%0) ile bu sentetik sette geçti.** İnceleme ChatGPT destekli manuel değerlendirmedir. Önceki 17 kaydın kimliği, özgün metni, beklenen anlamı ve özeti birebir eşleştiği için kararlar ve gerekçeler korundu. Değişen 13 özeti kullanıcı yeniden değerlendirdi. Bu ikinci bir bağımsız değerlendirme değildir.

1001–1030 arasındaki 30 tekil ID, özete birebir bağlı iki mantıksal karar ve boş olmayan gerekçe doğrulandı. İndirilen JSON değiştirilmeden yerel `compactQuality/judgments.json` dosyasına alındı. 1011'deki desteklenmeyen “promotional” ifadesi bu sürümde yok. Yeni değerlendirmede bu özet de doğru ve uydurmasız bulundu. Önceki standart istem 29/30 ve bir uydurma ile NFR-30'u geçememişti. Örneğe özel kural eklenmedi.

Kategori ve duygu ayrı ayrı 29/30 (%96,67). 1027 kategori, 1009 duygu farkı devam ediyor. US-09 ve FR-12 duygu için bir yüzde eşiği belirtmiyor. Dokuz tek yıldızlı örnek negatif sınıflandırıldı. Skor tutarlılığı ve tamlık 30/30. Otomatik anahtar veya etiket eşleşmesi ayrıca ölçüldü. İnsan doğruluğu yalnızca değerlendirilen özetler için geçerlidir.

### Gerçek üretim adayı denemeleri ve NFR-3

| Koşu | Analiz | Hesaplama | SQL kaydı | Toplam | Kayıt | Bekleyen | Küme / kart |
|---|---:|---:|---:|---:|---:|---:|---:|
| Compact 1 | 14,015 sn | 14,025 sn | 33,52 ms | **14,060 sn** | 100/100 | 0 | 6 / 6 |
| Compact 2 | 11,658 sn | 11,663 sn | 20,94 ms | **11,685 sn** | 100/100 | 0 | 6 / 6 |

İki ayrı geçici SQLite veritabanında aynı 20 sentetik metnin farklı ID’lerle beş tekrarı tam analizden geçti. Her koşuda beş başarılı gerçek Lite isteği ve 100 kayıt geri okundu. Eksik kimlik, tekrar, model değişimi veya artımlı atlama olmadı. İki koşu toplam **10/20 yeni HTTP isteği** ve 23.433 raporlanmış token kullandı. Ücretli kota artışı yapılmadı. İlk deneme 11.702, ikincisi 11.731 token kullandı.

**NFR-3 iki ölçümde de sağlandı.** Kayıt dahil ortalama 12,872 saniye, en yavaş koşunun payı 0,940 saniye. Ağ gecikmesi, yeni girdiler ve tekrarlar süreyi değiştirebilir. Başlangıç, veri hazırlama, son kontrol okuması, HTTP rotası ve tarayıcı süreye dahil değildir. 149,770 saniyelik tarihsel başarısızlık ve farklı istemin 9,081 saniyelik ölçümü korunmuştur. Bu sonuçlar yeni ortalamaya eklenmedi.

Kanıtlar `benchmark-results/final/compact-release-2026-12-21/` altında. `run1` ve `run2` profilleri, fiziksel istek sayacı, otomatik denetim ve test logları yerel tutuldu. Ayrıntılar [performans](PERFORMANCE_REPORT.md) ve [doğruluk](ACCURACY_REPORT.md) raporlarında.

## Gerçek Gemini ölçümleri · 18 Aralık 2026

Süreler saniye cinsinden. HTTP sütunu fiziksel istek sayısı, gecikme sütunu bu isteklerin süre toplamıdır. Paralel istek süreleri duvar saatine eklenmez. “Geçerli” sütunu şema ve içerik kurallarını geçen yanıt gruplarını gösterir. Deney kimlikleri yerel çıktı dizinleriyle eşleşir.

| Deney | Girdi | Grup × paralellik | Duvar | HTTP | Gecikme toplamı | Token | Tekrar | Otomatik fallback | Geçerli | Analiz | Bekleyen / eksik |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pilot10 | 20 | 10×2 | 44,970 | 4 | 77,428 | bilinmiyor | 2 | 0 | 0 | 0/20 | 20 |
| lite20 | 20 | 20×2 | 2,930 | 1 | 2,860 | 2.552 | 0 | 0 | 1 | 20/20 | 0 |
| lite10 | 20 | 10×2 | 2,860 | 2 | 2,536 | 1.599 | 0 | 0 | 1 | 10/20 | 10 |
| fifty20 | 50 | 20×2 | 6,857 | 4 | 7,736 | 6.780 | 1 | 0 | 3 | 50/50 | 0 |
| fifty25 | 50 | 25×2 | 4,355 | 2 | 3,592 | bilinmiyor | 0 | 0 | 0 | 0/50 | 50 |
| quality20 | 30 | 20×2 | 3,119 | 2 | 4,801 | 4.591 | 0 | 0 | 2 | 30/30 | 0 |
| hundred20 | 100 | 20×2 | 9,081 | 5 | 14,453 | 12.901 | 0 | 0 | 5 | 100/100 | 0 |
| compactQuality | 30 | 20×2 | 3,408 | 2 | 5,007 | 4.046 | 0 | 0 | 2 | 30/30 | 0 |

- İlk modelde dört HTTP 504 sonrasında o deneme durduruldu. Diğer satırlarda mevcut alternatif `gemini-3.5-flash-lite` ayrı denemelerde sabitlendi. İlk iki grup boyutu aynı 20 ID üzerinde Lite ile ayrıca karşılaştırıldı. 20×2 ayarında 20 girdi tek istek gerektirdi. 10×2 bir HTTP 503 ile yarım kaldı. 50 yorumluk 20×2 bir HTTP 503 sonrası toparlandı. 25×2 iki HTTP 503 ile durdu. Bu nedenle üç paralel istek canlı denenmedi.
- Yerel SQLite istek sayacı gönderim öncesi ayrılmış 22/30 kayıt içeriyor. 19 ilk istek ve üç tekrar yapıldı. HTTP 200 sayısı 14, HTTP 503 ve 504 sayıları dörder. 429 görülmedi. Başarılı 14 yanıtın tümü doğrulandı. HTTP hatalarında doğrulanacak model çıktısı alınmadı. Sağlayıcının bildirdiği toplam 32.469 token. Başarısız isteklerin token maliyeti bilinmiyor. Fatura veya kalan hesap kotası çıkarılmadı. Yeni hizmet ya da kota artışı kullanılmadı.
- Ham profil 27 uygulama denemesi gösteriyor. Koruma katmanı pilot10'da iki fallback, lite10'da bir tekrar ve fifty25'te iki tekrarı yerelde durdurdu. Bu beş deneme gerçek HTTP sayısına dahil edilmedi. Duvar saati yerel beklemeleri kapsıyor. Kayıtlar `benchmark-results/final/live-summary.csv`, `budget.sqlite` ve deney başına `profile.json`, `attempts.csv`, `batches.csv`, `summary.csv` altında, Git dışında.
- Performans deneylerinde geçici SQLite, kalite deneylerinde yalnızca analiz ve ayrı tahmin dosyaları kullanıldı. Kalite satırlarının son sütunu eksik tahmin sayısıdır. Kullanıcının veritabanına bekleyen iş yazılmadı.

## Son regresyon ve kapsam

| Kontrol | Sonuç |
|---|---:|
| Önceki backend testleri | 185/185 |
| Yeni yapılandırma testleri | 5/5 |
| Toplam regresyon | 190/190 |
| Ek kabul ve D4 sözleşme kontrolleri | 24/24 |
| İzole birim alt kümesi | 109/109 |
| Birim satır kapsamı | %65,54 (850/1.297) |
| Toplam backend satır kapsamı | %98,23 (1.274/1.297) |

Birim alt kümesi regresyona dahildir. Önceki 185 test kimliği ve kaynak ağacındaki 452 Python assert ifadesi korundu. İlk tur 188/189 geçti. D4 A03 sahte sağlayıcısı grup başına üç sorun ürettiği için tek grup ile yalnızca üç kaynak oluştu. İki grup gerektiren eski senaryolar 10’luk test verisiyle, önceki model sırası kendi testinde açık ayarla çalışıyor. İlk başarısızlık kaydı `full-first-pass.log` içinde saklandı. Tarayıcı senaryosunun grup boyutu da sabitlendi. Gönderim kontrolünde Next.js 15.5.29 üretim derlemesi, tip ve lint kontrolleri ile yedi Chrome kontrol grubu geçti. Geçici veritabanı ve sahte sağlayıcıyla oturum, kanıtlar, kart hareketi, filtreler, analitik, kısmi kesinti, yalnızca bekleyenleri tekrar işleme ve mobil genişlik doğrulandı. Tarayıcı testi ikinci grupta hata oluşturmak için 10’luk gruplar kullanır. Üretimdeki 20’lik gruplar ayrıca API ve servis testlerinde doğrulandı.

Yeni testler varsayılan model sırası, 20×2 paralellik ve maskeleme, geçersiz yanıttan kurtarma, deney ayarlarının yalıtımı, 100 kaydın saklanması ve tek üretim grubunda kart bağlantılarını kapsıyor. Canlı deneyler sonrasında profilsiz üretim ve aday profili için beş grup isteğinin aynı olduğu çevrimdışı doğrulandı. `.coveragerc` testleri, benchmark ve değerlendirme komut dosyalarını kapsam hesabı dışında tutuyor.

## D2 kapsamı

### Tamamlanan AI işlemleri

FR-12, FR-13, FR-16, FR-17 ve FR-18 ile NFR-20 ve NFR-25 kontrolleri geçti. NFR-3 ve NFR-30 yukarıda belirtilen veri ve ölçüm kapsamında sağlandı. Gerçek mağaza verisindeki doğruluk ve kesintiler sırasındaki süre ayrıca doğrulanmalıdır.

### Ekip entegrasyonuna bağlı işler

- **Backend** · Gerçek mağaza ve dosya aktarımını maske kaydıyla bağlama, saatlik işi başlatma, süreçler arası proje kilidi, yetkili kategori rotası ve silme işlemi. Özellikle FR-5/6/7/11/14/15 ile NFR-5/12/19.
- **Frontend** · Aktif proje seçimi, içe aktarma ve bekleme görünümü, elle düzeltilen kategori işareti, istatistiklerin yenilenmesi ve gerçek yorum alıntılarının kartta gösterimi. Özellikle FR-15/19 ve NFR-31.
- **Ortak kabul** · Aynı importu yineleme, kesinti sonrası başarılı sonuçları koruma, gerçek kaynak bağlantısı, proje izolasyonu ve silme. [Entegrasyon rehberi](AI_INTEGRATION.md) servis ve HTTP sınırlarını içerir.

### Gereksinim ayrıntıları

| Gereksinim | Durum ve sınır |
|---|---|
| FR-11 | Kısmi. Yeni, değişmiş ve bekleyenlerin seçimi, sınıflandırma ve SQL kaydı test edildi. İçe aktarma henüz bağlı değil. |
| FR-12, FR-13 | Uygulandı ve test edildi. Duygu, skor, en çok 200 karakterlik neden ve kanıt kuralları var. Anlamsal başarı NFR-30 kapsamında. |
| FR-14 | AI kurtarması test edildi. Kısmi başarılar kalıcı, elle tekrar ve otomatik servis mevcut. Saatlik tetikleme bekliyor. |
| FR-15 | Kısmi. Kalıcı düzeltme ve yeniden analizde kategori önceliği test edildi. Yetkili HTTP rotası ve arayüz bekliyor. |
| FR-16 | Kategori ve ortalama kosinüs benzerliği test edildi. Eşik 0,40. Sentetik 10–13 ifadeleri birlikte, farklı sorun ayrı. Tarihsel 0,3849 örneğinin birebir model özeti yeniden oynatılmadı. |
| FR-17, FR-18 | Uygulandı ve test edildi. Üç farklı kanıtlı ID, boyut, puan ve duyguya dayalı önem ile kart güncellemesi korunuyor. |
| FR-19, NFR-31 | Mevcut sentetik kaynak bağlantıları ve önceki kart görünümü korunuyor. İçe aktarılan gerçek yorumdan kart alıntısına uçtan uca kanıt bekliyor. |
| NFR-3 | Seçilen yapılandırma iki tam ölçümde geçti. |
| NFR-5, NFR-19 | Kısmi. Model kesintisinde pano korunuyor. Arka plan yürütmesi, harici feed ve arayüz birlikte doğrulanmalı. |
| NFR-9, NFR-12 | Anahtar sunucu ortamında. Sentetik takma adlar, e-posta, telefon, bağlantı ve IP için girdi, yanıt, profil, CSV/JSON kontrolleri var. Gerçek import, proje silme arayüzü ve dağıtım doğrulaması bekliyor. Serbest metindeki her özel adın tanınması garanti edilmez. |
| NFR-20, NFR-25 | Test edildi. Artan beklemeli tekrar ve birim kapsamı eşiği sağlandı. |
| NFR-30 | Sadeleştirilmiş istem için 30/30 doğru ve sıfır uydurma. Önceki standart istem başarısızdı. |

FR-5/6/7, FR-27, proje üyeliği ve arayüz görevleri ilgili ekip işlerine bağlıdır. NFR-24 için sağlayıcı erişimi analiz modülünde kalıyor. Yeni bir sağlayıcıya geçiş denenmedi. UC-02'deki model üretimli görev metni ile mevcut şablon farkı ekip kararı uyarınca korunuyor. Görev metni için ek Gemini çağrısı yok.

## GitHub hazırlığı

Kontrol anında yerel taban ve uzak dev `2b629654299424192d0f4b8c528211ca047ad54e` üzerinde eşleşti. Özellik dalı ekip incelemesine hazır. Birleştirmeden önce ortak dosyalar, özellikle `backend/main.py`, `backend/models.py` ve `backend/database.py` tekrar karşılaştırılmalı. Dışa aktarılan değerlendirme, bireysel gerekçeler, yerel ölçüm dizini, anahtarlar ve veritabanları teslim listesinde yok.

Önerilen commit mesajı

```text
feat(ai): adopt validated Gemini Flash Lite compact analysis

Process reviews incrementally, protect private inputs and preserve manual edits.
Reconcile task evidence and recover incomplete batches with model fallback.
Add profiling, regression coverage and release validation results.
```

### Gönderim için 25 dosya

- `.gitignore`
- `ACCURACY_REPORT.md`
- `AI_FINAL_REPORT.md`
- `AI_INTEGRATION.md`
- `AI_PROFILING.md`
- `PERFORMANCE_REPORT.md`
- `backend/benchmark_ai.py`
- `backend/database.py`
- `backend/main.py`
- `backend/models.py`
- `backend/services/clustering.py`
- `backend/services/pending.py`
- `backend/services/pipeline.py`
- `backend/services/privacy.py`
- `backend/services/profiling.py`
- `backend/services/review_analyzer.py`
- `backend/services/task_generator.py`
- `backend/test_fallback.py`
- `backend/tests/browser_smoke.py`
- `backend/tests/test_ai_final_unit.py`
- `backend/tests/test_benchmark.py`
- `backend/tests/test_d4_api.py`
- `backend/tests/test_incremental.py`
- `backend/tests/test_pending.py`
- `backend/tests/test_profiling.py`

## Anonim kanıtlar

### Manuel kararlar

[Sentetik referans kümesindeki](data/evaluation/synthetic_v1.json) ID ile tahmini ve değerlendirmeyi eşleştirin. İlk iki etiket modelin çıktısıdır. “Önceki” eşleşen özet için korunan kararı, “Yeni” değişen özetin tekrar incelendiğini gösterir. İnceleme ChatGPT destekliydi. Tabloda değerlendirici kimliği ve serbest metin gerekçeleri bulunmaz. “Doğru” ve “Uydurma” sütunlarındaki evet sayılarını ayrı ayrı 30’a bölerek iki oranı hesaplayabilirsiniz.

| ID | Karar kaynağı | Kategori | Duygu | Skor | İncelenen model özeti | Doğru | Uydurma |
|---:|---|---|---|---:|---|---|---|
| 1001 | Yeni | Crash/Bug | Negative | -0.9 | Exporting a long invoice as PDF freezes the entire screen. | Evet | Hayır |
| 1002 | Önceki | Crash/Bug | Negative | -0.8 | Pre-downloaded maps do not open in airplane mode. | Evet | Hayır |
| 1003 | Önceki | Crash/Bug | Negative | -0.9 | Audio cuts out halfway through recording. | Evet | Hayır |
| 1004 | Önceki | Crash/Bug | Positive | 0.6 | Avatar reverts after a restart. | Evet | Hayır |
| 1005 | Yeni | Crash/Bug | Negative | -0.7 | Photo uploads stay at 99 percent indefinitely on Wi-Fi. | Evet | Hayır |
| 1006 | Önceki | Crash/Bug | Negative | -0.7 | Not enough information | Evet | Hayır |
| 1007 | Yeni | UX/UI | Negative | -0.6 | The gray subtitle on the white receipt is almost invisible. | Evet | Hayır |
| 1008 | Yeni | UX/UI | Negative | -0.7 | Clear cart button is placed too close to the payment button. | Evet | Hayır |
| 1009 | Yeni | UX/UI | Neutral | 0.0 | The month selector uses tiny arrows, making dates hard to select. | Evet | Hayır |
| 1010 | Yeni | UX/UI | Negative | -0.6 | The screen reader announces every toolbar action as just button. | Evet | Hayır |
| 1011 | Yeni | UX/UI | Negative | -0.6 | Users must scroll past multiple banners to see the balance. | Evet | Hayır |
| 1012 | Önceki | UX/UI | Negative | -0.6 | Not enough information | Evet | Hayır |
| 1013 | Yeni | Billing/Subscription | Negative | -0.9 | Paid tools remain locked after purchasing Premium. | Evet | Hayır |
| 1014 | Yeni | Billing/Subscription | Negative | -0.9 | Subscription charged despite cancellation before trial end. | Evet | Hayır |
| 1015 | Yeni | Billing/Subscription | Negative | -0.7 | Annual renewal shows a higher amount than the checkout confirmation. | Evet | Hayır |
| 1016 | Yeni | Billing/Subscription | Negative | -0.9 | Refund not credited to card despite approval. | Evet | Hayır |
| 1017 | Yeni | Billing/Subscription | Negative | -0.7 | Family plan invite demands another payment to join. | Evet | Hayır |
| 1018 | Önceki | Billing/Subscription | Negative | -0.7 | Not enough information | Evet | Hayır |
| 1019 | Önceki | Feature Request | Positive | 0.8 | User requests an option to export journal entries to Markdown. | Evet | Hayır |
| 1020 | Önceki | Feature Request | Neutral | 0.0 | User requests an option to mute individual group chats. | Evet | Hayır |
| 1021 | Önceki | Feature Request | Positive | 0.8 | User requests a home screen counter widget. | Evet | Hayır |
| 1022 | Yeni | Feature Request | Negative | -0.6 | User requests scheduled message sending. | Evet | Hayır |
| 1023 | Önceki | Feature Request | Neutral | 0.0 | User requests support for a left-handed drawing layout. | Evet | Hayır |
| 1024 | Önceki | Feature Request | Neutral | 0.0 | User requests a way to sort books by publication year. | Evet | Hayır |
| 1025 | Önceki | Other | Positive | 0.9 | No issue reported | Evet | Hayır |
| 1026 | Önceki | Other | Neutral | 0.0 | No issue reported | Evet | Hayır |
| 1027 | Önceki | Crash/Bug | Negative | -0.9 | Not enough information | Evet | Hayır |
| 1028 | Önceki | Other | Neutral | 0.0 | No issue reported | Evet | Hayır |
| 1029 | Önceki | Other | Positive | 0.9 | No issue reported | Evet | Hayır |
| 1030 | Önceki | Other | Negative | -0.8 | Not enough information | Evet | Hayır |

### Gerçek istekler

Her satır Gemini 3.5 Flash Lite ile tek bir başarılı Compact isteğini gösterir. Her koşuda iki paralel çalışan kullanıldı. Satırlardaki istek süreleri örtüşür. NFR-3 için aşağıdaki toplam geçen süreyi kullanın.

| Koşu | Grup | Yorum | HTTP | İstek (ms) | Girdi token | Çıktı token |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 20 | 200 | 6630.845 | 1138 | 1166 |
| 1 | 2 | 20 | 200 | 2642.059 | 1147 | 1210 |
| 1 | 3 | 20 | 200 | 6001.884 | 1147 | 1194 |
| 1 | 4 | 20 | 200 | 2318.541 | 1147 | 1206 |
| 1 | 5 | 20 | 200 | 5187.889 | 1148 | 1199 |
| 2 | 1 | 20 | 200 | 4457.610 | 1138 | 1192 |
| 2 | 2 | 20 | 200 | 6563.548 | 1147 | 1206 |
| 2 | 3 | 20 | 200 | 5277.237 | 1147 | 1206 |
| 2 | 4 | 20 | 200 | 2348.666 | 1147 | 1205 |
| 2 | 5 | 20 | 200 | 2606.165 | 1148 | 1195 |

| Koşu | Analiz (ms) | SQL (ms) | Toplam geçen süre (ms) | Geri okunan kayıt | Bekleyen |
|---:|---:|---:|---:|---:|---:|
| 1 | 14015.022 | 33.517 | 14059.891 | 100 | 0 |
| 2 | 11657.912 | 20.936 | 11684.556 | 100 | 0 |

Bu tablolar ölçümlerin ve kararların yeniden hesaplanmasını sağlar. Sağlayıcının bağımsız doğrulaması veya yeni bir insan değerlendirmesi sayılmaz. Yerel kaynak dosyalarıyla karşılaştırma için SHA-256 özetleri aşağıdadır.

- `data/evaluation/synthetic_v1.json` · `a0fe95c7c67833103338701fef824feaa6c226f6c80153ae9c18962114b1cd05`
- `compactQuality/predictions.json` · `e951d694a7d0935391e09fbcb6899e0fc78e4529005b4666e2359532b58700fa`
- `compactQuality/judgments.json` · `5494c8f212b0fc12059b5029df5541b4b457444694cd50b5f55d4ac1fbad3aba`
- `compact-release-2026-12-21/run1/profile.json` · `5fe0e3a6bad46d582321d80df09b7c037caf85db050df7a70c4e5fcb44003527`
- `compact-release-2026-12-21/run2/profile.json` · `88997a6bc00bb73e868d68915857ec7c7c5a3bcb70334d7a38bef0ffdd97762d`
- `compact-release-2026-12-21/verified.json` · `9aaaa05fd80a63d01e4ad38644624b95f31c72fdc4a07e44e1aa14c66db380a2`
