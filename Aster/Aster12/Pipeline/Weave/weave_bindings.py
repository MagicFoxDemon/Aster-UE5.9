"""Verify each UE render actually used its expected outfit and one shared lighting stack."""
import json
from pathlib import Path
import re
import sys

def require(test, error):
    if not test:
        raise RuntimeError(error)

def check(logs, out):
    summary = {}
    for version in ('base', 'current'):
        live = version == 'current'
        family = 'Weave' if live else 'Balance'
        for dark in (False, True):
            take = version + ('-ink' if dark else '')
            source = (logs / ('weave-' + take + '.log')).read_text('utf-8-sig', errors='replace')
            require(not any(e in source for e in ('MOTION_FAILED', 'BLOOM_FAILED', 'Failed to compile Material',
                    'LogShaderCompilers: Error', 'Fatal error:')), take + ' engine error')
            scenes = ['Ink'] if dark else ['Noon','Canopy','Sunset','Warm','Neon']
            require('MOTION_DONE' in source and 'MOTION_READY bones=80' in source and
                    re.findall(r'MOTION_SAVED (\w+) 660\b', source) == scenes, take + ' incomplete')
            mat = ('MI_Weave_Ink' if live else 'MI_Weave_InkBase') if dark else (
                'MI_Weave_Pleats' if live else 'MI_W06_LA_Pleats')
            post = f'/Game/Bloom/{family}/MI_BloomInk.MI_BloomInk'
            bloom = 'skin=MI_BloomPaint face=MI_BloomPetal control=SkinPaint paint=PaintAndContact post=' + post
            bound = [line for line in source.splitlines() if 'BLOOM_BOUND hero=1' in line]
            skirts = [line for line in source.splitlines() if 'WEAVE_BIND hero=1' in line]
            expected = f'enabled={int(live)} indigo={int(dark)} skirt={mat}'
            require(len(bound) == len(skirts) and len(bound) >= len(scenes)
                    and all(bloom in line for line in bound)
                    and all(line.rstrip().endswith(expected) for line in skirts), 'Wrong surface for ' + take)
            require('ASTER mesh=Laseta_A ' in source and 'MI_AsterEye_Laseta' in source
                    and 'MI_Ribbon_Pearl' in source, take + ' wrong hero or look')
            summary[take] = dict(scenes=scenes, frames_per_scene=660, skirt=mat, post=post)
    checks = out / 'Tracks'
    checks.mkdir(parents=True, exist_ok=True)
    (checks / 'Bindings.json').write_text(json.dumps(summary, indent=2) + '\n', 'utf8')
    print('WEAVE_BINDINGS_OK')

if __name__ == '__main__':
    check(*map(Path, sys.argv[1:3]))
