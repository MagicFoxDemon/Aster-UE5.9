"""Compile the opt-in variant from the current serialized Aster nodes.
Rebuild Bloom after modifying the original surfaces or the Silk chain.
Anchors intentionally fail on upstream drift instead of emitting partial shaders."""
from pathlib import Path
here=Path(__file__).resolve().parent
def read(name):
    return (here/(name+'.ush')).read_text('utf-8').strip()
def change(body,anchor,value):
    if body.count(anchor)!=1:
        raise ValueError('Bloom expected exactly one '+anchor)
    return body.replace(anchor,value)
def jaw(body):
    a='float joint=max(formDepth,saturate(coverage));'
    return change(body,a,a+'\n'+read('BloomJaw'))
def ramp(body):
    return change(body,'lerp(.085,Softness,neck)','lerp(.085,Softness+(BandMap-128./255.)*SoftnessMap,neck)')
def post(body):
    a='bool skin=(id==209.||id==210.);'
    key=a+'''
// Use the same upper-neck transition as DiffuseIndirectComposite.usf.
float bloomBody=skin?saturate(floor((data.g-32.)/16.)*.20):0.;
float bloomNeck=skin?(1.-bloomBody):0.;'''
    body=change(body,a,key)
    # Reconcile the two receivers in the existing scene-linear portrait pass.
    transitions=[
      ('skin?.74:0.','skin?lerp(1.,.74,bloomBody):0.'),
      ('face?1.20:.69','face?1.20:lerp(.69,1.20,bloomNeck)'),
      ('skin?1.038:','skin?lerp(1.082,1.038,bloomBody):'),
      ('face?.225:.81','face?.225:lerp(.81,.225,bloomNeck)'),
      ('face?.156:.095','lerp(.156,.095,bloomBody)'),
      ('face?.73:.93','lerp(.73,.93,bloomBody)'),
      ('float pass=tagged?(skin?.085:', 'float pass=tagged?(skin?.085*bloomBody:'),
      ('skin?.134:', 'skin?lerp(.023,.134,bloomBody):'),
      ('face?.19:.275','lerp(.19,.275,bloomBody)'),
      ('face?.88:.812','lerp(.88,.812,bloomBody)'),
      ('skin?.58:.21','lerp(.21,.58,bloomBody)'),
      ('face?.042:.023','lerp(.042,.023,bloomBody)'),
      ('face?.564:.336','lerp(.564,.365,bloomBody)'),
      ('face?.058:.109','lerp(.058,.105,bloomBody)'),
      ('face?.818:.805','lerp(.818,.805,bloomBody)'),
      ('face?1.:.21','lerp(1.,.36,bloomBody)'),
      ('face?.39:skin?.47:.54','(face||skin)?lerp(.39,.465,bloomBody):.54'),
      ('face?.039:.19','lerp(.039,.128,bloomBody)'),
      ('face?1.:.935','lerp(1.,.960,bloomBody)'),
      ('face?1.:.81','lerp(1.,.85,bloomBody)'),
      ('face?1.:.45','lerp(1.,.53,bloomBody)'),
      ('face?saturate((paintK.r-paintK.g)*1.68):0.','(1.-bloomBody)*saturate((paintK.r-paintK.g)*1.68)'),
      ('skin?RimSkin:', 'skin?RimSkin*bloomBody:'),
      ('if(skin)coreK=min(coreK,smoothstep(.012,.105,relativeK));',read('BloomLamp')),
      ('if(face)\n        {\n            float tint15=', 'if(face || bloomNeck>0.)\n        {\n            float tint15=(1.-bloomBody)*'),
      ('cyanK*float3(.00,.060,.079)*coreK;', 'cyanK*float3(.00,.060,.079)*coreK*(1.-bloomBody);'),
      ('q13+=beam13*float3(.432,.429,.409)*ev13;',
       'q13+=beam13*float3(.432,.429,.409)*ev13*(1.-BloomRolloff*lerp(.22,.85,bloomBody));'),
      ('saturate(sunWash13*1.31)*(1.-.5*lit13)', 'saturate(sunWash13*1.31)*(1.-.5*lit13)*(1.-.76*BloomRolloff*bloomBody)'),
      ('q13+=glimmer13*float3(.28,.245,.064);','q13+=glimmer13*float3(.28,.245,.064)*(1.-.74*BloomRolloff*bloomBody);'),
    ]
    for before,after in transitions:
        body=change(body,before,after)
    a='grade=lerp(grade,max(q13,0.xxx),saturate(ChromaStrength)*visibility13);'
    body=change(body,a,read('BloomDay')+'\n    '+a)
    a='finishK=lerp(shadeK,scene,directK);'
    return change(body,a,read('BloomGloss')+'\n        '+a)
