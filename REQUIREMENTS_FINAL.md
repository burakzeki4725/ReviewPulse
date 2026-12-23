# ReviewPulse D2 · 60 gereksinimin final durumu

Taban `dev` commit’i `04547a4`. D2 kimlikleri ve ölçütleri, sayfa numaralı [gereksinim incelemesinden](REQUIREMENTS_REVIEW.md) alınmıştır. D2 SRS ve D3 SDD PDF’leri çalışma alanında ve depo geçmişinde bulunamadı. D3 kararları için aynı incelemedeki tasarım özeti ve [AI entegrasyon sözleşmesi](AI_INTEGRATION.md) kullanıldı. Özgün belgeler ve ders teslim kaydı için bağımsız doğrulama açık.

**Doğrulandı** yerel test, ölçüm veya belirtilen sınırlı kanıtla karşılanan ölçütü gösterir. **Kısmi** uygulama veya kanıtın bir bölümünün mevcut olduğunu, **Açık** kabul kanıtı eksikliğini veya hedef farkını gösterir. Canlı Gemini ve insan doğruluğu sonuçları tarihsel kanıttır. Güncel çalıştırma ve kapsam için [final doğrulama raporu](FINAL_VALIDATION.md) esas alınır.

**48 doğrulandı, 8 kısmi, 4 açık.**

