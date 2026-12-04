"""Download only the engine recordings selected on Commons; keep source/licence metadata.
Original downloads stay in render-backups, edited short loops go in assets/audio/engines.
"""
from pathlib import Path
import hashlib, json, urllib.request, urllib.parse, time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'render-backups/vehicle_refine_20261110/sound_sources'
SOURCES = {
    'bmw_m8': 'BMW M8 Competition - engine and exhaust sound (YouTube QYNnRtTj-r4).opus',
    'ferrari_ff': 'Ferrari FF - engine and exhaust sound (YouTube PsNPUYhhWU0).opus',
    'gallardo': 'Lamborghini Gallardo LP570-4 Superleggera.ogg',
    'aventador': 'Lamborghini Aventador - engine and exhaust sound (YouTube oMKxhIcSmZs).opus',
    'logan': 'Autostarten und wegfahren 01.ogg',
}

def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'CityDriveSoundResearch/1.0 (local game sound adaptation)'}), timeout=60).read()

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    metadata = {}
    for key, title in SOURCES.items():
        name = title.replace(' ', '_')
        digest = hashlib.md5(name.encode()).hexdigest()
        url = f'https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{urllib.parse.quote(name)}'
        path = OUT / (key + Path(title).suffix)
        if not path.exists():
            time.sleep(3)
            try:
                path.write_bytes(fetch(url))
            except urllib.error.HTTPError as error:
                if error.code != 429: raise
                time.sleep(15)
                path.write_bytes(fetch(url))
        metadata[key] = {'title': title, 'file': str(path.relative_to(ROOT)), 'url': url,
                         'page': 'https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(name),
                         'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        print(key, path.stat().st_size, flush=True)
    (OUT / 'sources.json').write_text(json.dumps(metadata, indent=2))
