# Competitor card template

A competitor card is stored as a KB entity (`knowledge/entities/competitor/<slug>.json`, schema `methodology/schemas/kb-entity.schema.json`) and written with `mros kb put <file.json>`. Indirect players, substitutes and DIY options use `"type": "alternative"`.

## JSON shape

```json
{
  "type": "competitor",
  "slug": "acme-crm",
  "name": "Acme CRM",
  "aliases": ["Acme", "acme.example"],
  "fetched_date": "2026-11-01",
  "ttl_days": 60,
  "sources": [
    {"url": "https://acme.example/pricing", "title": "Acme pricing", "publisher": "Acme", "notes": "list prices, monthly billing"}
  ],
  "facts": [
    {
      "statement_ru": "Тариф Team стоит 1 990 руб. за пользователя в месяц при оплате помесячно",
      "source_url": "https://acme.example/pricing",
      "quote": "verbatim text copied from the stored snapshot",
      "date": "2026-11-01"
    }
  ],
  "attributes": {
    "layer": "direct",
    "product": "",
    "price_model": "",
    "price_basis": "",
    "segment": "",
    "channels": [],
    "key_messages": [],
    "size": {"revenue": null, "staff": null, "traffic": null, "downloads": null},
    "funding": null,
    "strengths": [],
    "weaknesses": [],
    "gaps": ["revenue: not found in 4 sources checked"]
  },
  "confidence": "medium",
  "caveat": "Traffic not checked: no Similarweb connector",
  "synthetic": false
}
```

Rules:

- Every number or claim in `attributes` must also exist as a fact with a verbatim quote; `attributes` is a summary, `facts` is the evidence.
- `null` plus an entry in `gaps` for anything not found — never a guessed value.
- `layer`: `direct` | `indirect` | `substitute` | `diy`.
- `strengths` / `weaknesses` are observed (from reviews, mystery shopping, pages). Mark review-based ones «прокси».
- No motive statements anywhere in the card.
- Refresh when `mros kb get` prints `STALE`.

## Card fields

| Field | What to record | Typical source type |
| --- | --- | --- |
| Product | What job it does, core capabilities, form factor | company_data |
| Price & model | List prices, billing period, model (subscription, one-off, commission, freemium), normalization basis | company_data |
| Segment | Who it is sold to (as the competitor states it, plus observed customers) | company_data, voice_of_customer |
| Channels | How it sells: self-serve, sales team, partners, marketplaces | company_data, competitor_ads |
| Key messages | Headline promise, top 3 claims, verbatim | company_data, competitor_ads |
| Size | Revenue, staff, traffic, downloads, each with year and source | company_data, b2b_database, digital_demand |
| Funding | Rounds, amounts, dates | media, b2b_database |
| Strengths / weaknesses | From reviews and mystery shopping, Observed only | voice_of_customer, human |

## Report table form

| Игрок | Слой | Продукт | Цена и модель | Сегмент | Каналы | Ключевые сообщения | Размер | Финансирование | Сильные / слабые | Ссылки |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
