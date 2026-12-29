"""Aster 0.12 | lens color and variable-width foreground ink."""
from pathlib import Path
import sys,unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import materials as m
import AsterEye
A,M,p=m.A,m.M,m.prop
D='/Game/Ink09'
def enum(cls,key):
    names=[n for n in dir(cls) if n.replace('_','').upper()==key.replace('_','').upper()]
    assert names,(key,dir(cls))
    return getattr(cls,names[0])

def post():
    m.mat=m.asset('M_Ink',u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,material_domain=u.MaterialDomain.MD_POST_PROCESS,
        blendable_location=enum(u.BlendableLocation,'BL_SCENE_COLOR_BEFORE_DOF'),blendable_priority=7)
    args=dict(SunDir=m.node('SkyAtmosphereLightDirection',-2800,415))
    for i,(name,channel) in enumerate([('InputScene','PPI_POST_PROCESS_INPUT0'),('DepthPort','PPI_SCENE_DEPTH'),('NormalPort','PPI_WORLD_NORMAL'),('ClothPort','PPI_SUBSURFACE_COLOR')]):
        args[name]=m.node('SceneTexture',-2350,-920+i*277,scene_texture_id=enum(u.SceneTextureId,channel),filtered=False)
    for i,(name,v) in enumerate(dict(LinePixels=2.86,Interior=.81,LightTaper=.82,LineOpacity=.965,AlbedoMix=.267).items()):
        args[name]=m.scalar(name,v,-1780,-870+i*188)
    for i,(name,v) in enumerate(dict(SkinInk=(.155,.027,.029),HairInk=(.100,.007,.041),SteelInk=(.018,.024,.055),
       FabricInk=(.122,.054,.061),AmberInk=(.139,.034,.009),ScaleInk=(.083,.006,.031)).items()):
        args[name]=m.vec(name,v,-1390,-911+i*216)
    for i,(key,v) in enumerate(dict(WorldGrade=1.,ArtistGrade=1.,AirColor=1.,Diffusion=.29,SolarVeil=1.,EyeBalance=1.,EyeGlint=1.,ChromaStrength=1.,AirPigment=1.,ColorBody=1.,HoneyRim=1.).items()):
        args[key]=m.scalar(key,v,-935,632+176*i)
    src=(here/'Coast'/'HarbourInk.ush').read_text(encoding='utf-8')
    knot='BRANCH if(!tagged || mode==1u) return scene;'
    assert src.count(knot)==1
    src=src.replace(knot,(here/'Coast'/'Afterlight.ush').read_text(encoding='utf-8')+'\n'+AsterEye.resolve()+'\n'+knot)
    lift='grade=lerp(rgb,grade,ArtistGrade);'
    assert src.count(lift)==1
    src=src.replace(lift,(here/'Chroma'/'Polish.ush').read_text(encoding='utf8')+'\n        '+lift)
    out=m.hlsl('Afterlight | HDR color and foreground ink',src,args,-665,-496)
    m.out(out,'EMISSIVE_COLOR')
    parent=m.finish()
    inst=m.asset('MI_Ink',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew,D)
    M.set_material_instance_parent(inst,parent)
    M.update_material_instance(inst)
    A.save_loaded_asset(inst,False)
    u.log('ASTER_INK_POST '+str(parent))
    return inst
