"""Patch M_BloomInk with upgraded Aster InkCore.ush (Issues #12 & #5 + mode==5 line sheet).
Idempotent: safe to run repeatedly on /Game/Veil/Post/M_BloomInk and /Game/Bloom/Weave/M_BloomInk.
"""
from pathlib import Path
import re
import unreal as u

A = u.EditorAssetLibrary
M = u.MaterialEditingLibrary
root = Path(__file__).resolve().parent
ink_core = (root / 'InkCore.ush').read_text(encoding='utf-8').replace('\r', '').rstrip()

targets = [
    ('/Game/Veil/Post/M_BloomInk', '/Game/Veil/Post/MI_BloomInk'),
    ('/Game/Bloom/Weave/M_BloomInk', '/Game/Bloom/Weave/MI_BloomInk'),
]

patched = 0
for mat_path, mi_path in targets:
    if not A.does_asset_exist(mat_path):
        u.log(f'UPGRADE_INK_SKIP {mat_path}')
        continue
    mat = A.load_asset(mat_path)
    assert mat, f'Failed to load {mat_path}'
    node = M.get_material_property_input_node(mat, u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert node, f'No MP_EMISSIVE_COLOR input node on {mat_path}'
    code = node.get_editor_property('code').replace('\r', '')

    # 1. Idempotently allow mode==5u (pure lineart sheet) wherever mode<2u gates character/world passes.
    if '(mode<2u || mode==5u)' not in code:
        count_m = code.count('mode<2u')
        assert count_m >= 1, f'Expected mode<2u guards in {mat_path}, found {count_m}'
        code = re.sub(r'(?<!\()mode<2u', '(mode<2u || mode==5u)', code)
        u.log(f'UPGRADE_INK_MODE5 {mat_path} replaced={count_m}')
    else:
        u.log(f'UPGRADE_INK_MODE5 {mat_path} already patched')

    # 2. Idempotently return bright paper for non-character pixels in mode==5u.
    tagged_old = 'BRANCH if(!tagged)return scene;'
    tagged_new = 'BRANCH if(!tagged)return mode==5u ? float3(1.15,1.145,1.13) : scene;'
    if tagged_new not in code:
        assert code.count(tagged_old) == 1, f'Anchor missing or duplicated in {mat_path}: {tagged_old}'
        code = code.replace(tagged_old, tagged_new, 1)

    # 3. Replace outline tail from anchor up to '\n#else'.
    anchor = 'bool lineSheet=(mode==5u);'
    if anchor not in code:
        anchor = 'float width=saturate((data.a-160.)/31.);'
    assert code.count(anchor) == 1, f'Outline tail anchor missing or duplicated in {mat_path}: {anchor}'
    i0 = code.index(anchor)
    i1 = code.find('\n#else', i0)
    assert i1 > i0, f'Missing #else terminator after outline tail in {mat_path}'

    new_code = code[:i0] + ink_core + code[i1:]
    node.set_editor_property('code', new_code)
    M.recompile_material(mat)
    assert A.save_loaded_asset(mat, False), f'Failed to save {mat_path}'

    if A.does_asset_exist(mi_path):
        mi = A.load_asset(mi_path)
        assert mi, f'Failed to load {mi_path}'
        M.set_material_instance_parent(mi, mat)
        M.update_material_instance(mi)
        assert A.save_loaded_asset(mi, False), f'Failed to save {mi_path}'

    u.log(f'UPGRADE_INK_OK {mat_path}')
    patched += 1

assert patched > 0, 'No M_BloomInk asset was patched!'
u.log(f'UPGRADE_INK_DONE count={patched}')
