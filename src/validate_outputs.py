"""Verify the dashboard payload and checked-in numeric findings against their inputs."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import base64
import csv
import gzip
import json
import re

from report_numbers import synchronize

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'lagan_311_open_data_2023_rvsd3.csv': 'closed_dt',
    'lagan_311_open_data_2024_rvsd3.csv': 'closed_dt',
    'legacy_2025.csv': 'closed_dt',
    'legacy_2026.csv': 'closed_dt',
    'new_system_2025_2026.csv': 'close_date',
}
BAD_TEXT = re.compile(r'\d\?\d| \? |\ufffd')


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ('script','style'):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def validate():
    page = (ROOT/'docs/index.html').read_text(encoding='utf-8')
    visible = VisibleText()
    visible.feed(page)
    if '\ufffd' in page or BAD_TEXT.search(' '.join(visible.parts)):
        raise ValueError('Dashboard contains a damaged label or replacement character')
    match = re.search(r"const packed='([^']+)'",page)
    if match is None:
        raise ValueError('Dashboard payload missing')
    records = json.loads(gzip.decompress(base64.b64decode(match[1],validate=True)))
    expected, actual = Counter(), Counter()
    for filename, column in SOURCES.items():
        system = 'New' if column == 'close_date' else 'Legacy'
        with (ROOT/'data/raw'/filename).open(encoding='utf-8-sig',newline='') as source:
            for row in csv.DictReader(source):
                closed = bool(row[column].strip())
                expected[system,'requests'] += 1
                expected[system,'closed'] += closed
                expected[system,'no close'] += not closed
    for _,system,category,area,total,durations,_recent in records:
        if total < len(durations) or BAD_TEXT.search(category+' '+area):
            raise ValueError('Dashboard contains invalid request counts or damaged filter labels')
        actual[system,'requests'] += total
        actual[system,'closed'] += len(durations)
        actual[system,'no close'] += total-len(durations)
    if actual != expected:
        raise ValueError(f'Dashboard totals {actual} differ from source totals {expected}')
    synchronize()
    print('Validated record counts, closed counts, labels and generated report findings.')
    for system in ['Legacy','New']:
        print(system, {key:actual[system,key] for key in ['requests','closed','no close']})


if __name__ == '__main__':
    validate()
