import io
import re

s = io.open(r'C:\dev\game\resultats_opencode\comparatif.html', encoding='utf8').read()
i = s.find('<!--DOMAINE:DEBUT-->')
j = s.find('<!--DOMAINE:FIN-->')
bloc = s[i:j]
print('bloc', len(bloc), 'caracteres')
print('table bandes presente :', 'Teinte par bande' in bloc)
for ligne in re.findall(r'<tr><td>(?:ombres|bas|moyens|hauts|très hauts)[\s\S]*?</tr>', bloc):
    print(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' | ', ligne)).strip())
print()
for m in re.findall(r'<div class="note">Distance[\s\S]{0,260}', bloc):
    print(re.sub(r'\s+', ' ', m))
print()
for m in re.findall(r'150\+ frames[\s\S]{0,120}', bloc):
    print(re.sub(r'\s+', ' ', m))
