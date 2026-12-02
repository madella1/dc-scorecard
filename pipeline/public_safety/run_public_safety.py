"""Run the whole public safety pipeline. usage: python pipeline/public_safety/run_public_safety.py [options]

Raw downloads live in a work folder OUTSIDE the repo (default: dc-scorecard-work in your home folder):
  geo/Single_Member_District_-_2023.geojson   DC Open Data (shared with the traffic scorecard)
  geo/Ward_-_2022.geojson                     DC Open Data (shared with the traffic scorecard)
  dl/crime/Crime_Incidents_{year}.csv         downloaded by fetch_crime.py (step 1), 2016 to now
  out/dc-district-outlines.json, out/dc-major-roads.json   map files built by the traffic pipeline
Results go to WORK/out-public-safety, then publish_crime.py copies them into data/public-safety/ in the repo.

Options:
  --work PATH     use a different work folder
  --no-fetch      reuse the crime files already in WORK/dl/crime instead of downloading fresh ones
  --no-publish    build everything in WORK/out-public-safety but leave the repo's data files alone"""
import os, subprocess, sys, time

args = sys.argv[1:]
def opt(name):
    if name in args: args.remove(name); return True
    return False
WORK = os.path.expanduser('~/dc-scorecard-work')
if '--work' in args:
    i = args.index('--work'); WORK = args[i + 1]; del args[i:i + 2]
NO_FETCH, NO_PUBLISH = opt('--no-fetch'), opt('--no-publish')
if args: raise SystemExit('unknown option: ' + ' '.join(args))

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(WORK, *a)
CRIME, SMD, WARD, OUT = P('dl', 'crime'), P('geo', 'Single_Member_District_-_2023.geojson'), P('geo', 'Ward_-_2022.geojson'), P('out-public-safety')
for d in (CRIME, OUT): os.makedirs(d, exist_ok=True)
missing = [f for f in (SMD, WARD) if not os.path.exists(f)]
if NO_FETCH and not any(f.startswith('Crime_Incidents_') for f in os.listdir(CRIME)): missing.append(os.path.join(CRIME, 'Crime_Incidents_{year}.csv'))
if missing: raise SystemExit('Missing input files:\n  ' + '\n  '.join(missing))

steps = [] if NO_FETCH else [(os.path.join(HERE, 'fetch_crime.py'), [CRIME])]
steps += [(os.path.join(HERE, '..', 'smd_ward.py'), [SMD, WARD, os.path.join(OUT, 'smd_ward.json')]),
          (os.path.join(HERE, 'process_crime.py'), [CRIME, SMD, os.path.join(OUT, 'smd_ward.json'), OUT]),
          (os.path.join(HERE, 'grade_crime.py'), [OUT])]
if not NO_PUBLISH: steps.append((os.path.join(HERE, 'publish_crime.py'), [WORK, os.path.dirname(os.path.dirname(HERE))]))
env = dict(os.environ, PYTHONUTF8='1')  # read and write files as UTF-8 on Windows
for script, a in steps:
    print(f'\n=== {os.path.basename(script)}', flush=True); t = time.time()
    r = subprocess.run([sys.executable, '-X', 'utf8', '-W', 'ignore', script] + a, env=env)
    if r.returncode: raise SystemExit(f'{os.path.basename(script)} failed (exit {r.returncode}). Nothing after it was run.')
    print(f'--- done in {time.time() - t:.0f}s', flush=True)
print('\nAll steps finished. Results are in', OUT)
