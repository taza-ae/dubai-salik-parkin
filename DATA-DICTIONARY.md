# Data dictionary

Amounts are UAE dirhams (AED), dates YYYY-MM-DD in Dubai time. `sources` holds ids from [`SOURCES.md`](SOURCES.md).

## `data/salik_gates.csv`

The ten Salik toll gates, 10 rows.

| Column | Meaning |
|---|---|
| `gate` | Name of the gate, as the operator writes it |
| `also` | Other names in use, separated by |; the library accepts them |
| `road` | Road the gate stands on |
| `opened` | First day of tolling (YYYY-MM-DD) |
| `opened_source` | Source of the opening date |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/salik_history.csv`

What changed in the toll system, 19 rows.

| Column | Meaning |
|---|---|
| `date` | Date of the event (YYYY-MM-DD); see precision |
| `precision` | day, month or year: how exact the date is |
| `event` | What happened, in our words |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/salik_violations.csv`

Toll fines, 6 rows.

| Column | Meaning |
|---|---|
| `id` | Stable id of the record |
| `violation` | What the fine is for, in our words |
| `amount_aed` | Fine in dirhams |
| `grace` | Time to put it right before the fine |
| `limit` | How often it can be issued |
| `vat` | Whether VAT is added |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/salik_fees.csv`

The Salik tag and its fees, 3 rows.

| Column | Meaning |
|---|---|
| `id` | Stable id of the record |
| `fee` | What is paid for |
| `amount_aed` | Amount in dirhams |
| `vat_included` | Whether the amount includes 5% VAT |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/parkin_zones.csv`

The nine standard parking zone types, 9 rows.

| Column | Meaning |
|---|---|
| `zone` | Letters on the parking sign |
| `category` | Fee category: 1 is the dearer one; empty for multi-storey car parks |
| `kind` | on-street, off-street (plots) or multi-storey |
| `premium` | yes when peak-hour fees are higher |
| `always` | yes when fees are due every day |
| `description` | What the zone is |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/parkin_tariffs.csv`

Parking fee for every ticket length, 42 rows.

| Column | Meaning |
|---|---|
| `zone` | Letters on the parking sign |
| `hours` | Length of the ticket in hours |
| `off_peak_aed` | Fee outside peak hours, AED before 5% VAT |
| `peak_aed` | Fee at peak hours, AED before 5% VAT |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |

## `data/parkin_special_zones.csv`

The other zone letters on signs by area: hours, days and a link to the operator's fares, 33 rows.

| Column | Meaning |
|---|---|
| `zone` | Letters on the sign |
| `area` | Areas the letter stands for, as the operator names them |
| `code` | Area code and letter on the sign, where the operator gives it |
| `hours` | Paid hours as from-to; empty when the operator's pages do not state them |
| `days` | mon-sat, or every day; empty when not stated |
| `free_on_sunday` | yes or no; empty when not stated |
| `url` | Operator's page with the fares |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/parkin_tariff_history.csv`

The fee schedules of 2016, 2020 and 2025, 106 rows.

| Column | Meaning |
|---|---|
| `schedule` | Resolution that set the fees |
| `issued` | Date of issue |
| `from` | First day in force, where it was found |
| `to` | Last day in force |
| `category` | Fee category |
| `kind` | on-street, off-street or multi-storey |
| `rate` | all hours, off-peak or peak |
| `hours` | Length of the ticket in hours |
| `fee_aed` | Fee in AED before VAT |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/parkin_history.csv`

What changed in public parking, 18 rows.

| Column | Meaning |
|---|---|
| `date` | Date of the event (YYYY-MM-DD); see precision |
| `precision` | day, month or year: how exact the date is |
| `event` | What happened, in our words |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/parkin_fines.csv`

Parking fines, 26 rows.

| Column | Meaning |
|---|---|
| `id` | Stable id of the record |
| `group` | Car parks the fine applies to |
| `fine` | What the fine is for, in our words |
| `amount_aed` | Fine in dirhams |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/parkin_subscriptions.csv`

Season permits, 16 rows.

| Column | Meaning |
|---|---|
| `id` | Stable id of the record |
| `permit` | What the permit covers |
| `months` | Length in months |
| `amount_aed` | Price in AED before 5% VAT |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/ramadan.csv`

Ramadan as announced in the UAE, 2 rows.

| Column | Meaning |
|---|---|
| `start` | First day of fasting |
| `end` | Last day of fasting |
| `hijri_year` | Year of the Islamic calendar |
| `sources` | Ids of the sources, separated by spaces; see SOURCES.md |
| `note` | What to know about this record |

## `data/salik_tariffs.json`

- `periods`: toll tariffs in order, with `from`, `to`, the flat toll or the name of a schedule, and the VAT rate.
- `schedules`: for each schedule, normal and Ramadan days, Monday to Saturday and Sunday: `[from, to, band, AED]`.
- `pairs`: gates charged once together, with the dates the rule held.
- `daily_caps`: the most a vehicle paid in a day, while there was a cap.
- `free_windows`: weekly free hours at one gate, as `[from day, time, to day, time]`.

## `data/parkin_rules.json`

Paid and peak hours for normal and Ramadan days, free days and longest stays of the standard zones; the VAT rate and the
first day it was charged (`vat.from`).

## `data/hand_checks.csv`

Days on which the pages that the monthly check does not read were opened in a browser and compared with the tables.

| Column | Meaning |
|---|---|
| `date` | Day of the reading |
| `pages` | Ids of the sources read, separated by spaces |
| `outcome` | What came of it |

## `data/last_check.json`

The day and outcome of the last run of `tools/check_sources.py`: whether the operator's zone table agrees with ours, how
many of the other addresses answered, and when the toll operator's pages were last opened. Written once a month.

## `data.json`

All tables in one object, written by `tools/build.py`. The libraries carry the same content.
