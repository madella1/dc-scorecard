"""Run the whole traffic safety pipeline, start to finish. usage: python pipeline/run_pipeline.py [options]

Raw downloads live in a work folder OUTSIDE the repo (default: dc-scorecard-work in your home folder):
  geo/Single_Member_District_-_2023.geojson   DC Open Data
  geo/Ward_-_2022.geojson                     DC Open Data
  geo/Traffic_Volume_-_2025.geojson           DC Open Data (DDOT)
  geo/Roadway_Functional_Classification.geojson  DC Open Data (DDOT)
  geo/traffic/Traffic_Volume_-_{2018..2025}.geojson  DDOT traffic for each year (optional; without it every year uses 2025)
  fars/FARS{2018..2024}NationalCSV.zip        NHTSA FARS
  census/SUB-EST2020_ALL.csv, census/sub-est2025.csv   US Census Bureau
  dl/Crashes_in_DC.csv                        downloaded by fetch_crashes.py (step 1)
Results go to WORK/out, then publish_data.py copies them into data/traffic-safety/ in the repo.

Options:
  --work PATH     use a different work folder
  --no-fetch      reuse the crash file already in WORK/dl instead of downloading a fresh one
  --no-peers      skip peers.py (peer cities only change when new FARS or Census files come out)
  --no-publish    build everything in WORK/out but leave the repo's data files alone"""
import os, subprocess, sys, time

args = sys.argv[1:]
def opt(name):
    if name in args: args.remove(name); return True
    return False
WORK = os.path.expanduser('~/dc-scorecard-work')
if '--work' in args:
    i = args.index('--work'); WORK = args[i + 1]; del args[i:i + 2]
NO_FETCH, NO_PEERS, NO_PUBLISH = opt('--no-fetch'), opt('--no-peers'), opt('--no-publish')
if args: raise SystemExit('unknown option: ' + ' '.join(args))

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
P = lambda *a: os.path.join(WORK, *a)
CSV, SMD, WARD = P('dl', 'Crashes_in_DC.csv'), P('geo', 'Single_Member_District_-_2023.geojson'), P('geo', 'Ward_-_2022.geojson')
TRAFFIC, FC = P('geo', 'Traffic_Volume_-_2025.geojson'), P('geo', 'Roadway_Functional_Classification.geojson')
for d in ('dl', 'geo', 'fars', 'census', 'out'): os.makedirs(P(d), exist_ok=True)

need = [SMD, WARD, TRAFFIC, FC] + ([CSV] if NO_FETCH else []) + ([] if NO_PEERS else [P('census', 'SUB-EST2020_ALL.csv'), P('census', 'sub-est2025.csv')])
missing = [f for f in need if not os.path.exists(f)]
if not NO_PEERS and not any(f.startswith('FARS') for f in os.listdir(P('fars'))): missing.append(P('fars', 'FARS{year}NationalCSV.zip'))
if NO_PEERS and not os.path.exists(P('out', 'peer_summary.json')): missing.append(P('out', 'peer_summary.json') + ' (run once without --no-peers)')
if missing: raise SystemExit('Missing input files:\n  ' + '\n  '.join(missing))

steps = []
if not NO_FETCH: steps.append(('fetch_crashes.py', [CSV]))
steps += [('smd_ward.py', [SMD, WARD, P('out', 'smd_ward.json')]),
          ('process.py', [CSV, SMD, P('out', 'data.json'), TRAFFIC, FC] + ([P('geo', 'traffic')] if os.path.isdir(P('geo', 'traffic')) else [])),
          ('trend.py', [CSV, SMD, P('out', 'trend.json')]),
          ('build.py', [WORK, SMD, FC])]
if not NO_PEERS: steps.append(('peers.py', [WORK]))
steps.append(('grade.py', [P('out')]))
if not NO_PUBLISH: steps.append(('publish_data.py', [WORK, REPO]))

# -X utf8: read and write files as UTF-8 (Windows otherwise uses an older encoding); -W ignore hides shapely warnings
env = dict(os.environ, PYTHONUTF8='1')
for script, a in steps:
    print(f'\n=== {script}', flush=True); t = time.time()
    r = subprocess.run([sys.executable, '-X', 'utf8', '-W', 'ignore', os.path.join(HERE, script)] + a, env=env)
    if r.returncode: raise SystemExit(f'{script} failed (exit {r.returncode}). Nothing after it was run.')
    print(f'--- {script} done in {time.time() - t:.0f}s', flush=True)
print('\nAll steps finished.' + ('' if NO_PUBLISH else ' Review the changes with git diff before committing.'))
