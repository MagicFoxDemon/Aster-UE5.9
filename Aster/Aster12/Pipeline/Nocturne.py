"""Assemble Silk's HDR node, including the metered ambient response and ink taps."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
PARAMS=dict(HoneyScatter=1.,ReflectedHue=1.,NightComplexion=1.,NightSilk=1.,
            NightFabric=1.,NightDensity=1.,BackRim=1.,RimSunResponse=1.,
            RimHair=.96,RimSkin=.21,RimHorn=.36,RimWing=.28,RimTail=.24,
            TintHair=(1.,.595,.555),TintSkin=(1.,.83,.7),TintHorn=(1.,.455,.135),
            TintWing=(1.,.405,.255),TintTail=(1.,.495,.234),
            SunAccess=0.,PartAccess=(0.,0.,0.),LanternStrength=1.,
            LocalShare=0.,KeyLux=0.,FillLux=0.,KeyRGB=(1.,1.,1.),
            FillRGB=(1.,1.,1.),FormAxis=(1.,0.,0.),FillAxis=(0.,0.,0.),
            AzureMasks=(0.,0.,0.),NeonArc=1.,NeonVeil=1.,MoonVeil=1.,AzureSeam=1.,
            CrowdBank='/Game/Hair04/HairFlow',CrowdSlots=0.,CrowdDebug=0.)

def make_control(m,name,default,x,y):
    if name=='CrowdBank':
        import unreal as u
        return m.node('TextureObjectParameter',x,y,parameter_name=name,texture=m.A.load_asset(default),
                      sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    if name in ('CrowdSlots','CrowdDebug'):
        group='Runtime | Crowd'
    elif name in ('NeonArc','NeonVeil','MoonVeil','AzureSeam'):
        group='Lantern | Night portrait'
    elif name in ('AzureMasks','LocalShare','KeyLux','FillLux','FormAxis','FillAxis','KeyRGB','FillRGB'):
        group='Runtime | Local key'
    elif name=='LanternStrength':
        group='Lantern | Local colour'
    elif name in ('SunAccess','PartAccess'):
        group='Runtime | Sun visibility'
    elif name=='BackRim' or name.startswith(('Rim','Tint')):
        group='Silk | Backlight'
    else:
        return m.scalar(name,default,x,y)
    if isinstance(default,tuple):
        return m.vec(name,default,x,y,group=group)
    ceiling=1. if name in ('SunAccess','RimSunResponse','NeonArc','NeonVeil','MoonVeil','AzureSeam') else 2.
    return m.scalar(name,default,x,y,group=group,slider_min=0.,slider_max=ceiling)

def verify(M,instance):
    for name,default in PARAMS.items():
        if name=='CrowdBank':
            tex=M.get_material_instance_texture_parameter_value(instance,name)
            assert tex and tex.get_name()=='HairFlow',name
        elif isinstance(default,tuple):
            v=M.get_material_instance_vector_parameter_value(instance,name)
            assert max(abs(a-b) for a,b in zip((v.r,v.g,v.b),default))<.0002,name
        else:
            assert abs(M.get_material_instance_scalar_parameter_value(instance,name)-default)<.0002,name

def compose(original):
    anchor='    float y13=dot(q13,weights);'
    lift='grade=lerp(rgb,grade,ArtistGrade);'
    assert original.count(anchor)==original.count(lift)==1
    honey=(ROOT/'Silk/Honey.ush').read_text('utf8')
    night=(ROOT/'Nocturne.ush').read_text('utf8')
    src=original.replace(anchor,honey+'\n'+anchor).replace(lift,night+'\n'+lift)
    # Backlight sits between grading and ink. The lit contour carries a lighter line.
    width='BRANCH if(!tagged || mode==1u) return scene;'
    cover='float coverage=1.-pow(saturate(1.-gain),1.38);'
    assert src.count(width)==src.count(cover)==1
    src=src.replace(width,'BRANCH if(!tagged)return scene;\n'+(ROOT/'Silk/Backlight.ush').read_text('utf8')+'\nBRANCH if(mode==1u)return scene;')
    src=src.replace(cover,'gain*=1.-.42*litPlane;\n'+cover)
    assert src.count('float litPlane=0.;')==1
    src=src.replace('float litPlane=0.;',(ROOT/'Lantern.ush').read_text('utf8')+'\nfloat litPlane=0.;')
    # Bind one shared bank to the existing post node. Preserve the single-receiver path.
    selector=(ROOT/'CrowdSelect.ush').read_text('utf8')
    src=src.replace('BRANCH if(!tagged)return scene;',selector)
    # Decode all direct GBuffer reads, including neighbour taps in Eye, Honey and Ink.
    def decode(match):
        var=match.group(1)
        lead='float actorMeter=-1.;\n' if var=='data' else ''
        value='actorMeter=('+var+'.r-1.-40.*bucket)/39.;' if var=='data' else ''
        xy=re.search(r'Load\(int3\((\w+),0\)',match.group(0))[1]
        if var=='data':
            body=(ROOT.parent/'Aster/Shaders/Private/CrowdOwner.ush').read_text('utf8')
            lead+='struct FOwnerDecode {\n'+body+'};\nFOwnerDecode decoder;\n'
        return lead+match.group(0)+f"""
        uint owner_{var}=0u;
        BRANCH if((flags&(1u<<31))!=0u && {var}.a>=64. && {var}.a<=127.)
        {{
            float4 model_{var}=SceneTexturesStruct.GBufferBTexture.Load(int3({xy},0));
            if((uint(model_{var}.a*255.+.5)&15u)==SHADINGMODELID_CLOTH)
            {{
                owner_{var}=decoder.AsterReadOwner(SceneTexturesStruct.GBufferATexture.Load(int3({xy},0)).xyz,model_{var}.rgb);
                if(owner_{var}>0u && owner_{var}<=(uint)CrowdSlots) {var}.a+=96.;
                else owner_{var}=0u;
            }}
        }}
        if((flags&(1u<<18))!=0u && {var}.a>=192. && {var}.a<=223.) {var}.a-=32.;
        if((flags&((1u<<19)|128u))==(1u<<19) && {var}.a>=160. && {var}.a<=191. && {var}.r>=1. && {var}.r<=160.)
        {{
            float bucket=floor(({var}.r-1.)/40.);
            {value}
            {var}.r=bucket==0.?185.:(bucket==1.?209.:(bucket==2.?197.:226.));
        }}
        """
    src,count=re.subn(r'float4 (\w+)=round\(saturate\(SceneTexturesStruct\.GBufferDTexture\.Load\([^\n;]*;',decode,src)
    assert count==6,count
    # Prevent a visible neighbour from supplying another actor's face tone or hair highlights.
    for var in ('other','adj13','t'):
        needle='('+var+'.r=='
        assert needle in src,needle
        src=src.replace(needle,'(owner_'+var+'==owner_data && '+var+'.r==')
    src=src.replace('bool tagged15=mass.a','bool tagged15=owner_mass==owner_data && mass.a')
    src=src.replace('bool sameSkin=(face||skin)&&otherSkin;', 'bool sameSkin=owner_b==owner_data && (face||skin)&&otherSkin;')
    src=src.replace('bool join=other && !sameSkin && (id!=b.r','bool join=other && !sameSkin && (owner_b!=owner_data || id!=b.r')
    return src

def install():
    import unreal as u
    import materials as m
    A,M=m.A,m.M
    original=A.load_asset('/Game/Ink09/M_Ink')
    post=A.load_asset('/Game/Silk/M_SilkInk')
    assert original and post
    node=lambda mat:M.get_material_property_input_node(mat,u.MaterialProperty.MP_EMISSIVE_COLOR)
    hdr=node(post)
    body=compose(node(original).get_editor_property('code'))
    m.mat=post
    pins={str(v.get_editor_property('input_name')) for v in hdr.get_editor_property('inputs')}
    for i,(name,default) in enumerate(PARAMS.items()):
        if name in pins:continue
        value=make_control(m,name,default,-2290,2650+i*215)
        M.add_custom_input(hdr,name)
        m.wire(value,hdr,name)
    hdr.set_editor_property('code',body)
    M.recompile_material(post)
    assert A.save_loaded_asset(post,False)
    child=A.load_asset('/Game/Silk/MI_SilkInk')
    assert child and child.get_editor_property('parent')==post
    M.update_material_instance(child)
    verify(M,child)
    assert A.save_loaded_asset(child,False)
    import SilkDefaults
    SilkDefaults.install()
    u.log('NOCTURNE HDR READY '+post.get_name())

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(ROOT))
    install()
