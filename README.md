# FlyArystan: late aircraft and short turnarounds

Data Analytics, Project 2, Task 2.

**Short answer.** FlyArystan's delays pile up at the turnaround between two flights of the same aircraft. The airline plans 30 minutes on the ground, and the shortest possible A320 turn is about 25. That leaves only 5 minutes to absorb a late arrival. On 27 162 summer flights, all three null hypotheses are rejected (p < 0.001):
- when the aircraft came in late, the next flight left 32 minutes later on average;
- 30-35 minute turns have more late departures than 45+ minute turns (25.6% vs 18.2%);
- the last legs of the day are late more than twice as often as the first flight (26.2% vs 10.6%).

The one-page summary is in [memo.pdf](memo.pdf).

![process map](figures/process_map.png)

## Files

| File | What it is |
|---|---|
| `memo.pdf` | 1 page: problem, bottleneck, H1, H0, result, advice |
| `data_note.pdf` | sources, how the data was made, what is missing, bias check, data dictionary |
| `data_raw.csv` | flight log as exported, messy (27 677 rows) |
| `data_clean.csv` | final clean data (27 162 rows, 29 columns) |
| `data_dictionary.csv` | every column: meaning, type, unit, allowed range, missing-value code |
| `analysis.ipynb` | cleaning from raw to clean, hypothesis tests, what-if |
| `simulate.py` | makes `data_raw.csv` from the real sources (seed 2026) |
| `sources/` | real data as downloaded: hourly weather and airport list |
| `figures/` | charts used in the memo |

## 1. Problem and evidence

In June to August 2025 only 73% of FlyArystan flights left within 15 minutes of schedule. In the same months of 2026 it was 84%, so about one flight in six still leaves late. Late flights cost money: compensation of 3% of the fare for every hour of delay, hotels, meals and regulator fines.

| Source | What it says |
|---|---|
| [Bizmedia.kz, 10 Sep 2026](https://bizmedia.kz/2026-09-10-kazahstanu-est-chem-gorditsya-flyarystan-prevzoshel-srednij-pokazatel-punktualnosti-evropejskih-aviakompanij/) | OTP 84% in June-August 2026 vs 73% a year earlier; in summer the schedule is denser and turnaround time shorter |
| [BES.media, 17 Dec 2024](https://bes.media/news/flyarystan-obyasnil-prichini-zaderzhek-aviareysov-f0859e/) | waiting for the inbound aircraft is one of the most common causes, a "domino effect"; FlyArystan's intervals between flights are 30 minutes |
| [BES.media, 24 Oct 2025](https://bes.media/amp/punktualnost-i-nizkie-tseni-glavnie-prioriteti-posle-bezopasnosti-prezident-flyarystan-o-loukost-modeli/) | interview with the president: the main cause is rotational delays; up to 7-8 flights per aircraft a day; OTP 77% in January-June 2025 |
| [Finratings.kz, 17 Dec 2025](https://finratings.kz/news/9999-flyarystan-obiasnila-zaderzhku-reisa-aktobe-aktau/) | FS7738 Aktobe-Aktau left late because the aircraft from FS7737 arrived late |
| [Kapital.kz, 9 Aug 2024](https://kapital.kz/gosudarstvo/128470/flyarystan-vyplatit-shtraf-v-razmere-3-6-mln-tenge.html) | the Civil Aviation Committee fined the airline after an Almaty-Astana delay (no hotel or transfer given) |
| [FlyArystan, 1 May 2026](https://www.go.flyarystan.com/tpost/scc8m0a9l1-7-years-of-flyarystan-developing-the-low) | 28 Airbus A320 aircraft, 40 destinations, more than 4.5 million passengers in 2025 |
| [Wikipedia: FlyArystan](https://en.wikipedia.org/wiki/FlyArystan) | fleet split (15 A320ceo with 180 seats, 13 A320neo with 188 seats), bases Almaty, Astana, Aktau |

**What we want to find.** Do late inbound aircraft and short planned ground times explain late departures in June-August 2025 and 2026, and how much ground time, at which point of the day, would raise the on-time share?

## 2. Process map and bottleneck

Check-in and boarding → flight → arrival → **turnaround** → next departure of the same aircraft.

An A320 at FlyArystan flies 4 to 8 legs a day. The turnaround is the one step every delay has to pass through. With a 30 minute plan and a 25 minute minimum, any arrival more than 5 minutes late goes straight into the next departure. From there it moves on to every flight after it that day.

## 3. Possible reasons for the stuck turnaround

1. **The aircraft arrives late and the planned ground time is too short to absorb it** (chosen first, the airline itself names it).
2. Slow ground handling at the station: buses, stairs, cleaning, fuel truck.
3. Outside limits: air traffic control, weather, airport closures and night-only runways.
4. Technical faults with no spare aircraft to swap in.

The reasons do not overlap: (1) is about the schedule, (2) the station's work, (3) things the airline does not control, (4) the aircraft itself.

## 4. Hypotheses

Written before the tests. Significance level 0.05.

| # | H1 | H0 | Test | Result |
|---|---|---|---|---|
| 1 | A late inbound aircraft (more than 15 min) makes the next departure later | Mean departure delay is the same after a late and after an on-time inbound aircraft | Welch t-test | 38 vs 7 min, p < 0.001, **H0 rejected** |
| 2 | A 30-35 min turn gives more late departures than a 45+ min turn | The share of late departures is the same for both | Chi-square | 25.6% vs 18.2%, p < 0.001, **H0 rejected** |
| 3 | Delays pile up: legs 5-8 are late more often than the first flight of the day | The share of late departures is the same for leg 1 and legs 5-8 | Chi-square | 10.6% vs 26.2%, p < 0.001, **H0 rejected** |

## 5. What to do (the 5 steps from *The Goal*)

1. **Identify:** the turnaround, shown above.
2. **Exploit:** keep the first-wave team. The first flight of the day is the most punctual, and every later flight depends on it.
3. **Subordinate:** plan 30 minute turns only after short domestic legs that usually arrive on time.
4. **Elevate:** make turns before legs 4-8 at least 40 minutes. In the what-if part of the notebook this lifts on-time departures from 84% to 86% (summer 2026 data) for about 18 extra ground minutes per aircraft a day. 40 minutes on every turn gives 87% for 29 minutes.
5. **Repeat:** run it as an A/B test on a few aircraft lines for one month. H0: the on-time share is the same with and without the longer turn. Then look for the next bottleneck.

## Data

The flight log is **simulated**, because no flight-level FlyArystan data is public. It is built on real numbers (OTP, 30 minute turns, 7-8 legs a day, fleet, bases, routes) and joined with **real** hourly weather at each airport. Details, the bias check and limits are in [data_note.pdf](data_note.pdf).

Real files:
- `sources/weather_openmeteo.csv`: [Open-Meteo historical weather API](https://open-meteo.com/en/docs/historical-weather-api), ERA5, CC BY 4.0, downloaded 12 Dec 2026
- `sources/airports_ourairports.csv`: [OurAirports](https://ourairports.com/data/), public domain, downloaded 12 Dec 2026 (rows for the 20 airports in the network)

## How to run

```
pip install pandas numpy scipy matplotlib jupyter
python simulate.py
jupyter nbconvert --to notebook --execute analysis.ipynb
```

`simulate.py` writes `data_raw.csv`. The notebook writes `data_clean.csv` and the charts. Both give the same files on every run.
