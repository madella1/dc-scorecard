"""Match each single-member district to its ward. usage: smd_ward.py SMD_GEO WARD_GEO OUT_JSON
SMD_GEO is Single_Member_District_-_2023.geojson and WARD_GEO is Ward_-_2022.geojson, both from DC Open Data.
Each district goes to the ward it overlaps most (districts sit inside wards, so the overlap is nearly 100%).
Writes {"1A01": "1", ...}, which build.py reads."""
import json, re, sys
from shapely.geometry import shape

SMD_GEO, WARD_GEO, OUT = sys.argv[1:4]
def ward_id(p):
    for k in ('WARD', 'WARD_ID', 'NAME', 'LABEL'):
        if p.get(k) not in (None, ''):
            m = re.search(r'\d', str(p[k]))
            if m: return m.group(0)
    raise SystemExit('no ward number found in ward properties: ' + str(p))
wards = [(ward_id(f['properties']), shape(f['geometry']).buffer(0)) for f in json.load(open(WARD_GEO))['features']]
out, low = {}, []
for f in json.load(open(SMD_GEO))['features']:
    sid = f['properties']['SMD_ID']; g = shape(f['geometry']).buffer(0)
    share = sorted(((g.intersection(wg).area / g.area, w) for w, wg in wards), reverse=True)[0]
    out[sid] = share[1]
    if share[0] < 0.95: low.append((sid, share[1], round(share[0], 3)))
json.dump(dict(sorted(out.items())), open(OUT, 'w'), indent=0)
print('districts', len(out), 'wards', sorted(set(out.values())))
if low: print('districts less than 95% inside one ward (check these):', low)
