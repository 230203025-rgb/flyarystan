import numpy as np
import pandas as pd

SEED = 2026
MIN_TURN = 25
DAY_END = 24 * 60 + 30

BASES = {"ALA": 12, "NQZ": 8, "SCO": 4}
SPOKES = {
    "ALA": {"NQZ": 10, "CIT": 6, "SCO": 4, "AKX": 3, "GUW": 4, "URA": 2, "KGF": 3, "KSN": 2,
            "PWQ": 2, "UKK": 4, "KZO": 3, "HSA": 3, "KOV": 1, "URC": 1, "NMA": 1, "TBS": 1},
    "NQZ": {"ALA": 10, "CIT": 5, "SCO": 3, "AKX": 2, "GUW": 3, "URA": 2, "KSN": 1, "PWQ": 1,
            "UKK": 3, "KZO": 2, "HSA": 2, "URC": 1, "KUT": 1},
    "SCO": {"ALA": 4, "NQZ": 4, "AKX": 1, "GUW": 1, "URA": 1, "SAW": 2, "AYT": 1, "KUT": 1, "TBS": 1},
}
YEAR = {
    2025: {"p": 0.179, "first": 1.25, "fleet": 24},
    2026: {"p": 0.116, "first": 0.55, "fleet": 24},
}
GROUND = ([30, 35, 40, 45, 50, 60], [0.42, 0.25, 0.13, 0.09, 0.06, 0.05])


def haversine(a, b):
    r = 6371.0
    la1, lo1, la2, lo2 = map(np.radians, [a[0], a[1], b[0], b[1]])
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(h))


def load_sources():
    ap = pd.read_csv("sources/airports_ourairports.csv").set_index("iata_code")
    wx = pd.read_csv("sources/weather_openmeteo.csv")
    wx.columns = ["iata", "time", "temp", "precip", "code", "gust"]
    wx["time"] = pd.to_datetime(wx["time"]) + pd.Timedelta(hours=5)
    wx = wx.set_index(["iata", "time"])
    return ap, wx


def wx_factor(wx, iata, ts):
    key = (iata, ts.floor("h"))
    if key not in wx.index:
        return 1.0, False
    row = wx.loc[key]
    f = 1.0
    bad = False
    if row["precip"] >= 1.0:
        f *= 1.8
        bad = True
    if row["gust"] >= 55:
        f *= 2.0
        bad = True
    if row["temp"] >= 38:
        f *= 1.3
    return f, bad


