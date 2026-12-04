"""Build review sheets and notes from the actual reimported GLB renders."""
from pathlib import Path
import hashlib,json,struct,shutil,io
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[3]
ASSETS=ROOT/'assets/models_touche_claude'
COMPARE=ROOT/'comparaisons/trois_batiments_refinement_20261111'
BACKUP=ROOT/'render-backups/trois_batiments_refinement_20261111/before'
KEYS=['hotel_balcons_reference','go_deep_chantier','immeuble_courbe_contemporain']
TITLES=['Hôtel à balcons','Chantier GO DEEP.','Immeuble contemporain courbe']
DETAILS=['detail_entree','detail_structure','detail_garde_corps']
CHANGES=[
 ['Vitrages nuancés par baie, en gardant les cadres et les ouvertures de Claude.',
  'Couronnements et platines des garde-corps, profil de marquise et portail doré.',
  'Plaque arabe nettoyée depuis les glyphes fournis, sans recopier la pierre autour.',
  'Deux petits palmiers repris en folioles courbes, sans modifier les pots ni les troncs.'],
 ['Six fenêtres réelles réalignées dans les vides des trois H, avec cadres et ouvertures du mur.',
  'Impression bleue de l’isolant nettoyée des fragments de fenêtres photographiées.',
  'Deux poutres diagonales en profil I, platines, boulons et fixations du caisson.',
  'Grilles arrière et poignée de service, vitrages nuancés.'],
 ['Lame continue de Claude resserrée : déport du centre pied/sommet de 10,5 à 5,4 m.',
  'Pied raccordé à la lame, peau continue sans cloisons internes et matériau uni pour enlever les stries.',
  'Perforations en découpe alpha conservées, UV continus selon la longueur de l’arrondi ; attaches ajoutées.',
  'Traverses des vitrages, UV du toit corrigées, couvre-joint d’angle, haie épaissie.',
  'Deux couronnes de palmiers en folioles courbes, troncs et positions conservés.']]
ISSUES=[
 'Les petites palmes étaient plates, les vitrages uniformes et la plaque arabe conservait des fragments du fond photographié.',
 'Les anciennes fenêtres se retrouvaient derrière les montants des H ; les trous visibles devaient suivre les vides de l’isolant. Les diagonales étaient des barres rondes.',
 'La lame descendait trop loin à droite ; son pied présentait des raccords par tranches. Les UV des perforations changeaient d’axe dans le virage et celles du toit créaient des stries.']
FONTPATH='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'

def font(size):return ImageFont.truetype(FONTPATH,size)

def paste_fit(canvas,path,box):
    image=Image.open(path).convert('RGB');image.thumbnail((box[2]-box[0],box[3]-box[1]),Image.Resampling.LANCZOS)
    canvas.paste(image,(box[0]+(box[2]-box[0]-image.width)//2,box[1]+(box[3]-box[1]-image.height)//2))

def gltf(path):
    raw=path.read_bytes();return json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])

