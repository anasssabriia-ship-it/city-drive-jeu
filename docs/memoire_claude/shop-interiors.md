---
name: shop-interiors
description: 2026-11-02 user's storefront interior pack saved for reuse; shop atlas for window "room depth" effect; McDo windows via metalness mask
metadata:
  type: reference
---

User asked to keep the « [FREE] Simple Storefront Interior Pack » (99.Miles, CC BY 4.0, credited in index.html) for now and later: game/assets/interiors/storefront_pack.glb (19 open-fronted boxes, emissive baked pictures; Blender coords: x along, y from open front -0.21 to back, z up).
tools/build_shop_interiors.py renders every box head-on (camera as far as the box is deep = back wall half size) → assets/interiors/shops/<a..s>.jpg + 4x2 assets/interiors/shops_atlas.jpg (ATLAS env picks; clean ones: c d f g j l whole, a e cropped; default l,e,a,c / d,f,g,j). Box dims in shops.json are partly wrong (h,i,k,m,n,o,p,q,r,s show bands) — fix before using those.
Use: src/surfaceFx.js interiorGlass(m, atlas, {mask:'metal'}) = panes where the metalness map is metal; src/landmarkLook.js shopWindows(root) uses shops_atlas; landmark def flag shopWindows: true (city.js); Godot models listed in main.js GODOT_SHOP_WINDOWS (McDonald's). Verified on the Ain Diab McDo (opts room [4.5,5.6,5.0] one tall row, light 1.8: the default 3x3.5 floors looked like stacked small rooms with striped blinds, user 'on ne voit rien'); Anfa Place McDo not visually checked (capture area didn't load).
