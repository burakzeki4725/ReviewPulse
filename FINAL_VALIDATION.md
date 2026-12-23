# ReviewPulse · final entegrasyon ve test kanıtı

**23 Aralık 2026 · `feature/backend-final-integration` · `dev` tabanı `04547a4`**

PR #13’teki AI servisi ve PR #17’deki backend entegrasyonu bu tabanda zaten birleştirilmişti. PR #18–22’nin ekranları üzerinden sistem testi yapıldı. D2/D3 PDF’leri erişilebilir olmadığından [sayfa numaralı gereksinim incelemesi](REQUIREMENTS_REVIEW.md) kullanıldı. [Final durum tablosu](REQUIREMENTS_FINAL.md) 28 FR ve 32 NFR içerir.

## Bu teslimde tamamlananlar

- Board’daki tam analiz ve artımlı kurtarma artık `202` ve kalıcı `job_id` üzerinden çalışıyor. Pano okunabiliyor ve kart durumları değiştirilebiliyor. İş tamamlanınca açık proje görünümleri yenileniyor. Saatlik aktarımın son durumu ve hatası arayüzde görünüyor.
- Görev notları proje üyelerine açık ve görevle birlikte siliniyor. Kart ayrıntısı özgün kanıtları proje ve görev kapsamlı endpoint’ten okuyor.
- Ortak Python kodu Ruff ile biçimlendirildi. PEP 8 lint kapısı ve biçim kontrolü kurulumuna eklendi. AI servislerinin işlev ve sınıf gövdeleri sözdizimi ağacı karşılaştırmasında `origin/dev` ile eşleşti. Üretim ayarı Gemini 3.5 Flash Lite, compact prompt, batch 20 ve concurrency 2.
- Docker Compose yapılandırması PostgreSQL, FastAPI, Next.js ve Caddy sağlıyor. Ortam dosyası API ve bakım komutlarının ilk importundan önce yükleniyor. Uygulama veritabanı rolü süper kullanıcı yetkisi taşımıyor. [Kurulum ve operasyon](README.md#postgresql-and-https-deployment) · [API sözleşmesi](API_CONTRACT.md#project-scoped-backend-integration)

## Güncel test kanıtı

| Kontrol | Sonuç ve kapsam |
| --- | --- |
| Başlangıç kontrolü | `04547a4` üzerinde 222 backend testi geçti. |
| Final backend | **223 geçti**, 190 önceki regresyon dahil. Backend satır kapsamı **%92,84**. |
| Birim kapsam kapısı | **135 geçti**, **%63,56** satır kapsamı, %60 eşiğinin üzerinde. Birim paketi tüm backend sayımına dahildir. |
| Ek D4 | **24 geçti**. Kimlik, proje izolasyonu, paket ve görev kaynak sözleşmeleri. |
| PostgreSQL 14 | **10 entegrasyon testi geçti**. Kilit, scheduler, proje izolasyonu, rol, silme ve kalıcılık. |
| Gerçek Apple akışı | US storefront, uygulama `284882215`. Bir saatlik dilimde üç taramaya rağmen **1 iş**, **100 yorum**, **100 maske kaydı** ve **100 sahte sağlayıcı analizi**. 3,83 sn bu yerel akışın süresi, canlı Gemini ölçümü kapsamı farklı. |
| Biçim ve üretim derlemesi | Ruff biçim ve lint, frontend ESLint, TypeScript ve Next.js 15.5.29 üretim derlemesi geçti. Linux, Python 3.12 ve Node 24 kullanıldı. |
| Chromium | **7 kontrol grubu** geçti. Giriş/çıkış, boş ekran, arka plan tam analiz, kesinti, gezinirken kurtarma, özgün kaynak, not, gerçek CSV yükleme, klavyeyle kalıcı kart taşıma ve 390 px pano. Son bırakmadan API yanıtına **312 ms**. |

## Yük, dağıtım ve geri yükleme

- **Yerel PostgreSQL yükü.** 5.000 sentetik yorum, 20 farklı JWT ve 80 karma istek; sıfır HTTP hatası. p95 pano 387 ms, ilk yorum sayfası 466 ms, analitik 660 ms ve kart hareketi 428 ms. En yavaş kart isteği 429 ms. Bunlar backend API ölçümleri, bütün sayfanın tarayıcı süresi için kabul kanıtı açık.
- **Yedek ve restore.** PostgreSQL 14 üzerinde uygulamanın günlük yedek çağrısı 0,621 sn, ayrı veritabanına dönüş 0,519 sn. Yorum, kart ve görev notu sorguyla doğrulandı. SQLite geri yükleme ve mevcut hedefi koruma da regresyon paketinde geçti. Süreler küçük sentetik veritabanına ait.
- **HTTPS ve konteynerler.** Compose yapılandırması doğrulandı ve backend imajı derlendi. Yerel güven zinciriyle Uvicorn HTTPS üzerinden kayıt, JWT korumalı sağlık ve OpenAPI uçları çalıştı. PostgreSQL kurulum betiği, süper kullanıcı olmayan uygulama rolüyle aynı provada çalıştı. Cloud Docker’ın disk sınırı frontend imajını ve tam Compose çalıştırmasını tamamlamayı engelledi. Üretim alan adı, dış sertifika ve açılış sonrası gözlem ayrıca gerekiyor.

### Yinelenebilir komutlar

Komutları repo kökünde çalıştır. Gerçek Gemini anahtarı gerektiren ölçümler tarihsel raporlarda ayrı tutuluyor.

```bash
ruff format --check backend tests
ruff check backend tests
python -m coverage run -m pytest -q
python -m coverage report
bash tests/d4/run_components.sh
python -m pytest -q backend/tests/acceptance_auth.py tests/d4/recheck_auth.py tests/d4/zip_contract.py tests/d4/recheck_links.py
REVIEWPULSE_TEST_POSTGRES_URL=postgresql://USER@HOST/TEST_DB python -m pytest -q backend/tests/test_backend_integration.py
(cd frontend && npm ci && npm run lint && npm run build)
```

`REVIEWPULSE_TEST_POSTGRES_URL` yalnızca geçici veritabanı oluşturup silebilen izole bir test sunucusunu göstermeli. Tarayıcı testi, derlenmiş Next sunucusuna ve sahte sağlayıcılı geçici API’ye bağlanır. Gerekirse test portunu `REVIEWPULSE_SMOKE_API_PORT`, yerel Chromium yolunu `REVIEWPULSE_SMOKE_BROWSER` ile ayarla. Next derlemesindeki `NEXT_PUBLIC_API_URL` aynı API portunu göstermeli. [D4 çalıştırma rehberi](tests/d4/README.md)

## PR #13 ve AI kabul sınırları

- Eski süreç içi kilit çok worker’lı çalışmada aynı analizi yineleyebiliyordu. Yeni kalıcı kuyruğun dışındaki API yolları da ortak proje kilidini kullanır. [Orijinal PR kodu](https://github.com/burakzeki4725/ReviewPulse/blob/cb1e94b21d0ff559fbe05e82692f497f7ca4de61/backend/services/pending.py#L15-L32)
- Yayın sırasında kart alanlarının yeniden yazılması manuel düzenlemeleri kaybettirebiliyordu. Backend düzenlenen alanları muhafaza eder. Belirsiz küme bölünmesi veya birleşmesi otomatik karara kapalıdır ve `409` ile görünür. [Orijinal eşleştirme](https://github.com/burakzeki4725/ReviewPulse/blob/cb1e94b21d0ff559fbe05e82692f497f7ca4de61/backend/database.py#L198-L248)
- Metadata değişiklikleri eski retry anlık görüntüsünü geçersiz kılabiliyordu. `POST /analysis` güncel artımlı akışı açar, eski senkron sözleşme geriye dönük kullanım için durur. [Orijinal retry](https://github.com/burakzeki4725/ReviewPulse/blob/cb1e94b21d0ff559fbe05e82692f497f7ca4de61/backend/services/pending.py#L54-L76)
- Eylül’ün 100 yorumluk canlı sentetik koşuları 14,060 sn ve 11,685 sn. Küçük sentetik insan değerlendirmesinde 30/30 doğru kök neden ve sıfır uydurma kaydedildi. Yeni değerlendirme gerçek kullanıcı doğruluğu veya Gemini gecikmesi ölçmedi. [AI final raporu](AI_FINAL_REPORT.md) · [Performans](PERFORMANCE_REPORT.md) · [Doğruluk](ACCURACY_REPORT.md) · [Servis sözleşmeleri](AI_INTEGRATION.md)

## Arşiv · önceki tek proje doğrulaması

**14 December 2026 · feature/ai-analysis · dev base a4ef4b9**

**Decision.** The AI feature is ready for code review. Full release acceptance remains open. This report describes a single-project demonstration and records validation evidence from the feature workspace.

## Evidence at a glance

| Scope | Verified outcome |
|---|---|
| Human assessment | 30 unique synthetic predictions, 30 correct, zero incorrect and zero invented claims. 100% on these examples with ChatGPT assistance. D2 §4.7 NFR-30 is met on this hand-scored set. No independent replication or generalization to real users |
| Automatic checks | Category 29/30, sentiment 30/30, root-cause keywords 20/21 and exact labels 9/9. Combined proxy 29/30. Score consistency and completeness each 30/30 |
| Recorded live demo | A single Board action returned 20 analyses, seven groups, four tasks and no pending IDs. Two provider requests, no retry. The earlier 100-review benchmark remains 149.770 s, exceeding the 15 s limit |
| Grouping | Review 10 and the other navigation summaries shared just two normalized words. Their cosine similarity of 0.3849 fell below 0.40. The card includes IDs 11–13. The clustering code is unchanged |
| Browser | All review fields, analytics, task priorities, status after reload and earlier failure recovery were checked. Additional duplicate tests used isolated storage. The original card state was restored |
| Regression | Compilation, 72/72 pytest cases, 448/448 measured backend statements, TypeScript and 7/7 generated production pages passed. Four mocked browser groups passed |
| Dependencies | Next.js 15.5.29 with scoped PostCSS 8.5.35 and sharp 0.35.6. Full and production npm audits found zero known vulnerabilities. The backend audit found none in 43 packages. The original prototype retains its previous dependencies |
| Git baseline | At validation, remote dev was a4ef4b9 and main was 80c552f. No additional team branch or new PR head was visible. Integration requires peer review |
| Privacy | The frozen synthetic inputs, predictions, metrics and unchanged judgments support offline scoring. Credentials, databases, backups, caches, installed packages and detailed provider logs stay local |

## Remaining decisions

1. **Performance.** NFR-3 failed. Review the existing latency and retry evidence before any separately approved retest. A background job can improve usability without meeting the timing requirement.
2. **Design.** Keep deterministic task titles and descriptions as agreed. Document the difference from the UC-02 Gemini wording in the team design. Evaluate paraphrases offline before considering a threshold change.
3. **Integration.** Compare Ömer’s project-scoped schema, authorization, imports, scheduled recovery and jobs before replacing demo storage. Reconcile Burak’s app routes, task details, source excerpts, drag interaction, assignment, deadlines and date-range analytics with the patched dependency files. Unpublished work is unverified.
4. **Acceptance.** Verify the remaining performance, platform, accessibility, style and release requirements against the combined build. Retain peer review and confirm the D3 submission receipt separately. The matrix has 10 completed, 20 partial, 29 unverified and one missed measured target across 60 requirements.

[Accuracy and scoring](ACCURACY_REPORT.md) · [Regression and security](TEST_REPORT.md) · [Requirements matrix](REQUIREMENTS_REVIEW.md) · [Integration guide](INTEGRATION_GUIDE.md) · [Performance history](PERFORMANCE_REPORT.md)

On the validated integration machine the local [Board](http://127.0.0.1:3001/board), [Reviews](http://127.0.0.1:3001/reviews) and [Analytics](http://127.0.0.1:3001/analytics) read persisted data. Loading them does not require another inference. The [API documentation](http://127.0.0.1:8001/docs) includes quota-consuming actions. Keep both services on loopback.
