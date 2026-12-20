"""Rebuild the Boston 311 portfolio into a dedicated output directory."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

from fetch_geography_acs import fetch, items as geography_inputs

ROOT = Path(__file__).resolve().parents[1]
RESOURCES = {
    'e6013a93-1321-4f2a-bf91-8d8a02f1e62f': 'lagan_311_open_data_2023_rvsd3.csv',
    'dff4d804-5031-443a-8409-8344efd0e5c8': 'lagan_311_open_data_2024_rvsd3.csv',
    '9d7c2214-4709-478a-a2e8-fb2020a5bb94': 'legacy_2025.csv',
    '1a0b420d-99f1-4887-9851-990b2a5a6e17': 'legacy_2026.csv',
    '254adca6-64ab-4c5c-9fc0-a6da622be185': 'new_system_2025_2026.csv',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'build/boston311',
                        help='Build directory (default: build/boston311)')
    parser.add_argument('--download', action='store_true',
                        help='Fetch missing snapshots into the build directory')
    args = parser.parse_args()
    output = args.out.resolve()
    if output in ROOT.parents or (output.is_relative_to(ROOT) and
                                   not output.is_relative_to(ROOT/'build')):
        parser.error('Use the repository build/ folder or a dedicated external build directory.')
    marker = output/'.boston311-build'
    if output.exists() and any(output.iterdir()) and not marker.is_file():
        parser.error('Choose an empty directory or a previous Boston 311 build.')
    inputs = [f'data/raw/{name}' for name in RESOURCES.values()] + list(geography_inputs)
    if not args.download:
        missing = [name for name in inputs if not (ROOT/name).is_file() and not (output/name).is_file()]
        if missing:
            parser.error('Local snapshots missing. Use --download for a fresh clone. Missing: ' + ', '.join(missing))
    output.mkdir(parents=True, exist_ok=True)
    if any(path.is_symlink() or path.is_junction() for path in output.rglob('*')):
        parser.error('Build directories cannot contain symbolic links or junctions.')
    marker.touch()
    for relative in inputs:
        original = ROOT/relative
        if original.is_file():
            copy = output/relative
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original,copy)
    missing_311 = {key:name for key,name in RESOURCES.items() if not (output/'data/raw'/name).exists()}
    if missing_311:
        catalog_url = 'https://data.boston.gov/api/3/action/package_show?id=311-service-requests'
        with urllib.request.urlopen(catalog_url,timeout=60) as response:
            catalog = json.load(response)
        urls = {entry['id']:entry['url'] for entry in catalog['result']['resources']}
        for key,name in missing_311.items():
            final = output/'data/raw'/name
            final.parent.mkdir(parents=True,exist_ok=True)
            partial = final.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--retry','3','--max-time','600','-o',str(partial),urls[key]],check=True)
            partial.replace(final)
    fetch(output)
    (output/'data/processed').mkdir(parents=True,exist_ok=True)
    for folder in ('src','dashboard'):
        shutil.copytree(ROOT/folder,output/folder,dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(ROOT/'README.md',output/'README.md')
    jobs = [('describe_requests',),('neighborhood_equity',),('transition_equity',),
            ('equity_sensitivity',),('forecast',),('forecast_later',),('build_dashboard',),('report_numbers','--write'),('validate_outputs',)]
    for job,*options in jobs:
        print(f'Running {job}',flush=True)
        subprocess.run([sys.executable,str(output/'src'/f'{job}.py'),*options],
                       cwd=output,env={**os.environ,'OMP_NUM_THREADS':'4'},check=True)
    print(output/'docs/index.html')


if __name__ == '__main__':
    main()
