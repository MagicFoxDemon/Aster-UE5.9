"""Aster 0.8 | Tail materials. Rebind only three slots on Laseta_A."""
import sys,json,unreal as u
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import materials as m
A=m.A
M=m.M
p=m.prop
node=m.node
wire=m.wire
out=m.out
val=m.scalar
D='/Game/Tail08'
m.matdir=D
def new(name):
    m.mat=m.asset(name,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,used_with_skeletal_mesh=True,used_with_morph_targets=True)
def swizzle(expr,alpha,x,y):
    sw=node('ComponentMask',x,y,r=not alpha,g=not alpha,b=not alpha,a=alpha)
    wire(expr,sw)
    return sw
def sample(name,tex,x,y,st=u.MaterialSamplerType.SAMPLERTYPE_COLOR,obj=False):
    return node('TextureObjectParameter' if obj else 'TextureSampleParameter2D',x,y,texture=tex,parameter_name=name,sampler_type=st)
def flag(name,n,x,y):
    return val(name,0,x,y,use_custom_primitive_data=True,primitive_data_index=n)
def base_params(rough,spec,metal=0):
    for i,(key,f) in enumerate([('Metallic',metal),('Specular',spec),('Roughness',rough)]):
        out(val(key,f,-310,-760+i*155),key.upper())
    assert u.AsterTools.wire_zero(m.mat,node('Constant',-250,540,r=0.))
