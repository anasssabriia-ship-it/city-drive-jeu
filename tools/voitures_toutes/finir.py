# (2026-11-30) après chaine.py : fiches (Donnees/voitures/<nom>.json) des seules voitures dont la caisse SK_<nom> a bien
# été importée (sinon la circulation croirait la voiture prenable sans maillage), et banque de son de chacune
# (Donnees/audio/banks.json : copie de la banque d'un modèle proche ; sauvegarde banks.json.avant_bus).
#   python tools/voitures_toutes/finir.py
import json, os, shutil, subprocess, sys
JEU = r'C:\dev\game'; CASA = r'C:\dev\Casa'
PACK = ['car_lite', 'bmw_m8', 'mercedes_a45', 'honda_civic', 'ford_fusion', 'mercedes_cls55', 'lada_jigouli', 'alfa_romeo_sz']
CS = ['vehCar_vehicle02', 'vehCar_vehicle03', 'vehCar_vehicle05', 'vehCar_vehicle06', 'vehCar_vehicle07', 'vehCar_vehicle12',
      'vehCar_vehicle13', 'vehVan_vehicle01', 'vehVan_vehicle09', 'vehTruck_vehicle04', 'vehTruck_vehicle08',
      'vehTruck_vehicle11', 'vehBus_vehicle10']
noms = PACK + ['cs_' + v for v in CS]
prets = [n for n in noms if os.path.exists(os.path.join(CASA, 'Content', 'Casa', 'Voitures', n, 'SK_%s.uasset' % n))
         and os.path.exists(os.path.join(JEU, 'export_unreal', 'voitures', n + '.json'))]
print('caisses importées :', len(prets), '/', len(noms), 'manquent :', [n for n in noms if n not in prets])
if prets:
    r = subprocess.run([sys.executable, os.path.join(JEU, 'tools', 'unreal', 'voitures_fiches.py')], env=dict(os.environ, CASA_FICHES_NOMS=','.join(prets)))
    assert r.returncode == 0
# banques de son : modèle proche
SOURCE = {'car_lite': 'petit_taxi', 'bmw_m8': 'bmw_m5_f90', 'mercedes_a45': 'mercedes_190e_evo2', 'honda_civic': 'petit_taxi',
          'ford_fusion': 's600', 'mercedes_cls55': 's600', 'lada_jigouli': 'petit_taxi', 'alfa_romeo_sz': 'ferrari_ff'}
for v in CS:
    SOURCE['cs_' + v] = 'casabus' if 'Bus' in v else 'grand_taxi' if ('Truck' in v or 'Van' in v) else 's600'
bj = os.path.join(CASA, 'Donnees', 'audio', 'banks.json')
if not os.path.exists(bj + '.avant_bus'): shutil.copy(bj, bj + '.avant_bus')
b = json.load(open(bj, encoding='utf8')); m = b['models']; k = 0
for n in prets:
    if n not in m and SOURCE.get(n) in m: m[n] = json.loads(json.dumps(m[SOURCE[n]])); m[n]['_copie_de'] = SOURCE[n]; k += 1
json.dump(b, open(bj, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
print('banques ajoutées :', k)
json.dump(prets, open(os.path.join(JEU, 'tools', 'voitures_toutes', 'prets.json'), 'w'), indent=1)
