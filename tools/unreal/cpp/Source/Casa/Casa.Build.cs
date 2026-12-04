using System.IO;
using UnrealBuildTool;

public class Casa : ModuleRules
{
	public Casa(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        if (Target.bBuildEditor)
        {
            PrivateDependencyModuleNames.AddRange(new string[] { "AssetRegistry", "UnrealEd", "NiagaraCore", "NiagaraShader", "ClothingSystemEditor", "ClothingSystemEditorInterface", "ClothingSystemRuntimeCommon", "ClothingSystemRuntimeInterface", "SkeletalMeshEditor", "ChaosCloth" });   // (2026-11-30) tissu du t-shirt (UCasaOutilsTissu)
            PrivateIncludePaths.AddRange(new string[] {
                Path.Combine(EngineDirectory, "Plugins/FX/Niagara/Source/Niagara/Internal"),
                Path.Combine(EngineDirectory, "Plugins/FX/Niagara/Source/NiagaraShader/Internal")
            });
        }
		foreach (string Fichier in new string[] { "instances.bin", "routes.bin", "sol.bin", "lumiere.ini", "tram.json", "projection_osm.json", "projection_villas_osm.json", "villas_cotieres_implantation.json", "rue.ini", "rue_facades.bin", "nuit.ini" })
			RuntimeDependencies.Add("$(ProjectDir)/Donnees/" + Fichier, StagedFileType.NonUFS);
        RuntimeDependencies.Add("$(ProjectDir)/Donnees/audio/banks.json", StagedFileType.NonUFS);
        PrivateDependencyModuleNames.Add("NonRealtimeAudioRenderer");
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "ChaosVehicles", "PhysicsCore", "EnhancedInput", "AnimGraphRuntime", "AnimationCore", "IKRig", "Niagara", "Json", "AudioMixer", "HairStrandsCore", "AIModule", "NavigationSystem", "RenderCore", "RHI" });
	}
}
