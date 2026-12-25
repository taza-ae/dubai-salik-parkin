<p align="center">
  <a href="https://taza-ae.github.io/dubai-salik-parkin/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="img/cover-dark.jpg">
      <img src="img/cover-light.jpg" alt="Salik and parking in Dubai: a paper model of a road with a toll gantry and a row of parking spaces. By Taza, taza.ae." width="100%">
    </picture>
  </a>
</p>

# dubai-salik-parkin: Salik toll gates, tariffs and Dubai parking zones as cited data

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25604615.svg)](https://doi.org/10.5281/zenodo.25604615)

The Salik gates list with opening dates, Salik peak hours and every toll tariff since 2007, Dubai parking zones and fees
by sign letter (A, B, C, D, their premium forms and the special zones), paid hours, permits and fines, and one function
that adds them up: what a commute costs in a month. Python and JavaScript, no dependencies, the same answers in both.
Every figure names the law or announcement it comes from.

<!-- gen:headline -->
**The same drive to work, two toll gates each way at peak hours, cost AED 336 in November 2024, AED 480 in November 2025 and AED 529.20 in November 2026.** Per working day that is AED 16.00, then 24.00, then 25.20: [variable pricing from 31 January 2025](https://www.salik.ae/en/news/salik-announces-implementation-of-variable-toll-pricing-effective-january-31-2025), then [5% VAT from 1 June 2026](https://www.salik.ae/en/news/Salik-to-Apply-VAT-on-Toll-Tariffs-Starting-1-June-2026).
<!-- /gen:headline -->

**[Open the calculator](https://taza-ae.github.io/dubai-salik-parkin/)** · [Python and JavaScript](#quick-start) · [The data](#what-is-in-it) · [Facts to quote](FACTS.md) · [Sources](SOURCES.md) · [Homes and rents across Dubai on taza.ae](https://taza.ae/dubai/?utm_source=github&utm_medium=referral&utm_campaign=dubai-salik-parkin&utm_content=readme)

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

Nine hours on the street is longer than one ticket allows, so the library flags it. A plot, a permit or a private car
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
| [`data/parkin_rules.json`](data/parkin_rules.json) | Paid hours, peak hours, free days, longest stays, normal and Ramadan; the first day of VAT |
| [`data/parkin_special_zones.csv`](data/parkin_special_zones.csv) | The other zone letters on signs: areas, area codes, paid hours, whether Sunday is free, and a link to the operator's fares |
| [`data/parkin_tariff_history.csv`](data/parkin_tariff_history.csv), [`data/parkin_history.csv`](data/parkin_history.csv) | The fee schedules of 2016, 2020 and 2025, and the events between them |
| [`data/parkin_fines.csv`](data/parkin_fines.csv), [`data/parkin_subscriptions.csv`](data/parkin_subscriptions.csv) | Parking fines and season permits |
| [`data/ramadan.csv`](data/ramadan.csv) | First and last day of Ramadan as announced |
| [`data/last_check.json`](data/last_check.json), [`data/hand_checks.csv`](data/hand_checks.csv) | When the operators' pages were last compared with these tables, and what came of it |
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

Fees in AED before 5% VAT, which is added since 1 June 2026. "At peak" is 8 to 10 am and 4 to 8 pm. These nine are paid
from 8 am to 10 pm, Monday to Saturday; multi-storey car parks every day.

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

Other letters mark special zones, and they keep their own hours. Several charge on Sundays too:

<!-- gen:special -->
| Letters | Area | Sign code | Paid hours | Free on Sunday |
|---|---|---|---|---|
| E, I, J, K, L | Jumeirah Lakes Towers |  | 08:00 to 22:00 | yes |
| F | Dubai Knowledge Park, Dubai Media City, Dubai Internet City |  | 08:00 to 22:00 | yes |
| G | Dubai Hills | 631G | 08:00 to 22:00 | yes |
| G | Dubai Islands | 101G | round the clock | **no** |
| GP | Burj Khalifa district, Dubai Healthcare City |  | 08:00 to 22:00 | yes |
| GP | Business Bay |  | 08:00 to midnight | **no** |
| H | Damac Hills | 676H | 08:00 to 22:00 | yes |
| M | Car parks around mosques |  | round the clock | **no** |
| MP | Car parks around mosques, premium |  | round the clock | **no** |
| N | Al Quoz Industrial Second |  | round the clock | **no** |
| P | Al Furjan | 591P | 08:00 to midnight | see the sign |
| Q | International City | 621Q | 08:00 to midnight | yes |
| S | Dubai Sports City | 682S | 08:00 to 22:00 | yes |
| T | Dubai Studio City | 675T | 08:00 to 22:00 | yes |
| T | Dubai Outsource City | 812T | 08:00 to 22:00 | yes |
| T | Jumeirah Village Triangle | 684T | 08:00 to 22:00 | yes |
| T | Warsan Industrial | 622T | 08:00 to 22:00 | yes |
| T | Jebel Ali Industrial | 599T | 08:00 to 22:00 | see the sign |
| V | Fruit and Vegetable Market, Al Aweer | 614V | round the clock | **no** |
| W | Al Karama, Al Qusais First, Madinat Dubai Al Melaheyah |  | round the clock | **no** |
| WP | Al Kifaf |  | 08:00 to 22:00 | yes |
| X | Trade Centre First and Second, Zaabeel Second |  | 08:00 to 22:00 | yes |

The operator's pages also give codes, without hours, for Dubai International Academic City (812F), Dubai Production City (685F), Dubai Science Park (672F), Dubai Maritime City (321F), Dubai Maritime City (321S), Madinat Badr (261T) and Jumeirah Village Triangle, villa areas (684TR): read the sign there.
<!-- /gen:special -->

## How it is worked out

- **Tolls** follow the gate, the minute and the day: the band the crossing falls in, the Sunday rate, the Ramadan
  timetable, the pair rule (Al Mamzar and Al Safa gates are charged once in one direction within an hour), and VAT from
  1 June 2026, added to each toll.
- **Parking** follows the fee schedule of [Executive Council Resolution No. 46 of 2025](https://dlp.dubai.gov.ae/Legislation%20Reference/2025/Executive%20Council%20Resolution%20No.%20(46)%20of%202025%20Regulating%20Car%20Parks.pdf).
  Each started hour is priced at the rate in force when it starts; in a plot the 24-hour fee is used when it is cheaper.
  5% VAT is added from 1 June 2026, the day the [operator began to charge it](https://cms.parkin.ae/sites/default/files/2026-08/Parkin%20Q2%202026%20DFM%20+%20FS%20%5B13%20Aug%202026%5D%20ENG.pdf) (note 32).
- **A month** is your working days, less holidays and leave, each priced on its own date, so a month in which a tariff
  changed is split on the right day.
- Money is counted in whole fils, so sums never drift.

## Tests

```bash
python3 tools/build.py --check && python3 -m unittest discover -s python/tests
cd js && npm test
```

90 cases worked out by hand from the sources, each with its reason ([`tests/golden.json`](tests/golden.json)), and 1,220
generated ones ([`tests/vectors.json`](tests/vectors.json)) that both languages must answer alike.

## What it does not do, on purpose

- No coordinates of gates and no outlines of parking zones: the signs and the operators' own maps are the authority.
- No fares for the special zones run on private or developer land: they stand only on the operator's page, which we link.
- No account access, no bill checking, no route planning. You say which gates you pass.

## Limits

- It is an estimate, not a bill. Salik and Parkin decide what is charged.
- How a ticket that runs from an off-peak into a peak hour is priced is not spelled out in the schedule; the rule above is our reading.
- Parking is priced from 4 April 2025, the day the present tariff was applied; the library refuses earlier dates.
- Special zones are described, not priced. Where the operator's pages do not give the hours or days of a zone, the table
  leaves them empty.
- The operator's page now calls the day ticket of a plot "14 Hours", the length of a paid day; the resolution says 24
  hours. The fee is the same, and the tables keep the resolution's wording.
- Ramadan parking peak hours come from a resolution issued on 18 May 2026, after that year's Ramadan. The resolution
  charges the evening to midnight; one operator page shortens it to 10 pm. The resolution is followed.
- Ramadan dates are included for 2025 and 2026. For later years pass `ramadan=True` or `False`.
- The exact boundary days of the free hours at Al Maktoum Bridge in 2008 and 2021-2022 are our reading of the announcements.
- The laws' "ten days" and the operator's "ten working days" differ for the tag grace period; both are noted in the table.

## FAQ

**How much is Salik now?** AED 6 from 6 to 10 am and 4 to 8 pm, AED 4 at other paid hours, free from 1 to 6 am; AED 4 at
every paid hour on Sundays. Since 1 June 2026 add 5% VAT: 6.30 and 4.20.

**Is parking free on Sunday?** Yes, on streets and in plots with the standard letters, and on public holidays;
multi-storey car parks charge every day.

Not free on Sunday: zones W (Al Karama, Al Qusais First, Madinat Dubai Al Melaheyah), N (Al Quoz Industrial Second), V (Al Aweer market), M and MP (around mosques), and GP in Business Bay. G on Dubai Islands is announced as "24 hours a day", which we read as Sundays too; the announcements do not name Sunday, so check the sign.

**What do the letters on parking signs mean?** A and C are streets, B and D are plots; A and B are the dearer category.
A second letter P marks a premium space, which costs more at peak hours. The other letters belong to particular areas:
[the list is above](#parking-zones).

**Is there VAT on parking?** Since 1 June 2026, yes: 5% on top of an unchanged fee, so AED 4 became 4.20. Before that day
the driver paid the fee alone.

**Do electric cars pay Salik?** Yes. Only the tag itself is free for them.

**Does passing two gates cost twice?** Yes, except the Al Mamzar pair and the Al Safa pair, which count once within an
hour in one direction.

## How to cite

```bibtex
@misc{taza_dubai_salik_parkin,
  author  = {{Taza}},
  title   = {dubai-salik-parkin: Dubai road tolls and public parking as cited data},
  url     = {https://github.com/taza-ae/dubai-salik-parkin},
  doi     = {10.5281/zenodo.25604615},
  version = {1.1.1}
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

[Zenodo](https://doi.org/10.5281/zenodo.25604615) ·
[Hugging Face](https://huggingface.co/datasets/taza-ae/dubai-salik-parkin) ·
[Kaggle](https://www.kaggle.com/datasets/tazaae/dubai-salik-parkin)

## About Taza

Taza built the best map of Dubai property in the world: open, free, with an AI chat, on every sale and lease registered in Dubai. **[Open the map](https://taza.ae/?utm_source=github&utm_medium=referral&utm_campaign=dubai-salik-parkin&utm_content=about)**

Nobody knows Dubai property better. We find the right home, buy it with you, handle payment, mortgage and visas, then furnish, let and manage it. Thousands of clients since 2019. **[What we do for you](https://taza.ae/about/?utm_source=github&utm_medium=referral&utm_campaign=dubai-salik-parkin&utm_content=about)**

## More open data from Taza

- [Dubai home running costs](https://github.com/taza-ae/dubai-home-running-costs): DEWA tariffs, the housing and
  sewerage fees, Salik and parking as data, with Python and JavaScript libraries
- [UAE fuel prices](https://github.com/taza-ae/uae-fuel-prices): petrol and diesel prices for every month since
  August 2015, each with its source
- [Dubai Metro and Tram](https://github.com/taza-ae/dubai-metro): lines and stations as GeoJSON, every station name
  with its dates, monthly trips per station
- [UAE public holidays, as announced](https://github.com/taza-ae/uae-holidays-announced): the days off as
  officially declared since 2017, next to the calendar date, for Python and JavaScript
- [All open data and tools from Taza](https://taza.ae/open-data/?utm_source=github&utm_medium=referral&utm_campaign=dubai-salik-parkin&utm_content=readme), also on [GitHub](https://github.com/taza-ae)

See [rents and sale prices across Dubai](https://taza.ae/dubai/?utm_source=github&utm_medium=referral&utm_campaign=dubai-salik-parkin&utm_content=readme). Taza helps let and sell homes in Dubai.
