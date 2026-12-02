"""Download MPD's Crime Incidents for each year from DC's map server (the same data as the 'Crime Incidents in YEAR'
tables on DC Open Data) into one CSV per year.
usage: fetch_crime.py OUT_DIR [FIRST_YEAR]
Writes OUT_DIR/Crime_Incidents_{year}.csv for FIRST_YEAR (default 2016) through the current year.
Dates are written in DC local time (Eastern), as YYYY-MM-DD HH:MM:SS."""
import csv, datetime, json, os, ssl, sys, time, urllib.parse, urllib.request

BASE = 'https://maps2.dcgis.dc.gov/dcgis/rest/services/FEEDS/MPD/MapServer'
OUT = sys.argv[1]
FIRST = int(sys.argv[2]) if len(sys.argv) > 2 else 2016
os.makedirs(OUT, exist_ok=True)
ctx = ssl.create_default_context()  # uses the computer's own trusted certificates

def get(url, params, tries=8):
    full = url + '?' + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(full, context=ctx, timeout=120) as r:
                t = r.read().decode()
            if t.startswith('{'):
                d = json.loads(t)
                if 'error' not in d: return d
        except Exception:
            pass
        time.sleep(2 + i * 2)
    raise SystemExit('failed: ' + full)

# find each year's layer by its name ("Crime Incidents - 2024"), since the layer numbers are not in year order
layers = {}
for l in get(BASE, {'f': 'json'})['layers']:
    tail = l['name'].rsplit('-', 1)[-1].strip()
    if l['name'].startswith('Crime Incidents') and tail.isdigit(): layers[int(tail)] = l['id']
years = [y for y in range(FIRST, datetime.date.today().year + 1) if y in layers]
missing = [y for y in range(FIRST, datetime.date.today().year + 1) if y not in layers]
if missing: print('no layer on the map server for', missing)

# Eastern time without extra packages: daylight time runs from 2 a.m. on the second Sunday in March
# to 2 a.m. on the first Sunday in November (the US rule since 2007)
EPOCH = datetime.datetime(1970, 1, 1)
def nth_sunday(y, m, n):
    d = datetime.datetime(y, m, 1)
    return d + datetime.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
def eastern(ms):
    utc = EPOCH + datetime.timedelta(milliseconds=ms)  # counted from 1970 so Windows handles any date
    y = utc.year
    dst = nth_sunday(y, 3, 2) + datetime.timedelta(hours=7) <= utc < nth_sunday(y, 11, 1) + datetime.timedelta(hours=6)
    return (utc - datetime.timedelta(hours=4 if dst else 5)).strftime('%Y-%m-%d %H:%M:%S')
DATES = {'REPORT_DAT', 'START_DATE', 'END_DATE'}

for y in years:
    url = f'{BASE}/{layers[y]}/query'
    ids = sorted(get(url, {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'})['objectIds'] or [])
    fn = os.path.join(OUT, f'Crime_Incidents_{y}.csv'); n = 0
    with open(fn + '.part', 'w', newline='', encoding='utf-8') as fh:
        w = None
        for i in range(0, len(ids), 1000):
            chunk = ids[i:i + 1000]
            d = get(url, {'where': f'OBJECTID>={chunk[0]} AND OBJECTID<={chunk[-1]}', 'outFields': '*',
                          'returnGeometry': 'false', 'f': 'json'})
            for f in d['features']:
                row = {k.upper(): v for k, v in f['attributes'].items()}
                for k in DATES:
                    if row.get(k) is not None: row[k] = eastern(row[k])
                if w is None:
                    w = csv.DictWriter(fh, fieldnames=list(row.keys()), extrasaction='ignore'); w.writeheader()
                w.writerow(row); n += 1
    os.replace(fn + '.part', fn)  # only replace the old file once the whole year downloaded
    print(y, 'records', n, 'of', len(ids), flush=True)
print('done')
