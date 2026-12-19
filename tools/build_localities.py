"""Rebuild the two local GeoNames indexes from the licensed cities15000 archive."""
import hashlib
import io
import json
import sys
import unicodedata
import zipfile
from pathlib import Path


def build(archive: Path):
    raw = archive.read_bytes()
    print("ZIP SHA-256", hashlib.sha256(raw).hexdigest())
    labels, names = [], []
    with zipfile.ZipFile(io.BytesIO(raw)).open('cities15000.txt') as src:
        for line in src:
            r = line.decode().rstrip('\n').split('\t')
            if r[6] != 'P' or r[7] in ('PPLX', 'PPLH', 'PPLQ', 'PPLW', 'PPLD') or not r[8]:
                continue
            lat, lon = round(float(r[4]), 3), round(float(r[5]), 3)
            pop, capital = int(r[14] or 0), r[7] == 'PPLC'
            labels.append([lat, lon, r[1], r[8], pop, capital])
            if pop < 100000 and not capital:
                continue
            aliases = sorted({a for a in r[3].split(',') if 2 <= len(a) <= 80
                              and any(c.isalpha() and 'LATIN' not in unicodedata.name(c, '') for c in a)})
            names.append([int(r[0]), r[1], r[8], lat, lon, r[17], aliases])
    root = Path(__file__).resolve().parents[1]
    for path, rows in (('frontend/public/localities.json', labels), ('backend/app/city_names.json', names)):
        data = ',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in sorted(rows))
        (root / path).write_text('[\n'+data+'\n]\n', encoding='utf8', newline='\n')
        print(path, len(rows), len(data.encode()))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