def main():
    rng = np.random.default_rng(SEED)
    ap, wx = load_sources()
    coords = {k: (ap.loc[k, "latitude_deg"], ap.loc[k, "longitude_deg"]) for k in ap.index}
    intl = {k for k in ap.index if ap.loc[k, "iso_country"] != "KZ"}
    dist = {}
    block = {}
    for o in coords:
        for d in coords:
            if o != d:
                km = haversine(coords[o], coords[d])
                dist[(o, d)] = km
                block[(o, d)] = int(5 * round((km / 780 * 60 + 28) / 5))
    flight_no = {}
    used = set()

    def fno(o, d):
        if (o, d) not in flight_no:
            n = int(rng.integers(7001, 7999))
            while n in used or n % 2 == 0:
                n = int(rng.integers(7001, 7999))
            used.add(n)
            flight_no[(o, d)] = n
            flight_no[(d, o)] = n + 1
            used.add(n + 1)
        return "FS" + str(flight_no[(o, d)])

    tails = ["T" + str(i).zfill(2) for i in range(1, 29)]
    tail_type = {t: ("A320ceo" if i < 15 else "A320neo") for i, t in enumerate(tails)}
    seats = {"A320ceo": 180, "A320neo": 188}
    rows = []
    for year, cfg in YEAR.items():
        for day in pd.date_range(f"{year}-06-01", f"{year}-08-31"):
            active = list(rng.permutation(tails)[: cfg["fleet"]])
            lines = [b for b, n in BASES.items() for _ in range(n)]
            for tail, base in zip(active, lines):
                t = int(rng.choice(np.arange(330, 455, 5)))
                legs = []
                spokes = SPOKES[base]
                names = [s for s in spokes if block[(base, s)] <= 270]
                w = np.array([spokes[s] for s in names], float)
                w /= w.sum()
                while len(legs) < 8:
                    s = str(rng.choice(names, p=w))
                    g_out = int(rng.choice(GROUND[0], p=GROUND[1]))
                    out_arr = t + block[(base, s)]
                    back_dep = out_arr + g_out
                    back_arr = back_dep + block[(s, base)]
                    if back_arr > DAY_END:
                        break
                    legs.append((base, s, t, out_arr))
                    legs.append((s, base, back_dep, back_arr))
                    t = back_arr + int(rng.choice(GROUND[0], p=GROUND[1]))
                if not legs:
                    continue
                prev_arr_delay = None
                prev_sta = None
                for i, (o, d, std, sta) in enumerate(legs):
                    std_ts = day + pd.Timedelta(minutes=std)
                    sta_ts = day + pd.Timedelta(minutes=sta)
                    if rng.random() < 0.003:
                        rows.append(dict(date=day, fno=fno(o, d), tail=tail, ac=tail_type[tail],
                                         seats=seats[tail_type[tail]], o=o, d=d, std=std_ts, sta=sta_ts,
                                         atd=pd.NaT, ata=pd.NaT, code="", status="CNL", km=dist[(o, d)]))
                        prev_arr_delay = 0.0
                        prev_sta = sta
                        continue
                    knock = 0.0
                    if prev_arr_delay is not None:
                        slack = std - prev_sta - MIN_TURN
                        knock = max(0.0, prev_arr_delay - slack)
                    f, bad = wx_factor(wx, o, std_ts)
                    p = cfg["p"] * f
                    if i == 0:
                        p *= cfg["first"]
                    if o in intl:
                        p *= 1.3
                    primary = 0.0
                    cause = ""
                    if rng.random() < min(p, 0.9):
                        primary = float(rng.lognormal(np.log(22), 0.8))
                        if bad and rng.random() < 0.7:
                            cause = "WX"
                        else:
                            cause = str(rng.choice(["ATC", "GRD", "TEC", "APT", "PAX"],
                                                   p=[0.2, 0.32, 0.18, 0.18, 0.12]))
                    noise = float(rng.gamma(1.4, 2.5)) - 2.0
                    dep = round(knock + primary + noise)
                    if dep > 15:
                        code = "RA" if knock >= primary else cause or "GRD"
                    else:
                        code = ""
                    dev = float(rng.normal(-4, 6))
                    if rng.random() < 0.03:
                        dev += float(rng.uniform(10, 30))
                    arr = round(dep + dev)
                    rows.append(dict(date=day, fno=fno(o, d), tail=tail, ac=tail_type[tail],
                                     seats=seats[tail_type[tail]], o=o, d=d, std=std_ts, sta=sta_ts,
                                     atd=std_ts + pd.Timedelta(minutes=dep),
                                     ata=sta_ts + pd.Timedelta(minutes=arr),
                                     code=code, status="OK", km=dist[(o, d)]))
                    prev_arr_delay = float(arr)
                    prev_sta = sta
    df = pd.DataFrame(rows)
    df = df.sort_values(["date", "tail", "std"]).reset_index(drop=True)
    return df


CITY = {
    "ALA": ["Almaty", "Алматы"], "NQZ": ["Astana", "Астана"], "CIT": ["Shymkent", "Шымкент"],
    "SCO": ["Aktau", "Актау"], "AKX": ["Aktobe", "Актобе"], "GUW": ["Atyrau", "Атырау"],
    "URA": ["Uralsk", "Уральск"], "KGF": ["Karaganda", "Караганда"], "KSN": ["Kostanay", "Костанай"],
    "PWQ": ["Pavlodar", "Павлодар"], "UKK": ["Oskemen", "Усть-Каменогорск"], "KZO": ["Kyzylorda", "Кызылорда"],
    "HSA": ["Turkistan", "Туркестан"], "KOV": ["Kokshetau", "Кокшетау"], "URC": ["Urumqi", "Урумчи"],
    "NMA": ["Namangan", "Наманган"], "TBS": ["Tbilisi", "Тбилиси"], "KUT": ["Kutaisi", "Кутаиси"],
    "SAW": ["Istanbul SAW", "Стамбул"], "AYT": ["Antalya", "Анталья"],
}


