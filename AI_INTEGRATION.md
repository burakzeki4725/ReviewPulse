# AI servisleri · ekip entegrasyonu

## Entegrasyon kararı · 21 Aralık 2026

Yerel özellik dalındaki üretim varsayılanı `gemini-3.5-flash-lite`, sadeleştirilmiş istem, grup boyutu 20 ve paralel çalışan sınırı 2. Gerektiğinde sırasıyla `gemini-3.5-flash` ve `gemini-3.6-flash` denenir. Tek grup için en fazla üç tekrar ve 2/4/8 saniye bekleme korunuyor. Standart istemli önceki adayın 1011 hatası ayrı kayıtta duruyor. Yeni özet ChatGPT destekli manuel değerlendirmeyi geçti. 30/30 doğru, sıfır uydurma ve iki gerçek koşuda 100/100 kayıt doğrulandı. Süreler 14,060 ve 11,685 saniye. Arayüzde sabit 15 saniyelik bitiş garantisi vermeyin.

Mevcut HTTP sözleşmeleri ve SQL yapısı bu ayar değişikliğiyle değişmedi. Model seçimini ve istemi sunucu yönetir. Normal uygulama yolunda profil veya sabit model seçimi gerekmiyor. Kullanıcı tarafından daha önce doğrulanmış ve değişmemiş girdiler artımlı akışta korunur. Ayar değişikliği tek başına toplu tekrar analiz başlatmaz. Tam yenileme mevcut proje sahibinin bilinçli işlemidir.

| Sorumluluk | Bekleyen iş | Birlikte doğrulanacak sonuç |
|---|---|---|
| Backend | Dosya ve mağaza aktarımını maskeleme kancasıyla bağlamak, saatlik işi koordine etmek, düzenleme rotasına yetki denetimi eklemek | Aynı projede tek iş, tekrar yüklemede sıfır yeni çıkarım, diğer proje etkilenmeden kurtarma |
| Frontend | Etkin proje ID’sini iletmek, kategori düzeltmesi ve kullanıcı işaretini göstermek, kuyruk ve pano görünümünü yenilemek | Bekleyen yorum için eski analiz gösterilmez. Düzeltme yeniden analizden sonra da görünür |
| AI | Entegre sürümde bekleyen iş, maskeleme ve kategori korumasını sahte sağlayıcıyla yeniden kontrol etmek | Kararlar tam çıktı metnine bağlı kalır. Süre, kayıt, eksik ID ve bekleyen işler ayrı raporlanır |

Birleştirme öncesi `backend/main.py`, `backend/models.py` ve `backend/database.py` üzerindeki eşzamanlı değişiklikleri kontrol edin. Şema oluşturma sırası, proje filtresi, kullanıcı düzeltmeleri, kaynak ilişkileri ve işlem sınırları korunmalı. Frontend tarafında `frontend/lib/api.ts` ve `frontend/lib/types.ts` sözleşmelerini karşılaştırın.

## Backend · import ve saatlik iş

Mevcut HTTP sözleşmeleri korundu. `backend.database.init_db()` mevcut tablolara sütun eklemeden `analysis_versions`, `review_masks` ve `ai_generated_tasks` tablolarını oluşturur. Migration kullanılan dağıtım ortamında aynı modelleri migration'a dahil edin. Eski kayıtların girdi sürümü bilinmediği için ilk otomatik senkronizasyon bir defaya mahsus tekrar analiz gerektirebilir. Büyük projelerde önce kapsamı ve kotayı kontrol edin.

1. Proje yetkisini doğrulayın. Dış kaydın aynı proje içinde sabit bir `external_id` ile eklenmesini veya güncellenmesini sağlayın. Tekrarlanan dış kayıt için yeni dahili ID üretmeyin.
2. Ekleme ve düzenleme işleminde gerçek takma adı yalnızca import sınırında kullanın. Aynı transaction içinde ID alındıktan sonra maskeleme konumlarını kaydedin. Özgün kanıtı koruyun. Bilinen takma adı kaybettiyseniz boş değerle eski maskeyi geçersiz kılmayın.
3. Import commit edildikten sonra ve saatlik çalışmada aynı proje için `sync_project(project_id)` çağırın. Bloklayan servis bir arka plan çalışanına aittir. Çağıran taraf yetkilendirme, zamanlama, tekrar sıklığı ve eşzamanlı iş yönetiminden sorumludur.

```python
from backend import database
from backend.services.privacy import register_nickname
from backend.services.pending import sync_project

# Import işleminin transaction sınırı
with database.get_session_local().begin() as db:
    db.add(review)  # Aynı oturumda hazırlanmış ORM kaydı
    db.flush()
    register_nickname(db, review, nickname)

# Commit sonrasında arka plan işinde
result = sync_project(project_id)
```

