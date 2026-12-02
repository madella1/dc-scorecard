"""Place each MPD crime incident in its single-member district and build the district, ANC, ward and city tables.
usage: process_crime.py CRIME_DIR SMD_GEO SMD_WARD_JSON OUT_DIR
  CRIME_DIR      folder of Crime_Incidents_{year}.csv files from fetch_crime.py
  SMD_GEO        Single_Member_District_-_2023.geojson (DC Open Data)
  SMD_WARD_JSON  district-to-ward table from ../smd_ward.py
Writes OUT_DIR/dc-crime-by-smd.csv, -by-anc.csv, -by-ward.csv, dc-crime-city.csv and crime_meta.json.

Incidents are counted by the date they were reported (REPORT_DAT, DC local time). MPD places each incident at the
middle of its block, so an incident within about 20 yards of a district line (usually a border street) is split
evenly between the districts on each side, the same rule the traffic scorecard uses for crashes."""
import collections, csv, datetime, glob, json, math, os, sys
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

CRIME_DIR, GEO, WARD_JSON, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)

# offense groups, following MPD's own violent and property categories
GROUP = {'HOMICIDE': 'violent', 'SEX ABUSE': 'violent', 'ASSAULT W/DANGEROUS WEAPON': 'violent', 'ROBBERY': 'violent',
         'BURGLARY': 'property', 'MOTOR VEHICLE THEFT': 'property', 'THEFT F/AUTO': 'property', 'THEFT/OTHER': 'property',
         'ARSON': 'property'}
SHORT = {'HOMICIDE': 'homicide', 'SEX ABUSE': 'sex_abuse', 'ASSAULT W/DANGEROUS WEAPON': 'adw', 'ROBBERY': 'robbery',
         'BURGLARY': 'burglary', 'MOTOR VEHICLE THEFT': 'vehicle_theft', 'THEFT F/AUTO': 'theft_from_auto',
         'THEFT/OTHER': 'theft_other', 'ARSON': 'arson'}
MEASURES = ['violent', 'property', 'robbery_adw', 'gun'] + list(SHORT.values())
YEARS = list(range(2016, 2027))
BASE = (2023, 2024, 2025)  # the three latest full years, as in the traffic scorecard

smds = []
for f in json.load(open(GEO))['features']:
    p = f['properties']
    smds.append(dict(id=p['SMD_ID'], anc=p['ANC_ID'], rep=(p.get('REP_NAME') or '').title().strip(), geom=shape(f['geometry']).buffer(0)))
tree = STRtree([s['geom'] for s in smds])
WARD = json.load(open(WARD_JSON))
LAT0 = math.radians(38.9)
sqmi = lambda g: g.area * 69.172 * math.cos(LAT0) * 68.99

def owners(pt):
    ids = [smds[j]['id'] for j in tree.query(pt, predicate='dwithin', distance=0.0002)]  # about 20 yards
    if not ids:
        j = tree.nearest(pt)
        if smds[j]['geom'].distance(pt) < 0.0006: ids = [smds[j]['id']]  # just outside DC's edge (about 60 yards)
    return ids