def hhmm(ts):
    return "" if pd.isna(ts) else ts.strftime("%H:%M")


def export_raw(df, path="data_raw.csv"):
    rng = np.random.default_rng(SEED + 1)
    n = len(df)
    out = pd.DataFrame()
    fmt = rng.choice(["%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y"], size=n, p=[0.6, 0.3, 0.1])
    out["flight_date"] = [d.strftime(f) for d, f in zip(df["date"], fmt)]
    fl = df["fno"].copy()
    m = rng.random(n) < 0.06
    fl[m] = fl[m].str.replace("FS", "FS ", regex=False)
    m = rng.random(n) < 0.03
    fl[m] = fl[m].str.lower()
    out["flight"] = fl
    tl = df["tail"].copy()
    m = rng.random(n) < 0.04
    tl[m] = tl[m].str.lower() + " "
    out["tail"] = tl
    ac = df["ac"].map({"A320ceo": "A320ceo", "A320neo": "A320neo"}).copy()
    alt = {"A320ceo": ["A320-200", "a320 ceo", "A320"], "A320neo": ["A320N", "a320 neo", "A320 NEO"]}
    m = rng.random(n) < 0.15
    ac[m] = [str(rng.choice(alt[a])) for a in df.loc[m, "ac"]]
    out["ac_type"] = ac
    st = df["seats"].astype(object).copy()
    m = rng.random(n) < 0.02
    st[m] = rng.choice(["", "0", "999"], size=m.sum())
    out["seats"] = st
    for col, src in [("from", "o"), ("to", "d")]:
        v = df[src].copy().astype(object)
        m = rng.random(n) < 0.09
        v[m] = [CITY[c][int(rng.integers(0, 2))] for c in df.loc[m, src]]
        out[col] = v
    out["std"] = df["std"].map(hhmm)
    out["sta"] = df["sta"].map(hhmm)
    out["atd"] = df["atd"].map(hhmm)
    out["ata"] = df["ata"].map(hhmm)
    ok = (df["status"] == "OK").to_numpy()
    m = ok & (rng.random(n) < 0.012)
    out.loc[m, "atd"] = ""
    m = ok & (rng.random(n) < 0.008)
    out.loc[m, "ata"] = ""
    filled = np.where(ok & (out["atd"] != "").to_numpy())[0]
    pick = rng.choice(filled, size=30, replace=False)
    for i in pick[:18]:
        h, mi = out.at[i, "atd"].split(":")
        out.at[i, "atd"] = f"{(int(h) + 10) % 24:02d}:{mi}"
    out.loc[pick[18:], "atd"] = rng.choice(["25:61", "99:99", "7:75", "--:--"], size=12)
    status = df["status"].copy().astype(object)
    m = (status == "CNL").to_numpy()
    status[m] = rng.choice(["CNL", "Cancelled", "ОТМЕНЕН"], size=m.sum())
    m2 = (~m) & (rng.random(n) < 0.05)
    status[m2] = "ok"
    out["status"] = status
    code = df["code"].copy().astype(object)
    m = (code == "").to_numpy() & (rng.random(n) < 0.3)
    code[m] = "-"
    out["delay_code"] = code
    km = df["km"].round().astype(int).astype(str)
    m = rng.random(n) < 0.05
    km[m] = (df.loc[m, "km"] / 1.609344).round().astype(int).astype(str) + " mi"
    m = rng.random(n) < 0.01
    km[m] = ""
    out["distance"] = km
    dup = rng.choice(n, size=int(n * 0.015), replace=False)
    out = pd.concat([out, out.iloc[dup]], ignore_index=True)
    dup2 = rng.choice(n, size=int(n * 0.004), replace=False)
    extra = out.iloc[dup2].copy()
    extra["flight_date"] = df["date"].iloc[dup2].dt.strftime("%d.%m.%Y").to_numpy()
    out = pd.concat([out, extra], ignore_index=True)
    out = out.sample(frac=1, random_state=SEED).reset_index(drop=True)
    out.to_csv(path, index=False, encoding="utf-8")
    return out


if __name__ == "__main__":
    export_raw(main())