| ID | Ölçüt | Son durum | Kanıt veya açık nokta |
| --- | --- | --- | --- |
| FR-1 | E-posta ve parola ile kayıt | Doğrulandı | Kayıt, otomatik token ve yinelenen e-posta API regresyonu. |
| FR-2 | Kimlik doğrulama ve token oturumu | Doğrulandı | Geçerli giriş, hatalı parola, token süresi ve tarayıcıda çıkış. |
| FR-3 | App Store ID’li proje oluşturma, yeniden adlandırma ve silme | Doğrulandı | Geçersiz ID reddi, Owner yazma yetkisi, proje silme ve bağımlı satırlar SQLite ve PostgreSQL’de. |
| FR-4 | Owner’ın Owner veya Developer üye eklemesi | Doğrulandı | E-posta ile üye ekleme, rol ve proje izolasyonu testleri. |
| FR-5 | App Store akışından ID ile aktarım | Doğrulandı | Gerçek Apple RSS’den veri alındı ve saatlik iş üzerinden kaydedildi. |
| FR-6 | Rating, text ve date içeren CSV veya JSON aktarımı | Doğrulandı | İki format, geçersiz satır, 10 MB sınırı ve tarayıcıda gerçek CSV yüklemesi. |
| FR-7 | APScheduler ile saatlik aktarım | Doğrulandı | Saat başına bir iş, yeniden başlatma, meşgul proje ve aynı saat içinde tekrar kontrolü. |
| FR-8 | Puan, başlık, metin, tarih, sürüm, ülke ve kaynağı saklama | Doğrulandı | Dosya ve Apple alan eşleme testleri ve kalıcı kayıt. |
| FR-9 | Yinelenen yorumları önleme | Doğrulandı | Proje ve kaynak kimliği, kimliksiz satır için içerik anahtarı, Apple kimlikli yeniden aktarım. |
| FR-10 | Rating, kategori, duygu, tarih ve sürüme göre filtre | Doğrulandı | Birleşik API filtreleri ve sayfalama, tarayıcı kategori filtresi. |
| FR-11 | Yeni yorumları Gemini ile beş kategoriden birine ayırma | Doğrulandı | Artımlı işler sahte sağlayıcıyla, model davranışı PR #13 canlı sentetik koşularıyla doğrulandı. |
| FR-12 | Duygu etiketi ve −1 ile +1 arasında skor | Doğrulandı | Çıktı doğrulama ve veri tabanı regresyonu. |
| FR-13 | En çok 200 karakterlik kök neden | Doğrulandı | Şema ve kanıt etiketleri. Anlamsal ölçüm NFR-30 altında. |
| FR-14 | Başarısız yorumları bekletme ve tekrar işleme | Doğrulandı | Kısmi sonuç kaydı, saatlik kurtarma ve tarayıcıda bekleyen gruba özel yeniden işleme. |
| FR-15 | Manuel kategoriyi yeniden analizde koruma | Doğrulandı | Owner yetkisi, yabancı proje reddi, sonraki analizde `user_edited`. |
| FR-16 | Kategori ve kök neden benzerliğiyle kümeleme | Doğrulandı | Mevcut 0,40 eşiği ve benzerlik testleri. Belirsiz bölünme veya birleşme çakışma olarak raporlanır. |
| FR-17 | En az üç ilişkili yorumdan kart üretme | Doğrulandı | Eşik ve aynı kartın kaynaklarıyla genişlemesi regresyonları. |
| FR-18 | Küme büyüklüğü, puan ve duygu ile öncelik | Doğrulandı | Critical, Moderate ve Low sınır testleri. |
| FR-19 | Kartta kaynak yorum kimlikleri ve özgün alıntılar | Doğrulandı | Proje kapsamlı kaynak endpoint’i ve Chromium’da beş özgün alıntı. |
| FR-20 | To Do, In Progress ve Resolved sütunları | Doğrulandı | Chromium pano kontrolü ve API durum sözleşmesi. |
| FR-21 | Sürükle-bırak ve kalıcı durum | Doğrulandı | Klavyeyle sürükleme sonrasında tarayıcı yeniden yüklemesinde durum kalıcı. |
| FR-22 | Görev oluşturma, düzenleme, silme ve atama | Doğrulandı | CRUD, rol, etkin üye ataması, saklanan kanıtlar ve ekip görev notu testleri. |
| FR-23 | Son tarih ve gecikmiş kartı vurgulama | Doğrulandı | Tarih doğrulaması, çözülen kart ve `is_overdue` testi. UI bu alanı gösteriyor. |
| FR-24 | Panoyu kategori, öncelik ve atanan üyeye göre filtreleme | Doğrulandı | Birleşik filtre ve CSV eşleşme testi, pano filtre bileşeni. |
| FR-25 | Tarih aralığında toplam, kategori, negatif oran ve ilk üç küme | Doğrulandı | Tek SQL anlık görüntüsü, tarih aralığı testi ve Chromium analitik görünümü. |
| FR-26 | Haftalık duygu ve sürüme göre ortalama puan | Doğrulandı | Ağırlıklı hafta testi, API ve analitik ekranı. |
| FR-27 | Admin Gemini anahtarı ve kullanıcı deaktivasyonu | Doğrulandı | Yetki reddi, şifreli kayıt, değer sızıntısı kontrolü ve deaktivasyon sonrası 401. |
| FR-28 | Görev listesini CSV dışa aktarma | Doğrulandı | Filtreyle eşleşme, güvenli hücre biçimi ve indirme API’si. |
| NFR-1 | 5.000 yorumla pano, yorum ve dashboard açılışı 2 saniye | Kısmi | Yerel PostgreSQL API ölçümü var. Aynı veriyle hedef cihaz ve tarayıcıda sayfanın tamamı ayrıca ölçülmeli. |
| NFR-2 | Kart hareketini 500 ms altında kaydetme | Doğrulandı | Yerel Chromium bırakma–API yanıtı 312 ms. PostgreSQL karma yükünde p95 428 ms ve en yüksek 429 ms. |
| NFR-3 | 100 yorumu 15 saniye içinde sınıflandırma | Doğrulandı | PR #13’te 14,060 sn ve 11,685 sn, yinelenen sentetik metinler ve SQL yayını dahil. Yeni canlı ölçüm yapılmadı. |
| NFR-4 | En az 20 eşzamanlı kullanıcıyı hatasız destekleme | Doğrulandı | Yerel PostgreSQL’de 20 bağımsız JWT ile karma API isteği. Sürekli üretim yükü kapsam dışı. |
| NFR-5 | Analiz arka planda ve UI kullanılabilir | Doğrulandı | Board, retry ve import akışları 202 ve `job_id` kullanıyor. Tarayıcı analiz sürerken sayfa değiştirdi. |
| NFR-6 | Parolaları bcrypt ile saklama | Doğrulandı | Hash kontrolü ve doğrulama yanıtında parola sızıntısı testi. |
| NFR-7 | Kayıt ve giriş dışı geçerli JWT, 24 saat süre | Doğrulandı | OpenAPI yollarında yetkisiz token reddi ve süre testi. |
| NFR-8 | Üyelik izolasyonu ve Owner, Developer, Administrator | Doğrulandı | Yetki, proje kapsamı ve admin üyeliğinin otomatik erişim sağlamadığı testler. |
| NFR-9 | Sunucu ortamında veya DB’de şifreli Gemini anahtarı | Doğrulandı | Şifrelenmiş DB değeri, maskeli API durumu, istemciye anahtar değeri dönmüyor. |
| NFR-10 | Dağıtım trafiğinde HTTPS | Kısmi | Yerel sertifikası doğrulanan Uvicorn HTTPS ve PostgreSQL provası. Caddy yapılandırması kontrol edildi. Tam Compose ve üretim yayını açık. |
| NFR-11 | En az sekiz karakter, bir harf ve bir rakam | Doğrulandı | Parola sınırları ve bcrypt UTF-8 bayt sınırı testleri. |
| NFR-12 | Gemini’den takma adları çıkarma ve proje verisini silme | Doğrulandı | Maskeli sağlayıcı girdisi, ham yorumun yetkili erişimi ve veritabanı cascade testi. |
| NFR-13 | Yeni PM’in 10 dakikada proje, aktarım ve kart oluşturması | Açık | Teknik iş akışı mevcut. Yeni bir kullanıcının yönlendirmesiz süreli kabul deneyi yapılmadı. |
| NFR-14 | İngilizce ve tutarlı arayüz | Kısmi | Chromium’da ana ekranlar İngilizce. Tüm hata/boş durumların tasarım denetimi açık. |
| NFR-15 | WCAG 2.1 AA kontrast ve pano klavye kullanımı | Kısmi | Klavyeyle kart sürükleme geçti. Tam kontrast ve WCAG denetimi açık. |
| NFR-16 | Hatalarda neden ve sonraki adım | Kısmi | Dosya, kuyruk, yetki, analiz ve bağlantı hata örnekleri var. Bütün hataların UX denetimi açık. |
| NFR-17 | README kullanıcı rehberi ve temel işlemlerde araç ipucu | Doğrulandı | Güncel README ve ana işlem `Hint` bileşenleri. |
| NFR-18 | Demo/değerlendirme döneminde %99 erişilebilirlik | Açık | İzleme dönemi ve üretim gözlemi bulunmuyor. |
| NFR-19 | Apple veya Gemini arızasında mevcut görünümleri kullanma | Doğrulandı | Apple hatasında veri korunuyor. Gemini kesintisinde tarayıcıda pano ve güncel sonuçlar kullanılabiliyor. |
| NFR-20 | Artan beklemeyle en çok üç LLM tekrarı ve pending | Doğrulandı | Mevcut AI retry ve fallback regresyonları, kalıcı pending kayıtları. |
| NFR-21 | Günlük otomatik yedek ve 30 dakikadan kısa restore | Doğrulandı | Yerel SQLite ve PostgreSQL snapshot/restore provası. Üretim hacmi ve uzak yedek saklama politikası dağıtımda doğrulanmalı. |
| NFR-22 | Python PEP 8 ve JavaScript ESLint kontrolü | Doğrulandı | Ruff biçim ve lint, frontend ESLint ve TypeScript doğrulaması. |
| NFR-23 | Dev/main’e bağımsız ekip üyesi incelemesiyle PR merge | Kısmi | Git geçmişinde PR yolu ve README politikası mevcut. Her tarihsel merge için bağımsız onay kaydı doğrulanmadı. |
| NFR-24 | Import, analiz, görev, pano ve auth ayrımı | Doğrulandı | FastAPI rotaları ve servis ayrımı. Sağlayıcı testte analiz modülünden değiştiriliyor. |
| NFR-25 | Çekirdek backend satırlarında en az %60 birim kapsamı | Doğrulandı | Ruff’tan ayrı olarak D4 birim kapsam kapısı çalıştırıldı. |
| NFR-26 | `/docs` üzerinden otomatik FastAPI OpenAPI | Doğrulandı | Kimlik doğrulamalı `/docs` ve `/openapi.json` ile rota envanteri. |
| NFR-27 | Chrome, Firefox, Edge ve Safari’nin son iki sürümü | Açık | Chromium üzerinde uçtan uca test var. İstenen tarayıcı matrisi tamamlanmadı. |
| NFR-28 | 768 px ve telefona duyarlı görünüm | Kısmi | Chromium’da 390 px pano taşma kontrolü geçti. Tüm ekran ve cihaz matrisi açık. |
| NFR-29 | Windows, macOS, Linux ve Python 3.10 veya sonrası | Kısmi | Linux ve Python 3.12 doğrulandı. Windows ve macOS çalıştırılmadı. Pinned FastAPI, Uvicorn ve Gemini SDK en az Python 3.11 istiyor. |
| NFR-30 | Elle etiketli yorumlarda en az %85 doğru kök neden ve sıfır uydurma | Doğrulandı | PR #13’ün 30 sentetik örneğinde 30 doğru, 0 uydurma. Gerçek mağaza verisine genellenmedi. |
| NFR-31 | Her kartı özgün yorum metnine izleme | Doğrulandı | Sıralı kaynak ilişkileri ve tarayıcıda özgün metin. Projeler arası erişim reddi test edildi. |
| NFR-32 | Bir AI kartını inceleme, atama ve tarihleme en çok üç tıklama | Açık | Atama ve tarih alanları kart ayrıntısında mevcut. Üç tıklama kabul koşulu doğrulanmadı. |