def finish():
    summary=[];overview=Image.new('RGB',(2400,1980),'#f0f0ed');draw=ImageDraw.Draw(overview)
    for row,key in enumerate(KEYS):
        out=ASSETS/(key+'_refine');before=COMPARE/key/'avant'
        old=json.loads((BACKUP/key/'model_info.json').read_text());new=json.loads((out/'model_info.json').read_text())
        validation=json.loads((out/'validation.json').read_text());assert validation['passed'],key
        assert validation['sha256']==hashlib.sha256((out/(key+'_refine.glb')).read_bytes()).hexdigest(),key
        previous=json.loads((before/'render_manifest.json').read_text());current=json.loads((out/'render_manifest.json').read_text())
        assert len(previous)==2 and len(current)==7,(key,'Incomplete render review')
        for p in previous:
            c=next(c for c in current if c['view']==p['view'])
            fields=['camera','target','type','orthographic_scale' if c['type']=='ORTHO' else 'lens']
            for field in fields:assert c[field]==p[field],(key,field)
        old_glb=BACKUP/key/(key+'_claude.glb');new_glb=out/(key+'_refine.glb')
        assert (out/'render_manifest.json').stat().st_mtime>=new_glb.stat().st_mtime,(key,'Stale render manifest')
        assert all((out/c['file']).stat().st_mtime>=new_glb.stat().st_mtime for c in current),(key,'Stale renders')
        scene=gltf(new_glb)
        if key=='immeuble_courbe_contemporain':
            material=next(m for m in scene['materials'] if 'perfore' in m['name'].lower())
            texture=scene['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]
            buffer=scene['bufferViews'][scene['images'][texture['source']]['bufferView']]
            raw=new_glb.read_bytes();json_size=struct.unpack_from('<I',raw,12)[0];offset=28+json_size+buffer.get('byteOffset',0)
            embedded=Image.open(io.BytesIO(raw[offset:offset+buffer['byteLength']])).convert('RGBA')
            expected=Image.open(out/'textures/perforations_regulieres.png').convert('RGBA')
            assert embedded.size==expected.size and embedded.tobytes()==expected.tobytes(),'Perforation RGBA altered on export'
        for mesh in scene['meshes']:
            for primitive in mesh['primitives']:
                material=scene['materials'][primitive['material']]
                if 'baseColorTexture' in material.get('pbrMetallicRoughness',{}):assert 'TEXCOORD_0' in primitive['attributes'],(key,material['name'])
        triangles=sum(scene['accessors'][p['indices']]['count']//3 for m in scene['meshes'] for p in m['primitives'])
        assert triangles==new['triangles'],(key,triangles,new['triangles'])
        metrics={'key':key,'title':TITLES[row],'before_bytes':old_glb.stat().st_size,'after_bytes':new_glb.stat().st_size,
                 'before_triangles':old['triangles'],'after_triangles':triangles,'before_bounds_blender':old['bounds_blender'],
                 'after_bounds_blender':new['bounds_blender'],'primitives':sum(len(m['primitives']) for m in scene['meshes']),
                 'same_camera_and_light':True,'validation_passed':True,'source_sha256':new['source_claude_sha256']}
        summary.append(metrics)
        sheet=Image.new('RGB',(2400,1250),'#f0f0ed');d=ImageDraw.Draw(sheet)
        d.text((28,12),TITLES[row]+' — reprise de la version Claude',font=font(32),fill='#20252b')
        for col,title in enumerate(['Référence fournie','Avant — Claude','Après — refinement Codex']):
            d.text((col*800+24,65),title,font=font(25),fill='#20252b')
        paste_fit(sheet,out/'reference.png',(10,110,790,725))
        paste_fit(sheet,before/'perspective.png',(805,110,1595,725));paste_fit(sheet,out/'perspective.png',(1605,110,2395,725))
        d.text((28,758),'Détails après réimport du GLB — caméra et éclairage identiques avant/après',font=font(25),fill='#20252b')
        paste_fit(sheet,before/(DETAILS[row]+'.png'),(802,805,1598,1240));paste_fit(sheet,out/(DETAILS[row]+'.png'),(1602,805,2398,1240))
        text=[f"Triangles : {old['triangles']:,} → {triangles:,}".replace(',',' '),
              f"GLB : {metrics['before_bytes']/1e6:.2f} → {metrics['after_bytes']/1e6:.2f} Mo",
              'Sources Claude conservées.', 'Textures embarquées, ≤ 2 048 px.', 'Placement dans la ville non modifié.']
        for i,line in enumerate(text):d.text((28,845+i*57),line,font=font(24),fill='#38414a')
        sheet.save(out/'comparaison.jpg',quality=94)
        sheet.save(COMPARE/(key+'_comparaison.jpg'),quality=94)
        shutil.copy2(out/'perspective.png',out/'apres_trois_quarts.png')
        controls=Image.new('RGB',(1600,900),'#f0f0ed');control_draw=ImageDraw.Draw(controls)
        for i,view in enumerate(current):
            x=(i%4)*400;y=(i//4)*450
            control_draw.text((x+12,y+6),view['file'].replace('.png',''),font=font(18),fill='#20252b')
            paste_fit(controls,out/view['file'],(x+3,y+30,x+397,y+445))
        controls.save(COMPARE/(key+'_vues_controle.jpg'),quality=92)
        # Compact overview retains the exact same comparison renders.
        y=row*660;draw.text((24,y+12),TITLES[row],font=font(32),fill='#20252b')
        for col,title in enumerate(['Référence','Avant — Claude','Après — Codex']):draw.text((col*800+24,y+58),title,font=font(24),fill='#38414a')
        paste_fit(overview,out/'reference.png',(12,y+100,788,y+620))
        paste_fit(overview,before/'perspective.png',(804,y+100,1596,y+620));paste_fit(overview,out/'perspective.png',(1604,y+100,2396,y+620))
        before_bounds=json.dumps(old['bounds_blender']);after_bounds=json.dumps(new['bounds_blender'])
        notes=f'''# {TITLES[row]} — refinement Codex du 11 novembre 2026

Base : `{key}/{key}_claude.glb`, sauvegardée et vérifiée par SHA-256. Les originaux de Claude restent intacts.

Écarts observés : {ISSUES[row]}

## Modifications

'''+''.join('- '+line+'\n' for line in CHANGES[row])+f'''
## Mesures et contrôle

- Triangles : {old['triangles']:,} → {triangles:,}.
- GLB : {metrics['before_bytes']:,} → {metrics['after_bytes']:,} octets ({metrics['after_bytes']/1e6:.2f} Mo).
- {metrics['primitives']} primitives exportées ; textures embarquées ≤ 2 048 px, sans extension obligatoire.
- Même origine, échelle en mètres, orientation et socle ; export glTF +Y haut. Les limites ci-dessous sont en axes Blender (Z haut) et incluent les végétaux.
- Bounds avant : `{before_bounds}`.
- Bounds après : `{after_bounds}`.
- Les différences d’enveloppe de l’hôtel et de l’immeuble courbe viennent des nouvelles palmes ; les volumes bâtis restent dans le socle existant.
- Réimport du GLB, contrôle des ouvertures par rayons, coordonnées finies, dimensions, conservation des textures et de la source : `validation.json`.
- Sept vues de contrôle après, deux vues avant. Caméras avant/après identiques vérifiées dans `render_manifest.json`.
- La comparaison montre les vrais GLB réimportés. Les images de référence ne sont pas des rendus du modèle.

## Limites

Dimensions interprétées depuis la planche. Les faces cachées et les détails de construction restent une interprétation. Pas d’intérieur habitable complet. Aucun nouveau placement dans la ville, ni lancement du jeu/Godot pour cette passe. Pas de LOD ajouté : les palmes détaillées augmentent le coût géométrique ; le poids GLB ne mesure pas les FPS. Les perforations de l’immeuble courbe restent une découpe alpha (MASK), sans épaisseur d’alésage.

Premières passes et corrections conservées dans `comparaisons/trois_batiments_refinement_20261111/iterations/`. Corrections après inspection : conservation des textures embarquées de l’hôtel, alignement des six fenêtres GO DEEP., raccord et lissage du pied de la lame.

Pipeline reproductible : `tools/touche_claude/trois_planches_refinement_20261111/README.md`.
'''
        (out/'NOTES.md').write_text(notes,encoding='utf8')
    overview.save(COMPARE/'planche_finale.jpg',quality=94)
    total={k:sum(m[k] for m in summary) for k in ['before_bytes','after_bytes','before_triangles','after_triangles']}
    (COMPARE/'rapport.json').write_text(json.dumps({'models':summary,'total':total},indent=2,ensure_ascii=False))
    readme='# Trois bâtiments — refinement des versions Claude\n\n[Planche avant/après](planche_finale.jpg). Les trois sources Claude sont conservées ; modèles affinés dans les dossiers `_refine`.\n\n| Modèle | Triangles avant → après | GLB avant → après | Fichiers |\n|---|---:|---:|---|\n'
    for m in summary:
        key=m['key'];path=f'../../assets/models_touche_claude/{key}_refine/'
        readme+=f"| {m['title']} | {m['before_triangles']:,} → {m['after_triangles']:,} | {m['before_bytes']/1e6:.2f} → {m['after_bytes']/1e6:.2f} Mo | [GLB]({path}{key}_refine.glb), [Blend]({path}{key}_refine.blend), [notes]({path}NOTES.md), [comparaison]({key}_comparaison.jpg) |\n"
    readme+=f"\nAu total : {total['before_bytes']/1e6:.2f} → {total['after_bytes']/1e6:.2f} Mo de GLB, {total['before_triangles']:,} → {total['after_triangles']:,} triangles. Les nouvelles palmes portent l’essentiel du coût géométrique. Aucun FPS mesuré pour cette passe. Pas de LOD ni de placement ajouté.\n\nSept vues de contrôle après et deux avant par modèle. Les mêmes caméras et le même éclairage servent à l’avant et à l’après. Les GLB sont réimportés ; les ouvertures, les textures, les dimensions, les UV, les compteurs et les empreintes des sources sont vérifiés. Les perforations exportées correspondent pixel par pixel à la nouvelle texture RGBA. Rapport : [rapport.json](rapport.json).\n\nLes premières passes et leurs corrections sont dans `iterations/`. [Scripts reproductibles](../../tools/touche_claude/trois_planches_refinement_20261111/README.md).\n"
    (COMPARE/'README.md').write_text(readme,encoding='utf8')
    print(json.dumps(total,indent=2))

if __name__=='__main__':finish()