`register_nickname` özgün takma adı ayrıca saklamaz. Başlık ve metin içinde bulunan konumları ve girdi özetini tutar. Şema takma adı dışarı serileştirmez. Daha önce takma adı saklanmamış metinlerde bilinmeyen düz isimler otomatik belirlenemez. Kayıt değiştiği halde maske yenilenmediyse işlem model çağrısından önce durur. Ham metinleri, istemleri, erişim bilgilerini ve tüm servis dönüşünü loglamayın.

| Olay | Çağıranın davranışı |
|---|---|
| `status=idle`, `processed=0` | Yeni iş yok. Çıkarım yapılmaz. |
| `status=success` | `processed` sadece o turdaki yeni analizi sayar. `total_analyses` tüm anlık görüntüyü kapsar. Güncel pano için kayıtlı görevleri yeniden okuyun. |
| `IncompleteAnalysis` | Geçerli sonuçlar kaydedildi. Hatalı ID'ler bekliyor. Eski pano korunur. Sonraki planlı çalışmada aynı servisi çağırın. |
| `AnalysisConflict` | Aynı süreçte proje meşgul veya sonuç sırası geçersiz. Üst üste çalıştırmayın. |
| `database.ClusterConflict` | Maske güncelliği, çalışma sırasında girdi değişikliği veya belirsiz kart eşleşmesini inceleyin. Transaction geri alınır. |
| `LookupError` | Proje veya analiz bulunamadı. Silinmiş proje için işi durdurun. |

Parmak izi modele sunulan başlık, metin ve puanı izler. Tarih, durum veya küme bağlantısı tek başına tekrar çıkarım gerektirmez. İşlem sürerken eklenen satır sonraki turda alınır. Düzenlenen eski girdi için güncelliğini kaybetmiş sonuç yayımlanmaz. Kilit aynı Python sürecinde proje bazındadır. Birden çok API süreci ya da ayrı scheduler kullanıldığında ortak iş kuyruğunda proje başına tek aktif iş veya paylaşımlı kilit gerekir. İstemci tarafında modeli tekrar tekrar çağırarak yoklama yapmayın.

Mevcut `POST /api/projects/{project_id}/analyze` bilinçli tam yenilemeyi korur. Tüm yorumları yeniden gönderebilir. `POST /api/projects/{project_id}/analyses/retry` yalnızca aynı anlık görüntüdeki bekleyenleri işler. Girdi değiştiğinde 409 dönebilir. İçe aktarmada ve zamanlanmış çalışmada bu iki rotayı otomatik tetiklemeyin.

## Mevcut HTTP sözleşmesi

Tüm yollar `/api/projects/{project_id}` öneki alır. İstemci oturumun Bearer token'ını kullanır. Proje kimliğini etkin seçimden geçirin. Üye kontrolü ve sahiplik sunucuda yapılır. Kaynaklar `backend/main.py`, `backend/auth.py`, `backend/schemas.py`, `frontend/lib/api.ts` ve `frontend/lib/types.ts`.

| Yöntem ve yol | Yetki | İstemci işlevi | Başarılı yanıt |
|---|---|---|---|
| GET /reviews | Üye | getReviews | Projenin özgün yorumları |
| GET /analyses | Üye | getAnalyses | Analysis dizisi. Yorumla eşleştirme anahtarı review_id |
| GET /analyses/pending | Üye | getPending | PendingState. status değeri idle veya Pending analysis, pending_review_ids sayı dizisi |
| GET /tasks | Üye | getTasks | Kalıcı kartlar ve sıralı review_ids |
| POST /analyze | Proje sahibi | analyzeReviews | Gövde yok. Tam yenileme ile AnalysisSummary |
| POST /analyses/retry | Proje sahibi | retryPending | Gövde yok. AnalysisSummary veya iş yoksa idle ve boş pending_review_ids |

`AnalysisSummary` içinde `status="success"`, `total_reviews`, `total_analyses`, `total_clusters`, `total_tasks`, `analyses`, `clusters` (yorum ID dizilerinin dizisi) ve `tasks` bulunur. `sync_project` içindeki `processed` sayacını HTTP yanıtında beklemeyin. `Analysis` için `review_id`, `category`, `sentiment`, `score`, `root_cause`, `user_edited` kullanılır. Dahili `id` boş olabilir.

- 401 geçersiz oturum, 403 üyelik veya sahiplik eksikliği, 404 bulunmayan proje, 409 kilit, değişen veri veya kart eşleşme sorunu, 422 geçersiz istek, 503 geçici AI sorunu anlamına gelir. 503 sonrası kayıt ve kuyruğu tekrar okuyun. Otomatik tam yenileme başlatmayın.
- `frontend/lib/api.ts` varsayılan proje 1 ile çalışıyor. Proje değişiminde `getReviewResults(projectId)` ve `getTasks(projectId)` çağrılarına aynı seçili ID'yi verin. Önceki projenin geç dönen sonuçlarını yeni ekrana uygulamayın. Kuyruktaki ID'nin eski sonucu veritabanında durabilir. İstemci bu ID'leri güncel sonuç listesinden dışlıyor.
- `frontend/lib/types.ts` içindeki `Analysis` tipi henüz `user_edited` alanını tanımlamıyor. Kategori arayüzünü bağlarken sunucunun döndürdüğü boolean alanı tipe ekleyin. Düzenleme yetkisi için ürünün rol kararını uygulayın.

