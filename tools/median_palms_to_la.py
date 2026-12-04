"""Swaps the palms of a planted median (tools/build_moulay_youssef_median.py)
for tall California fan palms (Washingtonia, assets/plants/palm_la.glb):
the median's palm items leave its json and come back, at the same spots, as
hand-placed trees (palm_la_tall_free 25 m, every 4th palm_la_free 19 m) in a
.props.json for src/main.js extraProps. Run again after regenerating the
median (it only moves what is still a palm in the json).

    python3 tools/median_palms_to_la.py assets/median/moulay_youssef.json assets/median/moulay_youssef_palms.props.json
"""
import sys, json

ROAD_Y, SINK = 0.05, 0.06            # src/median.js: the boulevard's surface, pieces set into the lawn

src, out = sys.argv[1], sys.argv[2]
data = json.load(open(src))
top = ROAD_Y + data['height'] - SINK
palms = [i for i in data['items'] if i[0].startswith('palm')]
if palms:
    data['items'] = [i for i in data['items'] if not i[0].startswith('palm')]
    props = [['palm_la_free' if k % 4 == 3 else 'palm_la_tall_free', x, round(top, 3), z, yaw]
             for k, (_, x, z, yaw) in enumerate(palms)]
    json.dump(data, open(src, 'w'), separators=(',', ':'))
    json.dump(props, open(out, 'w'))
print(len(palms), 'palms ->', out)
