# Ortak API sözleşmesi (öneri, v0.1)

JSON alanları snake_case. Backend schemas.py ve /docs mevcut demo için kaynak. Nihai endpoint'ler aşağıda öneri; ekip onaylamalı. Demo sadece project 1, auth yok; diğerleri henüz uygulanmadı.

| Method | Path | İşlev | Durum |
|---|---|---|---|
| GET | /health | Sağlık kontrolü | Demo hazır |
| GET | /api/projects/1/reviews | Örnek yorumlar | Demo hazır |
| GET | /api/projects/1/tasks | Görevler | Demo hazır |
| PATCH | /api/projects/1/tasks/{task_id}/status | {"status":"Resolved"} | Demo hazır |
| POST | /api/auth/register | email, password | Plan |
| POST | /api/auth/login | email, password → access_token | Plan |
| GET/POST | /api/projects | Projeler | Plan |
| POST | /api/projects/{id}/reviews/upload | multipart file | Plan |
| POST | /api/projects/{id}/reviews/import | App Store import job | Plan |
| GET | /api/projects/{id}/jobs/{job_id} | İş durumu | Plan |
| GET | /api/projects/{id}/reviews | Filtre, sayfalama | Plan |
| POST | /api/projects/{id}/analysis | Analiz başlat | Plan |
| GET/POST | /api/projects/{id}/tasks | Görevler | Plan |
| PATCH/DELETE | /api/projects/{id}/tasks/{task_id} | Görev yönetimi | Plan |
| GET | /api/projects/{id}/analytics | Dağılım ve trend | Plan |

Nihai API: Authorization: Bearer <token>, proje üyeliği ve rolü backend'de kontrol edilmeli. 401/403/404/422 hata durumları. Arka plan işleri 202 + job_id döndürmeli (öneri).

Review: id, rating (1–5), title, text, date, app_version, country, source. Analysis: review_id, category (Crash/Bug, UX/UI, Billing/Subscription, Feature Request, Other), sentiment (Positive, Neutral, Negative), score (-1..1), root_cause (max 200; yetersiz kanıt: Not enough information). Task: id, title, description, category, priority (Critical, Moderate, Low), status (To Do, In Progress, Resolved), review_ids, assignee_id, due_date. Nihai modellerde project_id, cluster_id, analysis status ve user override eklenmeli.

AI arayüzleri: analyze_reviews(list[Review]) → list[Analysis]; cluster_reviews(list[Analysis]) → list[list[int]] (review ID); generate_tasks(reviews, analyses, clusters) → list[Task]. Şimdilik NotImplementedError; kalıcı ID ve dedup backend sorumluluğu. Bu sözleşme D3'ün önerilen mimarisini temel alır; isimler ve endpoint'ler ekip kararıdır.
