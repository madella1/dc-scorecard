"""Public safety grades for every district, ANC and ward. usage: grade_crime.py OUT_DIR
Reads the tables from process_crime.py and adds grade columns to them. Same method as the traffic scorecard
(../grade.py): fixed letter cutoffs against the DC rate, small areas pulled partway toward the DC average, and a plus
or minus from the latest 24 months against the 24 months before, compared with DC's own change."""
import collections, csv, json, math, os, sys
OUT = sys.argv[1]
P = lambda f: os.path.join(OUT, f)
rd = lambda f: list(csv.DictReader(open(P(f))))
smd, anc, ward, city = rd('dc-crime-by-smd.csv'), rd('dc-crime-by-anc.csv'), rd('dc-crime-by-ward.csv'), rd('dc-crime-city.csv')[0]
F = float
DC_N = len(smd)

# harm measures and weights (yearly averages for 2023 to 2025, per district)
# Violent crime is weighted most because it is the most serious harm, and because property crime piles up where
# people shop and go out rather than where they live. (A separate robbery and assault measure was tried and dropped:
# those two offenses are about 90% of violent crime, so it only counted them twice.)
WEIGHTS = {'violent': 0.8, 'property': 0.2}
ALTERNATIVES = {'for comparison: violent 70 / property 30': {'violent': 0.7, 'property': 0.3}}
MEAS = sorted({m for w in [WEIGHTS] + list(ALTERNATIVES.values()) for m in w})
mu = {m: F(city[m]) / DC_N for m in MEAS}  # DC's yearly average per district

def obs(r):
    n = F(r.get('smd_count') or 1)
    return {m: (F(r[m]) * 3, n * 3) for m in MEAS}  # 3-year count and district-years

# how strongly to pull each measure toward DC, from the spread among districts (method of moments, Poisson-gamma),
# the same as the traffic scorecard
A = {}
for m in MEAS:
    pairs = [obs(r)[m] for r in smd]
    rates = [o / e for o, e in pairs]; E = [e for _, e in pairs]
    mean = sum(o for o, _ in pairs) / sum(E)
    var = sum((x - mean) ** 2 for x in rates) / len(rates)
    tau2 = max(var - mean / (sum(E) / len(E)), 1e-9)
    A[m] = max(3.0, mean ** 2 / tau2)
print('pull toward DC (prior cases)', {k: round(v, 1) for k, v in A.items()})

def standing(r, W):
    o = obs(r); num = den = 0; parts = {}
    for m, wt in W.items():
        O, E = o[m]
        parts[m] = (O + A[m]) / (E + A[m] / mu[m]) / mu[m]
        num += wt * math.log2(parts[m]); den += wt
    return 2 ** (num / den), parts

# plus or minus: half all incidents, half violent incidents, each against DC's change, smoothed for small counts
tot = lambda k: sum(F(r[k]) for r in smd)
g_all = tot('all_last_2y') / tot('all_prev_2y'); g_v = tot('violent_last_2y') / tot('violent_prev_2y')
K = 15
def trend(r):
    a1, a2, v1, v2 = (F(r[k]) for k in ('all_prev_2y', 'all_last_2y', 'violent_prev_2y', 'violent_last_2y'))
    ra = (a2 + K) / (a1 * g_all + K); rv = (v2 + K) / (v1 * g_v + K)
    return 2 ** (0.5 * math.log2(ra) + 0.5 * math.log2(rv))

CUT = [(0.5, 'A'), (0.8, 'B'), (1.25, 'C'), (2.0, 'D'), (math.inf, 'F')]
SIGN = 0.08  # 8% better or worse than DC's change, the same line as the traffic scorecard
def letter(s, t):
    return next(l for c, l in CUT if s <= c), ('+' if t <= 1 - SIGN else ('-' if t >= 1 + SIGN else ''))

ORDER = 'ABCDF'
# areas with property crime at least this many times the DC rate per district are listed on the About tab: that much
# theft usually means stores, offices, hotels or nightlife drawing many visitors, while grades count crime against
# residents. The flag explains grades; it does not change them.
VISITOR_CUT = 4
def grade_rows(rows, W):
    out = []
    for r in rows:
        s, parts = standing(r, W); t = trend(r); L, sg = letter(s, t)
        out.append(dict(standing=s, parts=parts, trend=t, letter=L, sign=sg))
    return out
def spread(res):
    return dict(sorted(collections.Counter(o['letter'] for o in res).items())), dict(collections.Counter(o['sign'] or 'none' for o in res))

print(f'DC change over 24 months: all incidents {round((g_all - 1) * 100)}%, violent {round((g_v - 1) * 100)}%')
for name, W in [('chosen ' + ' / '.join(f'{k} {round(v * 100)}' for k, v in WEIGHTS.items()), WEIGHTS)] + list(ALTERNATIVES.items()):
    print('\n' + name)
    for lvl, rows in (('smd', smd), ('anc', anc), ('ward', ward)):
        L, S = spread(grade_rows(rows, W)); print(f'  {lvl:5}', L, S)

# write the chosen grades into the tables
GCOLS = ['grade', 'grade_letter', 'grade_sign', 'grade_sort', 'harm_vs_dc'] + [m + '_vs_dc' for m in WEIGHTS] + ['trend_vs_dc_pct', 'visitor_note']
for fn, rows, key in (('dc-crime-by-smd.csv', smd, 'smd'), ('dc-crime-by-anc.csv', anc, 'anc'), ('dc-crime-by-ward.csv', ward, 'ward')):
    res = grade_rows(rows, WEIGHTS)
    for r, o in zip(rows, res):
        r.update({'grade': o['letter'] + o['sign'], 'grade_letter': o['letter'], 'grade_sign': o['sign'],
                  'grade_sort': ORDER.index(o['letter']) * 3 + {'+': 0, '': 1, '-': 2}[o['sign']],
                  'harm_vs_dc': round(o['standing'], 2), 'trend_vs_dc_pct': round((o['trend'] - 1) * 100)})
        r.update({m + '_vs_dc': round(o['parts'][m], 2) for m in WEIGHTS})
        r['visitor_note'] = 1 if o['parts']['property'] >= VISITOR_CUT else 0
    head = [key] + GCOLS[:2] + [c for c in rows[0] if c not in GCOLS and c != key] + GCOLS[2:]
    with open(P(fn), 'w', newline='') as fh:
        w = csv.DictWriter(fh, head); w.writeheader(); w.writerows(rows)
    print(f'{key} visitor note:', [r[key] for r in rows if r['visitor_note']])
    if key == 'ward': print('\nwards', [(r['ward'], r['grade'], r['harm_vs_dc'], r['trend_vs_dc_pct']) for r in rows])
city.update({'violent_2y_change_pct': round((g_v - 1) * 100), 'all_2y_change_pct': round((g_all - 1) * 100)})
with open(P('dc-crime-city.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(city)); w.writeheader(); w.writerow(city)
