import unreal

ok = unreal.CasaNiagaraBuilder.creer_effets_niagara()
if ok:
    unreal.log("ASSETS_P3_OK: NS_Casa_Feuilles + 7 systemes Niagara Casa generes")
else:
    unreal.log_error("ASSETS_P3_FAIL")
