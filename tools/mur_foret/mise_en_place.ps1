# (2026-11-26) Attend la fin des imports de la chaîne Bourgogne 2 (« lot 15 » dans son journal), puis met en place
# l'import en deux temps (import_unreal.nouveau.py) et recalcule les empreintes (fichier + positions) des modèles importés
# ce soir par les chaînes Bourgogne et Bourgogne 2.
Set-Location C:\dev\game
while (-not (Test-Path tools\bourgogne2\run.log) -or -not (Select-String -Path tools\bourgogne2\run.log -Pattern 'lot 15' -SimpleMatch -Quiet)) { Start-Sleep -Seconds 30 }
Copy-Item tools\mur_foret\import_unreal.py tools\mur_foret\import_unreal.avant_deux_temps.py -Force
Copy-Item tools\mur_foret\import_unreal.nouveau.py tools\mur_foret\import_unreal.py -Force
$py = @'
import sys, json
sys.path.insert(0, r'C:\dev\game\tools\mur_foret'); import empreintes as emp
man = json.load(open(emp.os.path.join(emp.EXPORT, 'manifeste.json'), encoding='utf8'))
urls = set()
for f in (r'tools\bourgogne_retouches\run.log', r'tools\bourgogne2\run.log'):
    t = open(f, 'rb').read().decode('utf-16', 'ignore')
    for l in t.splitlines():
        if l.startswith('URLS'): urls |= set(l.split(':', 2)[2].split())
E = {}
for u in sorted(urls):
    h = emp.calculer(u, man)
    if h: E[u] = h
json.dump(E, open(emp.FICHIER, 'w', encoding='utf8'), indent=0, sort_keys=True)
print('EMPREINTES', len(E), '/', len(urls))
'@
$py | python -
"MIS EN PLACE " + (Get-Date)
