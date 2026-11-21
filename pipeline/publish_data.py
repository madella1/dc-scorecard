"""Copy freshly built traffic safety data into the website folder. usage: publish_data.py WORKDIR REPO
Run after grade.py. It replaces the files in REPO/data/traffic-safety/, rebuilds data.js, and updates the
data dates (and the home page's DC grade) in the site pages and README.md. Page layout and text are not touched,
so edits made directly to the HTML pages are kept. (build_site.py, the older script, rebuilt every page from
scratch and needs a page source file that no longer exists.)"""
import csv, datetime, json, os, re, shutil, sys
WORK, REPO = sys.argv[1:3]
O = WORK + '/out'; D = REPO + '/data/traffic-safety'

# same file list as build_site.py, so the page loads exactly what it did before
FILES = {'anc': 'dc-crashes-by-anc.csv', 'smd': 'dc-crashes-by-smd.csv', 'ward': 'dc-crashes-by-ward.csv', 'city': 'dc-crashes-city.csv',
         'citywide': 'dc-crashes-citywide.csv', 'peers': 'dc-peer-cities.csv', 'peeryears': 'dc-peer-years.csv', 'outlines': 'dc-district-outlines.json', 'roads': 'dc-major-roads.json'}
EMB = {}
for k, f in FILES.items():
    shutil.copy(f'{O}/{f}', f'{D}/{f}')
    if f.endswith('.json'):
        d = json.load(open(f'{O}/{f}')); EMB[k] = {'status': 'ok', 'data': d, 'columns': list(d[0].keys()) if d else []}
    else:
        r = csv.DictReader(open(f'{O}/{f}')); d = list(r); EMB[k] = {'status': 'ok', 'data': d, 'columns': r.fieldnames}
open(f'{D}/data.js', 'w').write('window.__DCS_DATA = ' + json.dumps(EMB, separators=(',', ':')) + ';\n')
print('copied', len(FILES), 'files and rebuilt data.js')

def nice(d): return f'{d.strftime("%B")} {d.day}, {d.year}'
cw = next(csv.DictReader(open(f'{O}/dc-crashes-citywide.csv')))
city = next(csv.DictReader(open(f'{O}/dc-crashes-city.csv')))
THRU = nice(datetime.date.fromisoformat(cw['data_through']))
CRASH_CSV = WORK + '/dl/Crashes_in_DC.csv'  # the README gives the day this file was downloaded
PULLED = nice(datetime.date.fromtimestamp(os.path.getmtime(CRASH_CSV)) if os.path.exists(CRASH_CSV) else datetime.date.today())
DATE = r'[A-Z][a-z]+ \d{1,2}, \d{4}'
def edit(path, subs):
    t = open(path, encoding='utf-8').read(); n0 = t
    for pat, rep in subs:
        t, n = re.subn(pat, rep, t)
        if n == 0: print('  warning: pattern not found in', path, ':', pat)
    if t != n0: open(path, 'w', encoding='utf-8').write(t)
foot = (r'Last updated ' + DATE + r'\.', f'Last updated {THRU}.')
for p in ('index.html', 'about/index.html', '404.html', 'traffic-safety/index.html'):
    edit(f'{REPO}/{p}', [foot])
edit(f'{REPO}/traffic-safety/index.html', [(r'Crash data through ' + DATE + r'\.', f'Crash data through {THRU}.')])
edit(f'{REPO}/index.html', [(r'(<span class="rc-letter">)[^<]*(</span>)', r'\g<1>' + city['grade'] + r'\g<2>')])
edit(f'{REPO}/README.md', [(r"Crash data was downloaded from DC's map server on " + DATE + r', and runs through ' + DATE + r'\.',
                            f"Crash data was downloaded from DC's map server on {PULLED}, and runs through {THRU}.")])
print('data through', THRU, '| DC grade', city['grade'])
