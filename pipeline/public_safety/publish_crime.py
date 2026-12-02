"""Copy freshly built public safety data into the website folder. usage: publish_crime.py WORKDIR REPO
Run after grade_crime.py. It replaces the files in REPO/data/public-safety/, rebuilds data.js, and updates the
data date on the public safety page and in README.md. Page layout and text are not touched.
The map outlines and major roads are the traffic scorecard's files (WORKDIR/out), since both use the same boundaries."""
import csv, datetime, json, os, re, shutil, sys
WORK, REPO = sys.argv[1:3]
O = os.path.join(WORK, 'out-public-safety'); D = os.path.join(REPO, 'data', 'public-safety')
os.makedirs(D, exist_ok=True)
FILES = {'anc': (O, 'dc-crime-by-anc.csv'), 'smd': (O, 'dc-crime-by-smd.csv'), 'ward': (O, 'dc-crime-by-ward.csv'),
         'city': (O, 'dc-crime-city.csv'), 'outlines': (os.path.join(WORK, 'out'), 'dc-district-outlines.json'),
         'roads': (os.path.join(WORK, 'out'), 'dc-major-roads.json')}
EMB = {}
for k, (src, f) in FILES.items():
    shutil.copy(os.path.join(src, f), os.path.join(D, f))
    if f.endswith('.json'):
        d = json.load(open(os.path.join(src, f))); EMB[k] = {'status': 'ok', 'data': d, 'columns': list(d[0].keys()) if d else []}
    else:
        r = csv.DictReader(open(os.path.join(src, f))); d = list(r); EMB[k] = {'status': 'ok', 'data': d, 'columns': r.fieldnames}
open(os.path.join(D, 'data.js'), 'w').write('window.__DCS_DATA = ' + json.dumps(EMB, separators=(',', ':')) + ';\n')
print('copied', len(FILES), 'files and rebuilt data.js')

def nice(d): return f'{d.strftime("%B")} {d.day}, {d.year}'
city = next(csv.DictReader(open(os.path.join(O, 'dc-crime-city.csv'))))
THRU = nice(datetime.date.fromisoformat(city['data_through']))
first = os.path.join(WORK, 'dl', 'crime', f'Crime_Incidents_{city["data_through"][:4]}.csv')
PULLED = nice(datetime.date.fromtimestamp(os.path.getmtime(first)) if os.path.exists(first) else datetime.date.today())
DATE = r'[A-Z][a-z]+ \d{1,2}, \d{4}'
def edit(path, subs):
    t = open(path, encoding='utf-8').read(); n0 = t
    for pat, rep in subs:
        t, n = re.subn(pat, rep, t)
        if n == 0: print('  warning: pattern not found in', path, ':', pat)
    if t != n0: open(path, 'w', encoding='utf-8').write(t)
edit(os.path.join(REPO, 'public-safety', 'index.html'), [(r'Crime data through ' + DATE + r'\.', f'Crime data through {THRU}.'),
     (r'Last updated ' + DATE + r'\.', f'Last updated {THRU}.'),
     (r'(Crime incident files were downloaded from DC.s map server on )' + DATE, r'\g<1>' + PULLED)])
edit(os.path.join(REPO, 'README.md'), [(r"Crime data was downloaded from DC's map server on " + DATE + r', and runs through ' + DATE + r'\.',
                                        f"Crime data was downloaded from DC's map server on {PULLED}, and runs through {THRU}.")])
print('crime data through', THRU)