## SQL bağımlılıkları ve birleşim noktaları

| Kayıt | Bağımlılık ve korunacak davranış |
|---|---|
| reviews | project_id ile kapsamlandırın. external_id boş olabiliyor. Kaynakta kalıcı ID yoksa import katmanında tekrar yükleme politikası belirleyin. |
| review_masks | review_id başına digest ve spans. ReviewCreate ya da ORM üzerinde kalıcı nickname sütunu yok. Takma adı import kaynağından ayrı alın ve flush sonrası register_nickname çağırın. |
| analysis_results, analysis_versions | review_id başına bir analiz ve başarılı girdinin digest değeri. user_edited yalnızca yetkili düzeltmeyle işaretlenir. |
| pending_analysis | review_id ve snapshot. Başarısız işi en son başarılı sonuçtan ayrı takip edin. |
| tasks, clusters, cluster_sources | task.cluster_id ve sıralı review_id bağlantıları. Durum, assignee_id ve due_date AI tarafından sıfırlanmamalı. |
| ai_generated_tasks | task_id ile otomatik üretilen kartın kaynağını tanımlar. Eski ve elle eklenen kartlara toplu işaretleme yapmayın. |

Silmede bağımlı kayıtların temizlenmesi için dış anahtar kısıtları etkin olmalı. `backend/models.py`, `database.py` ve `main.py` backend ile ortak dosyalardır. Yeni import ve migration çalışmalarıyla birleştirirken kayıt sırası, proje filtresi, maskenin yenilenmesi ve transaction sınırlarını karşılaştırın. `record_incomplete` ve `publish_analysis` servis içi yazma işlemleridir. Scheduler bunları doğrudan çağırmamalı.

## Backend ve frontend · manuel kategori

Önerilen, henüz eklenmemiş rota `PATCH /api/projects/{project_id}/reviews/{review_id}/analysis/category`. Mevcut `AnalysisCategoryUpdate` gövdesi örneği `{"category":"UX/UI"}`. Projeye üyeliği ve düzenleme yetkisini sunucuda doğruladıktan sonra `backend.services.pending.correct_category(project_id, review_id, body.category)` çağırın. Dönüş tipi `Analysis`. Başarıda `user_edited=true`. Mevcut proje yetki kurallarına uygun 401/403, bulunamayan kayıt için 404, çakışmada 409, geçersiz kategori için 422 kullanılması önerilir. Servis doğrudan internet erişimine açılmamalıdır.

- Düzeltme Gemini çağrısı yapmaz. Başka projeye ait ID reddedilir. Düzeltmeden sonra güncel tam veri varsa kartlar aynı transaction içinde yeniden hesaplanır. Eksik veya eski girdiler varsa bir sonraki başarılı senkronizasyon panoyu yeniler.
- Manuel kategori kalıcıdır. Sonraki analiz duygu, skor ve nedeni yenileyebilir. Model çıktısı düzenleme bayrağını ya da veritabanı kimliğini belirleyemez.
- Frontend tarafında başarılı yanıtta analizleri ve görevleri yeniden oku, filtreleri ve istatistikleri güncelle. Kayıtlı düzeltmeyi görünür tut. Bekleyen iş için mevcut `GET /api/projects/{project_id}/analyses/pending` çağrısını kullan. Çakışmada kullanıcıya yenileme seçeneği sun.
- Üç kanıt eşiği yeni kart içindir. Bilinen otomatik kartın kaynakları azalırsa mevcut durum, sorumlu ve tarih korunur. Eşleşen kaynak kalmadığında tarihsel kanıt saklanır ve açıklama bunu belirtir. Önceden oluşturulmuş ve otomatik olduğu işaretlenmemiş kartlara geriye dönük kaynak temizliği uygulanmaz. Belirsiz birleşimler elle incelenmelidir.

## Birlikte kabul deneyi

Geçici veritabanında aynı dosyayı iki defa içe aktarın. Üç benzer yorumdan tek kart çıkmalı, ikinci tur sıfır istekle bitmeli. Durum, atama ve tarih belirleyip bir yorum daha ekleyin. Aynı kart dört kaynakla görünmeli. Ardından kategori düzeltmesi, kısmi kesinti, yeni import ve kurtarma senaryolarını deneyin. Diğer projenin sonuçları değişmemeli. Profil çıktısında ve sahte sağlayıcıya giden yükte özel test değerleri görünmemeli. Bu deneyi önce çevrimdışı gerçekleştirin.

Otomatik testler `backend/tests/test_incremental.py` ve `backend/tests/test_ai_final_unit.py` altında. Gerçek import rotası, scheduler ve kategori arayüzü bu değişiklikte uygulanmadı.
