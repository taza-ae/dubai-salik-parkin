# Changes

## 1.1.1

No change to the data, the tables or the code: the release that is archived on Zenodo, so that this work can be cited
by DOI.

## 1.1.0

Corrections:

- VAT on parking starts on 1 June 2026, the day the operator began to charge it. Version 1.0.0 added 5% to every parking fee from 4 April 2025, so parking for dates before June 2026 came out 5% too high.
- "Free on Sundays" now names its exceptions: zones W, N, V, M, MP and GP in Business Bay charge on Sundays too, and so, as we read "24 hours a day", does G on Dubai Islands.

New:

- Special zones by area: codes, paid hours, days and whether Sunday is free. Zones GP, Q, P and TR added; areas named as the operator names them. The columns of `parkin_special_zones.csv` changed: `place` is now `area`, and `code`, `hours`, `days` and `free_on_sunday` are new.
- Paid parking that began in 2025 and 2026: Mirdif, International City, Warsan Industrial, Dubai Islands, Al Furjan, Jebel Ali Industrial and the villas of Jumeirah Village Triangle.
- `parking_fee(..., on=date)` and `parkingFee(..., { on })` for the fee on a given day.
- The monthly check compares the operator's zone table with ours, says which pages it could not read and writes its result to `data/last_check.json`.
- The calculator says that public holidays are not taken off and has a field for them.

## 1.0.0

- Ten Salik gates with opening dates; toll tariffs since 1 July 2007 with Sundays, Ramadan, VAT, gate pairs, the old daily cap and the former free hours of Al Maktoum Bridge.
- Parking fees, hours and peak hours by zone type; the schedules of 2016, 2020 and 2025; season permits and fines.
- Python and JavaScript libraries with the same answers: a crossing, a trip, a day of parking, a month of commuting.
- A browser calculator that sends nothing.
