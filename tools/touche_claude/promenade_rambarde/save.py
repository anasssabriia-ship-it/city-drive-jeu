import json, sys, base64, os
d = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
for i, s in enumerate(d['shots']): open(f'{out}/vue_{i}.png', 'wb').write(base64.b64decode(s.split(',', 1)[1]))
for h in d['heights']: print(h['x'], h['col'])
