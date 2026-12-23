# Interface contract

`POST http://127.0.0.1:8000/answer` with `{"question": "..."}` returns 200:

```json
{"status": "answered | refused | needs_detail", "answer": "text with [1] markers", "citations": [{"marker": 1, "title": "...", "url": "https://...", "page": 3, "quote": "..."}], "index_version": "abc123", "pii_redacted": false, "trace_id": "..."}
```

`page` is null for web pages. `GET /health` returns `{"status": "ok", "index_version": "abc123"}`.

`warehouse/out/caseload.json`: array of `{"month": "2026-11", "regional_center": "Alta California", "status": "Active", "low": 100, "high": 100, "suppressed": false}`. Suppressed cells have low 1, high 10, suppressed true.

`forecast/out/forecast.json`: `{"generated": "...", "metrics": {"model": {"mae": 0, "mape": 0}, "last_value": {"mae": 0, "mape": 0}, "drift": {"mae": 0, "mape": 0}}, "forecasts": [{"regional_center": "...", "month": "2026-12", "predicted": 0}]}`.
