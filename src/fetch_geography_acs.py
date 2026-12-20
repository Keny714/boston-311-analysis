"""Fetch public geography and ACS bulk snapshots without an API key.
Existing files are preserved. Remove a snapshot deliberately before refreshing it.
"""
from pathlib import Path
import subprocess,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
items={
'data/raw/geography/census2020_bg_neighborhoods.json':'https://data.boston.gov/dataset/2513408b-b130-43f6-83d6-0f896ff3b2cc/resource/37c3db4c-e1c8-44b2-83ef-e4f6ada613ed/download/census2020_bg_neighborhoods.json',
'data/raw/geography/census2020_blockgroups.json':'https://data.boston.gov/dataset/c478b600-3e3e-46fd-9f57-da89459e9928/resource/98201cf0-8aa9-4751-a34d-4d45191a3456/download/census2020_blockgroups.json'}
for table in ['b01003','b25003','b19001']:
 items[f'data/raw/acs2024/acsdt5y2024-{table}.dat']=f'https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-{table}.dat'
def fetch(root):
    """Fetch missing inputs into a build copy and record the file hashes."""
    manifest = []
    for relative, url in items.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            part = path.with_suffix(path.suffix + '.part')
            subprocess.run(['curl','-fLsS','--retry','3','--max-time','300','-o',str(part),url],check=True)
            part.replace(path)
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream,'sha256').hexdigest()
        manifest.append(dict(file=relative,url=url,bytes=path.stat().st_size,sha256=digest))
    destination = root/'data/raw/geography_acs_manifest.json'
    destination.write_text(json.dumps({'acs_vintage':'2020-2024','sources':manifest},indent=2),encoding='utf-8')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='Build copy directory')
    output = parser.parse_args().out.resolve()
    if output == ROOT or not (output/'.boston311-build').is_file():
        parser.error('Use a build directory created by src/rebuild.py.')
    fetch(output)
