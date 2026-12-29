import unreal as u
from pathlib import Path
import json
f=Path(__file__).resolve().parent/'probe.json'
names=['MaterialExpressionSkyAtmosphereLightDirection','MaterialExpressionTransform','MaterialVectorCoordTransformSource','MaterialVectorCoordTransform','MaterialExpressionCustom','MaterialExpressionTextureObject','MaterialExpressionTextureObjectParameter','MaterialExpressionScalarParameter','MaterialExpressionVectorParameter','MaterialExpressionTextureSampleParameter2D','MaterialExpressionVertexNormalWS','CustomInput','CustomMaterialOutputType','MaterialProperty','MaterialShadingModel','TextureCompressionSettings','MaterialSamplerType','FbxImportUI','FbxSkeletalMeshImportData','SkeletalMeshComponent','MaterialEditingLibrary','AutomationLibrary','EditorLevelLibrary','LevelEditorSubsystem','SystemLibrary','PostProcessSettings','CameraActor','DirectionalLightComponent','SceneCaptureComponent2D','EditorAssetLibrary','RenderingLibrary','AssetTools','FbxImportUI','FbxFactory','EditorActorSubsystem','FbxNormalImportMethod','PythonScriptLibrary']
report={n:dir(getattr(u,n,None)) for n in names}
for v in ['r.DynamicGlobalIlluminationMethod','r.ReflectionMethod','r.Substrate','r.Shadow.Virtual.Enable','r.RayTracing','r.GenerateMeshDistanceFields','r.ForwardShading','Interchange.FeatureFlags.Import.FBX']:
    report[v]=u.SystemLibrary.get_console_variable_int_value(v)
report['Engine']=u.Paths.engine_dir()
f.write_text(json.dumps(report,indent=1))
u.log('ASTER_PROBE_OK')
