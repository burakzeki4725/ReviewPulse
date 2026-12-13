# 10 günlük ekip planı

| Sorumlu | Branch | Dosya sahipliği | İlk hedef |
|---|---|---|---|
| Eylül | feature/ai-analysis | backend/services/review_analyzer.py, clustering.py, task_generator.py; AI testleri | Gemini yapılandırılmış çıktı ve sentetik veri testi |
| Ömer | feature/backend | backend/main.py, database.py, schemas.py, routes, import/scheduler, backend testleri | Gerçek ilişkisel şema, auth, project-scoped API |
| Burak | feature/frontend | frontend/ | Demo board'u genişlet, reviews, login, projects, analytics |

1. gün: herkes kurulum; API_CONTRACT.md onayı. 2–3. gün: modüller, ilk PR ve gerçek API bağlantısı. 4–5. gün: import → analysis → cluster → task → board uçtan uca. 6–7. gün: auth, scheduler, dashboard, kalan Must gereksinimleri. 8–9. gün: test, güvenlik, performans, hata düzeltme. 10. gün: demo, README ve teslim. Her gün kısa senkronizasyon. Şema değişikliklerini birlikte onaylayın.

## Öncelikler
- D2 Must gereksinimleri öncelikli; Should/Could ancak çekirdek akış tamamlandıktan sonra. D2/D3 ile çelişen kapsam değişikliklerini belgeleyin.
- Eylül: kategori/sentiment/root cause doğrulaması, kişisel veri maskeleme, retry, clustering (en az 3), severity, kanıt bağlantısı. Gemini SDK ve model sürümünü doğrula.
- Ömer: kullanıcı/üyelik/rol, JWT ve parola hash, proje izolasyonu, gerçek Review/Analysis/Cluster/Task tabloları, CSV/JSON 10 MB sınırı, dedup, App Store, APScheduler, filtre/pagination, hata yönetimi.
- Burak: mevcut UI bileşenleri, gerçek API, drag-and-drop, görev detayları ve kaynak yorumlar, atama/deadline, analytics. Demo butonları nihai drag-and-drop değildir.
- Ortak: 100 yorum/15 sn, %85 root cause doğruluğu, board 500 ms, 5000 yorumla sayfa 2 sn hedeflerini ölçün; ölçülmemiş başarı iddiası yapmayın. D2 acceptance criteria üzerinden test listesi oluşturun.
