"""Assemble Silk's HDR node, including the metered ambient response and ink taps."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
PARAMS=dict(HoneyScatter=1.,ReflectedHue=1.,NightComplexion=1.,NightSilk=1.,
            NightFabric=1.,NightDensity=1.,BackRim=1.)

def compose(original):
    anchor='    float y13=dot(q13,weights);'
    lift='grade=lerp(rgb,grade,ArtistGrade);'
    assert original.count(anchor)==original.count(lift)==1
    honey=(ROOT/'Silk/Honey.ush').read_text('utf8')
    night=(ROOT/'Nocturne.ush').read_text('utf8')
    src=original.replace(anchor,honey+'\n'+anchor).replace(lift,night+'\n'+lift)
    # Backlight sits between grading and ink. The lit contour carries a lighter line.
    width='float width=saturate((data.a-160.)/31.);'
    cover='float coverage=1.-pow(saturate(1.-gain),1.38);'
    assert src.count(width)==src.count(cover)==1
    src=src.replace(width,(ROOT/'Silk/Backlight.ush').read_text('utf8')+'\n'+width)
    src=src.replace(cover,'gain*=1.-.42*litPlane;\n'+cover)
    # Decode all direct GBuffer reads, including neighbour taps in Eye, Honey and Ink.
    def decode(match):
        var=match.group(1)
        lead='float actorMeter=-1.;\n' if var=='data' else ''
        value='actorMeter=('+var+'.r-1.-40.*bucket)/39.;' if var=='data' else ''
        return lead+match.group(0)+f"""
        if((flags&((1u<<19)|128u))==(1u<<19) && {var}.a>=160. && {var}.a<=191. && {var}.r>=1. && {var}.r<=160.)
        {{
            float bucket=floor(({var}.r-1.)/40.);
            {value}
            {var}.r=bucket==0.?185.:(bucket==1.?209.:(bucket==2.?197.:226.));
        }}
        """
    src,count=re.subn(r'float4 (\w+)=round\(saturate\(SceneTexturesStruct\.GBufferDTexture\.Load\([^\n;]*;',decode,src)
    assert count==6,count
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
        value=m.scalar(name,default,-2290,2650+i*158)
        M.add_custom_input(hdr,name)
        m.wire(value,hdr,name)
    hdr.set_editor_property('code',body)
    M.recompile_material(post)
    assert A.save_loaded_asset(post,False)
    child=A.load_asset('/Game/Silk/MI_SilkInk')
    assert child and child.get_editor_property('parent')==post
    M.update_material_instance(child)
    for key in PARAMS:
        assert abs(M.get_material_instance_scalar_parameter_value(child,key)-1.)<.0002,key
    assert A.save_loaded_asset(child,False)
    import SilkDefaults
    SilkDefaults.install()
    u.log('NOCTURNE HDR READY '+post.get_name())

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(ROOT))
    install()
