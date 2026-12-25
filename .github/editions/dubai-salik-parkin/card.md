<!--hf-->
<p align="center"><a href="https://github.com/taza-ae/dubai-salik-parkin"><img src="img/cover.png" alt="Salik and parking in Dubai: toll gates, tariff history, parking fees and fines. By Taza." width="100%"></a></p>

[![DOI](https://zenodo.org/badge/DOI/{{DOI}}.svg)](https://doi.org/{{DOI}})
<!--/hf-->

# Dubai road tolls (Salik) and public parking (Parkin)

**Every Salik toll gate with its opening date, every toll tariff since 2007 by hour, and the public parking fees, hours,
permits and fines of Dubai**, each record with the law or announcement it comes from.

**[Commute calculator](https://taza-ae.github.io/dubai-salik-parkin/)** · [Map of Dubai homes](https://taza.ae/) · [GitHub]({{GITHUB_URL}}) (Python and JavaScript libraries, tests) ·
[DOI {{DOI}}](https://doi.org/{{DOI}}) ·
<!--hf-->[Kaggle edition](https://www.kaggle.com/datasets/{{KAGGLE_ID}}/dubai-salik-parkin)<!--/hf--><!--kaggle-->[Hugging Face edition](https://huggingface.co/datasets/{{HF_ID}}/dubai-salik-parkin)<!--/kaggle-->

## This edition

Synced from GitHub release [{{REF}}]({{RELEASE_URL}}).

## Files

| File | What it holds |
|---|---|
| `salik_gates.csv` | {{ROWS:data/salik_gates.csv}} toll gates: name, road, opening date |
| `salik_tariffs.json` | Tolls since 2007: hours, Sundays, Ramadan, VAT, gate pairs, the old daily cap |
| `salik_history.csv`, `parkin_history.csv` | What changed, and when |
| `parkin_tariffs.csv`, `parkin_zones.csv` | {{ROWS:data/parkin_tariffs.csv}} fees by zone type and ticket length, off-peak and peak |
| `parkin_special_zones.csv` | {{ROWS:data/parkin_special_zones.csv}} special zones by area: codes, paid hours, whether Sunday is free |
| `parkin_fines.csv`, `salik_violations.csv` | Fines |
| `parkin_subscriptions.csv` | Season permits |
| `DATA-DICTIONARY.md`, `SOURCES.md` | Columns, sources and their reuse terms |

## Limits

Amounts are before 5% VAT unless a column says otherwise; VAT was added to tolls and parking on 1 June 2026. No gate coordinates and no parking zone outlines. Fares of
special zones stand only on the operator's page, which is linked. This is a reference, not a bill.

## About Taza

Taza built the best map of Dubai property in the world: open, free, with an AI chat, on every sale and lease registered in Dubai. **[Open the map](https://taza.ae/)**

Nobody knows Dubai property better. We find the right home, buy it with you, handle payment, mortgage and visas, then furnish, let and manage it. Thousands of clients since 2019. **[What we do for you](https://taza.ae/about/)**

## Credit

`{{CREDIT}}` · CC BY 4.0. Tolls and fees are set by the Government of Dubai and its operators; not endorsed by them.

To cite: Taza, "dubai-salik-parkin: Dubai road tolls and public parking as cited data",
{{GITHUB_URL}}, doi:{{DOI}}.

```bibtex
@misc{taza_dubai_salik_parkin,
  author       = {{Taza}},
  title        = {dubai-salik-parkin: Dubai road tolls and public parking as cited data},
  year         = {2026},
  howpublished = {\url{https://github.com/taza-ae/dubai-salik-parkin}},
  doi          = {{{DOI}}},
  note         = {Source: Taza (https://taza.ae), dubai-salik-parkin}
}
```