# ---- read every year's file; the same report can appear in two yearly files, so keep one per report number and offense
rows, seen, dupes = [], set(), 0
for fn in sorted(glob.glob(os.path.join(CRIME_DIR, 'Crime_Incidents_*.csv'))):
    with open(fn, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            k = (r['CCN'], r['OFFENSE'])
            if k in seen: dupes += 1; continue
            seen.add(k); rows.append(r)
today = datetime.date.today()
def day(r):
    try: return datetime.date.fromisoformat(r['REPORT_DAT'][:10])
    except Exception: return None
END = max(d for d in map(day, rows) if d and d <= today)  # dates after today are typos
def years_back(d, n):
    try: return d.replace(year=d.year - n)
    except ValueError: return d.replace(year=d.year - n, day=28)
P2 = (years_back(END, 2) + datetime.timedelta(days=1), END)  # latest 24 months, for the plus or minus
P1 = (years_back(END, 4) + datetime.timedelta(days=1), years_back(END, 2))  # the 24 months before
YTD_PREV_END = years_back(END, 1)

def blank(): return {m: {y: 0.0 for y in YEARS} for m in MEASURES}
agg = {s['id']: blank() for s in smds}
win = {s['id']: {'all1': 0.0, 'all2': 0.0, 'v1': 0.0, 'v2': 0.0} for s in smds}
ytd = {s['id']: collections.Counter() for s in smds}
skipped = collections.Counter(); used = 0
for r in rows:
    d = day(r)
    if d is None or d > END: skipped['no date'] += 1; continue
    off = r['OFFENSE']
    if off not in GROUP: skipped['unknown offense ' + off] += 1; continue
    try: lat, lon = float(r['LATITUDE']), float(r['LONGITUDE'])
    except Exception: skipped['no location'] += 1; continue
    if not (38.78 < lat < 39.0 and -77.13 < lon < -76.9): skipped['outside DC'] += 1; continue
    own = owners(Point(lon, lat))
    if not own: skipped['outside DC'] += 1; continue
    used += 1; w = 1 / len(own); g = GROUP[off]
    keys = [g, SHORT[off]] + (['robbery_adw'] if off in ('ROBBERY', 'ASSAULT W/DANGEROUS WEAPON') else []) + (['gun'] if (r.get('METHOD') or '').upper() == 'GUN' else [])
    for o in own:
        if d.year in YEARS:
            for k in keys: agg[o][k][d.year] += w
        p = '2' if P2[0] <= d <= P2[1] else ('1' if P1[0] <= d <= P1[1] else None)
        if p:
            win[o]['all' + p] += w
            if g == 'violent': win[o]['v' + p] += w
        if d.year == END.year or (d.year == END.year - 1 and d <= YTD_PREV_END):
            tag = 'now' if d.year == END.year else 'prev'
            ytd[o]['all_' + tag] += w
            if g == 'violent': ytd[o]['violent_' + tag] += w
            if off == 'HOMICIDE': ytd[o]['homicide_' + tag] += w
print('records read', len(rows), 'duplicates dropped', dupes, 'used', used, 'skipped', dict(skipped))
print('data through', END, 'trend windows', P1, P2)

# ---- tables
def rd2(v):
    v = round(v, 2)  # incidents on district lines are split, so counts can be fractions
    return int(v) if v == int(v) else v
def pct(a, b): return '' if not b else round((a - b) / b * 100)
SHOWN = ['violent', 'property', 'robbery_adw', 'gun']  # yearly averages and comparisons for every area
SMALL_OK = {'homicide'}  # too few to compare small areas fairly; shown for wards and the city only
def combine(ids):
    out = blank(); wn = collections.Counter(); yt = collections.Counter()
    for i in ids:
        for m in MEASURES:
            for y in YEARS: out[m][y] += agg[i][m][y]
        wn.update(win[i]); yt.update(ytd[i])
    return out, wn, yt
def table_row(key, keyval, extra, ids, area, level):
    a, wn, yt = combine(ids); n = len(ids)
    r = {key: keyval}; r.update(extra); r['area_sqmi'] = round(area, 3)
    measures = SHOWN + (['homicide'] if level in ('ward', 'city') else [])
    for m in measures:
        avg = sum(a[m][y] for y in BASE) / 3
        r[m] = round(avg, 1)
        r[m + '_per_district'] = round(avg / n, 2)
        r[m + '_per_sqmi'] = round(avg / area, 1)
    for m in MEASURES:
        if m == 'homicide' and level not in ('ward', 'city'): continue
        for y in YEARS: r[f'{m}_{y}'] = rd2(a[m][y])
    r['all_prev_2y'] = rd2(wn['all1']); r['all_last_2y'] = rd2(wn['all2'])
    r['violent_prev_2y'] = rd2(wn['v1']); r['violent_last_2y'] = rd2(wn['v2'])
    r[f'violent_{END.year}_ytd'] = rd2(yt['violent_now']); r[f'violent_{END.year - 1}_same_period'] = rd2(yt['violent_prev'])
    r['violent_ytd_change_pct'] = pct(yt['violent_now'], yt['violent_prev'])
    r[f'all_{END.year}_ytd'] = rd2(yt['all_now']); r[f'all_{END.year - 1}_same_period'] = rd2(yt['all_prev'])
    r['all_ytd_change_pct'] = pct(yt['all_now'], yt['all_prev'])
    if level in ('ward', 'city'):
        r[f'homicide_{END.year}_ytd'] = rd2(yt['homicide_now']); r[f'homicide_{END.year - 1}_same_period'] = rd2(yt['homicide_prev'])
    return r
def add_ranks(rows, measures):
    for m in measures:
        for suf in ('', '_per_district', '_per_sqmi'):
            f = m + suf
            for r in rows: r[f + '_rank'] = 1 + sum(o[f] > r[f] for o in rows)  # 1 = most incidents; ties share a rank

by_id = {s['id']: s for s in smds}
smd_rows = [table_row('smd', s['id'], {'anc': s['anc'], 'ward': WARD[s['id']], 'commissioner': s['rep']}, [s['id']], sqmi(s['geom']), 'smd') for s in sorted(smds, key=lambda s: s['id'])]
anc_ids = collections.defaultdict(list); ward_ids = collections.defaultdict(list)
for s in smds: anc_ids[s['anc']].append(s['id']); ward_ids[WARD[s['id']]].append(s['id'])
area = lambda ids: sum(sqmi(by_id[i]['geom']) for i in ids)
anc_rows = [table_row('anc', a, {'ward': WARD[ids[0]], 'smd_count': len(ids)}, ids, area(ids), 'anc') for a, ids in sorted(anc_ids.items())]
ward_rows = [table_row('ward', w, {'smd_count': len(ids), 'anc_count': len({by_id[i]['anc'] for i in ids})}, ids, area(ids), 'ward') for w, ids in sorted(ward_ids.items())]
city_rows = [table_row('city', 'DC', {'smd_count': len(smds), 'anc_count': len(anc_ids), 'ward_count': len(ward_ids)}, [s['id'] for s in smds], area([s['id'] for s in smds]), 'city')]
city_rows[0]['data_through'] = END.isoformat(); city_rows[0]['average_years'] = f'{BASE[0]}-{BASE[-1]}'
add_ranks(smd_rows, SHOWN); add_ranks(anc_rows, SHOWN); add_ranks(ward_rows, SHOWN + ['homicide'])
for name, rs in (('dc-crime-by-smd.csv', smd_rows), ('dc-crime-by-anc.csv', anc_rows), ('dc-crime-by-ward.csv', ward_rows), ('dc-crime-city.csv', city_rows)):
    with open(os.path.join(OUT, name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0].keys())); w.writeheader(); w.writerows(rs)
json.dump(dict(data_through=END.isoformat(), trend_recent=[str(x) for x in P2], trend_earlier=[str(x) for x in P1], used=used,
               skipped=dict(skipped), duplicates=dupes), open(os.path.join(OUT, 'crime_meta.json'), 'w'), indent=1)
c = city_rows[0]
print('DC yearly averages', {m: c[m] for m in SHOWN + ['homicide']})
print('DC by year: violent', [c[f'violent_{y}'] for y in YEARS], 'homicide', [c[f'homicide_{y}'] for y in YEARS])
print('DC 24-month change: all', pct(c['all_last_2y'], c['all_prev_2y']), '% violent', pct(c['violent_last_2y'], c['violent_prev_2y']), '%')
