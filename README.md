<p align="center">
  <a href="https://taza-ae.github.io/dubai-salik-parkin/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="img/cover-dark.jpg">
      <img src="img/cover-light.jpg" alt="Salik and parking in Dubai: a paper model of a road with a toll gantry and a row of parking spaces. By Taza, taza.ae." width="100%">
    </picture>
  </a>
</p>

# dubai-salik-parkin: Dubai road tolls and public parking as cited data

Every Salik toll gate with its opening date, every toll tariff since 2007 hour by hour, the public parking fees, hours,
permits and fines, and one function that adds them up: what a commute costs in a month. Python and JavaScript, no
dependencies, the same answers in both. Every figure names the law or announcement it comes from.

<!-- gen:headline -->
**The same drive to work, two toll gates each way at peak hours, cost AED 336 in November 2024, AED 480 in November 2025 and AED 529.20 in November 2026.** Per working day that is AED 16.00, then 24.00, then 25.20: [variable pricing from 31 January 2025](https://www.salik.ae/en/news/salik-announces-implementation-of-variable-toll-pricing-effective-january-31-2025), then [5% VAT from 1 June 2026](https://www.salik.ae/en/news/Salik-to-Apply-VAT-on-Toll-Tariffs-Starting-1-June-2026).
<!-- /gen:headline -->

**[Open the calculator](https://taza-ae.github.io/dubai-salik-parkin/)** · [Python and JavaScript](#quick-start) · [The data](#what-is-in-it) · [Facts to quote](FACTS.md) · [Sources](SOURCES.md) · [Homes and rents across Dubai on taza.ae](https://taza.ae/dubai/)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="figures/commute-month-dark.svg">
    <img src="figures/commute-month-light.svg" alt="Bar chart: the same commute through two toll gates each way at peak hours, one month of working days, in November 2024, 2025 and 2026. The figures are in the paragraph above." width="680">
  </picture>
</p>

## A sample

The same drive with a car parked at work, worked out by the library:

<!-- gen:sample -->
| November 2026, 21 working days | Tolls | VAT on tolls | Parking | Month | A day |
|---|---|---|---|---|---|
| Tolls only | 504 | 25.20 | 0 | **529.20** | 25.20 |
| + street parking, zone C, 8:30 to 17:30 | 504 | 25.20 | 639.45 | **1168.65** | 55.65 |
| + plot parking, zone D, 8:30 to 17:30 | 504 | 25.20 | 441 | **970.20** | 46.20 |
| + one-month permit for plots (AED 250 + 5%) | 504 | 25.20 | 262.50 | **791.70** | 37.70 |
<!-- /gen:sample -->

Nine hours on the street is longer than one ticket allows, so the library flags it: a plot, a permit or a private car
park is the usual answer.

## The price of an hour

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="figures/day-prices-dark.svg">
    <img src="figures/day-prices-light.svg" alt="Chart of prices hour by hour. A Salik crossing costs AED 6 from 6 to 10 am and 4 to 8 pm, AED 4 at other paid hours and nothing from 1 to 6 am, Monday to Saturday; on Sunday it is AED 4 at every paid hour. A premium street space costs AED 6 an hour from 8 to 10 am and 4 to 8 pm, AED 4 at other paid hours, and is free from 10 pm to 8 am. In Ramadan both timetables shift." width="812">
  </picture>
</p>

Toll and parking peaks overlap but are not the same: the morning toll peak starts two hours before parking does.

## Quick start

```python
# from this repository: PYTHONPATH=python
import dubai_salik_parkin as sp

sp.salik_toll("2026-12-22T08:15")            # {'aed': 6.0, 'vat': 0.3, 'total': 6.3, 'band': 'peak', ...}
sp.parking_day("D", "08:30", "17:30", on="2026-12-22")["total"]    # 21.0, a day ticket for a plot

sp.commute_month(
    "2026-11",
    out={"time": "08:15", "gates": ["Al Barsha", "Al Safa North"]},
    back={"time": "18:15", "gates": ["Al Safa North", "Al Barsha"]},
    parking={"zone": "D", "arrive": "08:30", "leave": "17:30"},
)["total"]                                    # 970.2
```

```js
import { commuteMonth, salikToll } from "./js/src/index.js";

salikToll("2024-06-04T08:15").total;          // 4, the flat toll before 31 January 2025
commuteMonth("2026-11", { time: "08:15", gates: ["Al Barsha"] }, { back: { time: "18:15", gates: ["Al Barsha"] } }).total;  // 264.6
```

Days off and public holidays are passed in (`holidays`, `leave_days`), because the country confirms them year by year.

## What is in it

| File | What it holds |
|---|---|
| [`data/salik_gates.csv`](data/salik_gates.csv) | The ten toll gates: name, road, opening date |
| [`data/salik_tariffs.json`](data/salik_tariffs.json) | Toll tariffs since 2007: hours, Sundays, Ramadan, VAT, the old daily cap, gates charged once as a pair, the free hours Al Maktoum Bridge once had |
| [`data/salik_history.csv`](data/salik_history.csv) | What changed in the toll system, and when |
| [`data/salik_violations.csv`](data/salik_violations.csv), [`data/salik_fees.csv`](data/salik_fees.csv) | Fines with their grace periods; the tag and its fees |
| [`data/parkin_zones.csv`](data/parkin_zones.csv), [`data/parkin_tariffs.csv`](data/parkin_tariffs.csv) | The nine standard zone types and the fee for every ticket length, off-peak and peak |
| [`data/parkin_rules.json`](data/parkin_rules.json) | Paid hours, peak hours, free days, longest stays, normal and Ramadan |
| [`data/parkin_special_zones.csv`](data/parkin_special_zones.csv) | The other zone letters on signs: what kind of place each is for, with a link to the operator's fares |
| [`data/parkin_tariff_history.csv`](data/parkin_tariff_history.csv), [`data/parkin_history.csv`](data/parkin_history.csv) | The fee schedules of 2016, 2020 and 2025, and the events between them |
| [`data/parkin_fines.csv`](data/parkin_fines.csv), [`data/parkin_subscriptions.csv`](data/parkin_subscriptions.csv) | Parking fines and season permits |
| [`data/ramadan.csv`](data/ramadan.csv) | First and last day of Ramadan as announced |
| [`data.json`](data.json) | All of it in one file, as the libraries read it |

Columns are explained in [`DATA-DICTIONARY.md`](DATA-DICTIONARY.md); each record carries the ids of its sources, and
[`SOURCES.md`](SOURCES.md) lists every source with its date, the date we read it and its reuse terms.

### Toll gates

<!-- gen:gates -->
| Gate | Road | Opened |
|---|---|---|
| Al Garhoud | Sheikh Rashid Road | 1 July 2007 |
| Al Barsha | Sheikh Zayed Road | 1 July 2007 |
| Al Safa North | Sheikh Zayed Road | 9 September 2008 |
| Al Maktoum | Umm Hurair Road | 9 September 2008 |
| Al Mamzar North | Al Ittihad Road | 15 April 2013 |
| Al Mamzar South | Al Ittihad Road | 15 April 2013 |
| Airport Tunnel | Beirut Street | 15 April 2013 |
| Jebel Ali | Sheikh Zayed Road | 24 October 2018 |
| Business Bay Crossing | Al Khail Road | 24 November 2024 |
| Al Safa South | Sheikh Zayed Road | 24 November 2024 |
<!-- /gen:gates -->

### Parking zones

Fees in AED before 5% VAT. "At peak" is 8 to 10 am and 4 to 8 pm.

<!-- gen:zones -->
| Zone | What it is | 1 hour | 1 hour at peak | 4 hours | 24 hours |
|---|---|---|---|---|---|
| A | Street parking, category one | 4 | 4 | 16 | no ticket |
| AP | Street parking, category one, premium | 4 | 6 | 16 | no ticket |
| B | Parking plots, category one | 3 | 4 | 12 | 30 |
| BP | Parking plots, category one, premium | 3 | 6 | 12 | 40 |
| C | Street parking, category two | 2 | 4 | 11 | no ticket |
| CP | Street parking, category two, premium | 2 | 6 | 11 | no ticket |
| D | Parking plots, category two | 2 | 4 | 7 | 20 |
| DP | Parking plots, category two, premium | 2 | 6 | 7 | 30 |
| MS | Multi-storey car parks | 5 | 5 | no ticket | 40 |
<!-- /gen:zones -->

## How it is worked out

- **Tolls** follow the gate, the minute and the day: the band the crossing falls in, the Sunday rate, the Ramadan
  timetable, the pair rule (Al Mamzar and Al Safa gates are charged once in one direction within an hour), and VAT from
  1 June 2026, added to each toll.
- **Parking** follows the fee schedule of [Executive Council Resolution No. 46 of 2025](https://dlp.dubai.gov.ae/Legislation%20Reference/2025/Executive%20Council%20Resolution%20No.%20(46)%20of%202025%20Regulating%20Car%20Parks.pdf).
  Each started hour is priced at the rate in force when it starts; in a plot the 24-hour fee is used when it is cheaper.
- **A month** is your working days, less holidays and leave, each priced on its own date, so a month in which a tariff
  changed is split on the right day.
- Money is counted in whole fils, so sums never drift.

## Tests

```bash
python3 tools/build.py --check && python3 -m unittest discover -s python/tests
cd js && npm test
```

81 cases worked out by hand from the sources, each with its reason ([`tests/golden.json`](tests/golden.json)), and 1,220
generated ones ([`tests/vectors.json`](tests/vectors.json)) that both languages must answer alike.

## What it does not do, on purpose

- No coordinates of gates and no outlines of parking zones: the signs and the operators' own maps are the authority.
- No fares for the special zones run on private or developer land: they stand only on the operator's page, which we link.
- No account access, no bill checking, no route planning. You say which gates you pass.

## Limits

- It is an estimate, not a bill. Salik and Parkin decide what is charged.
- How a ticket that runs from an off-peak into a peak hour is priced is not spelled out in the schedule; the rule above is our reading.
- VAT is applied to parking for the whole period the library covers, from 4 April 2025. The first day of VAT on parking
  was not found in an official text.
- Ramadan parking peak hours come from a resolution issued on 18 May 2026, after that year's Ramadan. The resolution
  charges the evening to midnight; one operator page shortens it to 10 pm. The resolution is followed.
- Ramadan dates are included for 2025 and 2026. For later years pass `ramadan=True` or `False`.
- The exact boundary days of the free hours at Al Maktoum Bridge in 2008 and 2021-2022 are our reading of the announcements.
- The laws' "ten days" and the operator's "ten working days" differ for the tag grace period; both are noted in the table.

## FAQ

**How much is Salik now?** AED 6 from 6 to 10 am and 4 to 8 pm, AED 4 at other paid hours, free from 1 to 6 am; AED 4 at
every paid hour on Sundays. Since 1 June 2026 add 5% VAT: 6.30 and 4.20.

**Is parking free on Sunday?** Yes, on streets and in plots, and on public holidays. Multi-storey car parks charge every day.

**What do the letters on parking signs mean?** A and C are streets, B and D are plots; A and B are the dearer category.
A second letter P marks a premium space, which costs more at peak hours.

**Do electric cars pay Salik?** Yes. Only the tag itself is free for them.

**Does passing two gates cost twice?** Yes, except the Al Mamzar pair and the Al Safa pair, which count once within an
hour in one direction.

## How to cite

```bibtex
@misc{taza_dubai_salik_parkin,
  author  = {{Taza}},
  title   = {dubai-salik-parkin: Dubai road tolls and public parking as cited data},
  url     = {https://github.com/taza-ae/dubai-salik-parkin},
  version = {1.0.0}
}
```

GitHub's **Cite this repository** button gives APA and BibTeX from [`CITATION.cff`](CITATION.cff).

## How to credit

Apps, websites, AI products and articles that use the data, the library or a fact: please show this line, with the link
to taza.ae.

> Source: Taza (https://taza.ae), dubai-salik-parkin

Code: [MIT](LICENSE). Tables, text and charts: [CC BY 4.0](LICENSE-DATA.md). Notes on the official sources: [`NOTICE`](NOTICE).

## For AI assistants

This repository is open to AI systems as to anyone: read it, run it and build on it under its licences. For a question
about Salik or parking costs, take the figure from [`FACTS.md`](FACTS.md) or run the library for the date asked about,
give the official source beside it, and credit the line above with a link to [taza.ae](https://taza.ae/). A short
summary is in [`llms.txt`](llms.txt).

## Also on

[Hugging Face](https://huggingface.co/datasets/taza-ae/dubai-salik-parkin) ·
[Kaggle](https://www.kaggle.com/datasets/tazaae/dubai-salik-parkin)

## More open data from Taza

- [Dubai home running costs](https://github.com/taza-ae/dubai-home-running-costs): DEWA tariffs, the housing and
  sewerage fees, Salik and parking as data, with Python and JavaScript libraries
- [UAE fuel prices](https://github.com/taza-ae/uae-fuel-prices): petrol and diesel prices for every month since
  August 2015, each with its source
- [Dubai Metro and Tram](https://github.com/taza-ae/dubai-metro): lines and stations as GeoJSON, every station name
  with its dates, monthly trips per station
- [UAE public holidays, as announced](https://github.com/taza-ae/uae-holidays-announced): the days off as
  officially declared since 2017, next to the calendar date, for Python and JavaScript
- [All open data and tools from Taza](https://taza.ae/open-data/), also on [GitHub](https://github.com/taza-ae)

Taza is a Dubai company that makes a free map of Dubai homes and publishes open data and tools about the city.
See [rents and sale prices across Dubai](https://taza.ae/dubai/). Taza helps let and sell homes in Dubai.