lin=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
gray=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
def read_tex(name,mono=False):
    key=D+'/'+name
    if not A.does_asset_exist(key):
        fp=base/'TailMaps'/('Scales' if name=='ScaleField' else 'Geometry')/(name+'.png')
        assert fp.is_file(),fp
        task=p(u.AssetImportTask(),filename=str(fp),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    t=A.load_asset(key)
    assert t,key
    p(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE if mono else u.TextureCompressionSettings.TC_BC7,
        address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
        mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,never_stream=True,compression_no_alpha=mono)
    A.save_loaded_asset(t,False)
    return t

def build(part,name):
    scale=part=='Scales'
    gold=part=='Gold'
    new('M_'+name)
    p(m.mat,blend_mode=u.BlendMode.BLEND_OPAQUE)
    label='ScaleField' if scale else part+'Field'
    field=sample('SurfaceField',read_tex(label),-3430,-415,lin)
    mask=node('ComponentMask',-2930,-274,r=False,g=False,b=False,a=True)
    wire(field,mask,'','RGBA')
    atlas=sample('Paint',m.txt('LD_'+part),-3150,-1090)
    uv=node('TextureCoordinate',-3440,-750)
    switch=flag('TailReview',8,-3450,243)
    ao=sample('SelfAO',read_tex('ScalesAO',True),-3430,490,gray) if scale else field
    cavity=m.hlsl('Local cavity | suppress duplicate shade',"""
return SwitchAO>3.5 || Mode==4. ? 0. : saturate((1.-Map.r)*Amount);""",
        dict(Map=ao,Amount=val('CavityGain',1.04,-3040,977),Mode=switch,SwitchAO=flag('CompareAO',5,-3430,1004)),-2410,660,1)
    bypass=flag('OverrideOff',24,-1610,1420)
    if scale:
        ctrl=m.hlsl('Plate mask | close seams and mip-safe relief',"""
float span=max(fwidth(UV0.x)*4096.,fwidth(UV0.y)*1024.);
float gain=Mode==2.?0.:(1.-smoothstep(6.,24.,span));
float border=(355.-8.*sin(3.141593*saturate((UV0.x-.042698)/.940291)))/1024.;
float belly=span>12.?(abs(UV0.y-.5)<.5-border?1.:0.):smoothstep(.412,.588,Mask);
float seam=saturate((min(Mask,1.-Mask)*255.-1.)/101.);
return float4(belly,seam*(1.-smoothstep(4.,19.,span)),(Field.b-.5)*gain,gain);
""",dict(UV0=uv,Mask=mask,Field=field,Mode=switch),-2460,-593,4)
        normal=m.hlsl('Crowned scale | skinned tangent frame',"""
float2 slope=(Field.rg*2.-1.)*Control.w*lerp(Relief,PlateRelief,Control.x);
return normalize(float3(slope,sqrt(max(1.-dot(slope,slope),.01))));""",
            dict(Field=field,Control=ctrl,Relief=val('ScaleRelief',1.59,-1620,1101),PlateRelief=val('PlateRelief',1.17,-1900,1130)),-640,700)
        out(normal,'NORMAL')
        pack=m.hlsl('Vermilion lacquer | satin belly segments',"""
float belly=Control.x;
float seam=Control.y;
float variation=Control.z*Scatter;
float3 c=Atlas.rgb;
// Compress the painted longitudinal streak so the moving highlight leads.
float streak=smoothstep(.058,.265,c.g)*(1.-seam);
float3 ruby=c*float3(.982,.793,1.047)*(1.-float3(.233,.537,.279)*streak);
ruby=lerp(ruby,float3(.59,.016,.102),.19+.277*smoothstep(.16,.46,c.g));
ruby*=1.+variation*float3(.22,.273,.102);
float3 cream=lerp(c,float3(.98,.527,.215),.182)*float3(.98,.964,.995);
float3 paint=lerp(ruby,cream,belly);
paint*=1.-float3(.088,.172,.136)*seam;
float gloss=lerp(.405+.196*variation,.625+.052*variation,belly)+.075*seam;
return float4(saturate(paint),clamp(gloss,.245,.74));""",
             dict(Atlas=atlas,Control=ctrl,Scatter=val('FlakeVariation',1.13,-2270,20)),-1580,-839,4)
        tag=m.hlsl('Lacquer or ivory | one visibility lookup',"""
float3 t=float3(244.,Control.x>.5?22.:11.,255.*(1.-Cavity))/255.;
return Skip>.5?0.xxx:t*t;""",dict(Control=ctrl,Skip=bypass,Cavity=cavity),-711,225)
        metal=val('Metallic',.017,-750,-1020)
        spec=val('Specular',.39,-779,-794)
    else:
        # IDs for the gold atlas are protected at distance by the island bounds.
        kind=m.hlsl('Blade, seat, ruby, or collar',"""
float id=clamp(round(Mask*255./64.),1.,4.);
float2 q=UV0*1024.;
float safe=q.x<625.?1.:(q.x>=922.?4.:((q.y<244.||(q.y>=512.&&q.y<756.))?2.:3.));
return safe==id?id:safe;""" if gold else 'return clamp(round(Mask*255./64.),1.,1.);',dict(Mask=mask,UV0=uv),-2410,-470,1)
        pack=m.hlsl('Glazed keratin | brass fittings and garnet inset',"""
float3 c=Atlas.rgb;
float path=Field.b;
float mm=Field.g*32.;
float warm=smoothstep(.13,.83,path);
float3 syrup=lerp(float3(.523,.063,.019),float3(.979,.525,.116),warm);
float3 paint=lerp(c*float3(.92,.721,.532),syrup,MixPigment);
// Swept calligraphic edge on the actual contour. Thin parts have smaller chords.
float sweep=(1.-smoothstep(1.3,6.5,mm))*smoothstep(.025,.25,path);
paint=lerp(paint,float3(1.,.724,.291),sweep*.56);
float flank=smoothstep(.15,.46,path)*(1.-smoothstep(.60,.98,path));
paint*=1.-float3(.07,.214,.128)*flank*smoothstep(5.,22.,mm);
float r=.387-.108*warm+.043*smoothstep(9.,23.,mm);
if(Kind==3.)
{
    paint=lerp(c*float3(.85,.265,.35),float3(.414,.006,.042),.68);
    paint*=lerp(float3(1.18,.98,.93),float3(.422,.208,.609),smoothstep(.35,.92,path));
    paint+=float3(.231,.024,.006)*(1.-smoothstep(.06,.24,abs(path-.232)));
    r=.183;
}
else if(Kind!=1.)
{
    paint=lerp(c,float3(.915,.377,.071),.18);
    r=Kind==4.?.315:.253;
}
return float4(saturate(paint),r);""",dict(Atlas=atlas,Field=field,Kind=kind,MixPigment=val('KeratinTint',.49 if gold else .395,-2300,13)),-1590,-756,4)
        code="""
float mm=Field.g*32.;
float tap=smoothstep(EdgeStart,.875,Field.b)*(1.-smoothstep(2.,MaxDepth,mm));
float thru=Mode==3.?0.:saturate(tap*TipGain)*(1.-Cavity);
float3 tag=float3(SIGNATURE,90.+min(70.,round(1.5*(1.27*mm+1.75))),255.*thru);
if(Kind!=1.)tag=float3(244.,Kind==2.?33.:(Kind==3.?44.:55.),255.*(1.-Cavity));
tag/=255.;
return Skip>.5?0.xxx:tag*tag;""".replace('SIGNATURE','246.' if gold else '245.')
        tag=m.hlsl('Solid fittings | keratin optical path',code,dict(Mode=switch,Field=field,Kind=kind,Skip=bypass,Cavity=cavity,
          EdgeStart=val('EdgeStart',.236 if gold else .26,-2050,1230),MaxDepth=val('MaxDepth',25. if gold else 16.,-2050,1420),
          TipGain=val('TipGain',1.48 if gold else 1.07,-2050,1620)),-620,210)
        metal=m.hlsl('Gold only','return Kind==2.||Kind==4.?Brass:.012;',dict(Kind=kind,Brass=val('Brass',.69,-1490,-1200)),-694,-1000,1)
        spec=m.hlsl('Optical polish','return Kind==3.?.56:.382;',dict(Kind=kind),-710,-784,1)
    color=swizzle(pack,False,-1020,-626)
    out(color,'BASE_COLOR')
    out(swizzle(pack,True,-970,-380),'ROUGHNESS')
    out(metal,'METALLIC')
    out(spec,'SPECULAR')
    out(tag,'SUBSURFACE_COLOR')
    out(m.hlsl('Indirect AO','return 1.-Cavity*.535;',dict(Cavity=cavity),-661,967,1),'AMBIENT_OCCLUSION')
    out(m.hlsl('Art fill','return Base*Fill;',dict(Base=color,Fill=val('ArtFill',.06 if scale else .049,-1430,-234)),-685,-212),'EMISSIVE_COLOR')
    assert u.AsterTools.wire_zero(m.mat,node('Constant',-310,517,r=0.))
    return m.instance(name,m.finish(),{},folder=D)
mats={'LD_'+part:build(part,name) for part,name in [('Scales','LacquerScale'),('Ridge','HoneyRidge'),('Gold','GildedBlade')]}
mesh=A.load_asset('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
changed=[]
for i,slot in enumerate(slots):
    name=str(slot.get_editor_property('material_slot_name'))
    if name in mats:
        slot.set_editor_property('material_interface',mats[name])
        slots[i]=slot
        changed.append(name)
assert sorted(changed)==sorted(mats),changed
mesh.set_editor_property('materials',slots)
assert A.save_loaded_asset(mesh,False)
u.log('ASTER_TAIL_READY '+str(changed))
