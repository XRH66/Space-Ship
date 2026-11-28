import subprocess, os
ROOT = r'X:\General-Project\Space-Ship'
MOD = os.path.join(ROOT, 'modules', 'mod_B1_fwd_wedge.py')
orig = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:modules/mod_B1_fwd_wedge.py'], capture_output=True).stdout.decode('utf-8')
cur = open(MOD, encoding='utf-8').read()
i_cur = cur.index('def _report(names):')
i_orig = orig.index('def _report(names):')
tail = orig[i_orig:]
old_build = '''        build_shoulder_front(col),
        build_shoulder_aft(col),
        build_deck_mid(col),
        build_seam_baffles(col),
        build_armor_plates(col),
        build_waist_truss(col),
        build_bow_hardware(col),
        build_shoulder_trim(col),
        build_bolts(col),'''
new_build = '''        build_deck_fwd_01(col),
        build_deck_fwd_02(col),
        build_deck_aft_01(col),
        build_deck_aft_02(col),
        build_cheek(col),
        build_shell_details(col),
        build_waist_truss(col),
        build_bow_hardware(col),'''
assert old_build in tail, 'build block missing'
tail = tail.replace(old_build, new_build)
old_gaps = '''    gaps = {
        "fwd_under_mm": None,
        "mid_under_mm": None,
        "core_fwd_top": z_surface("FWD_core_fwd_01", 3.90, -12.0, top=True),
        "beam_under_y-12": z_surface("FWD_shoulder_front_01", 3.90, -12.0, top=False),
        "core_mid_top": z_surface("FWD_core_mid_01", 3.90, 2.0, top=True),
        "deck_bot_y2": z_surface("FWD_deck_mid_01", 3.90, 2.0, top=False),
    }
    if gaps["core_fwd_top"] is not None and gaps["beam_under_y-12"] is not None:
        gaps["fwd_under_mm"] = round((gaps["beam_under_y-12"] - gaps["core_fwd_top"]) * 1000.0, 1)
    if gaps["core_mid_top"] is not None and gaps["deck_bot_y2"] is not None:
        gaps["mid_under_mm"] = round((gaps["deck_bot_y2"] - gaps["core_mid_top"]) * 1000.0, 1)'''
new_gaps = open(os.path.join(ROOT, '_probe', 'new_gaps.txt'), encoding='utf-8').read().rstrip('\n')
assert old_gaps in tail, 'gaps block missing'
tail = tail.replace(old_gaps, new_gaps)
tail = tail.replace('        "core_gaps": gaps,', '        "shell_checks": gaps,')
open(MOD, 'w', encoding='utf-8').write(cur[:i_cur] + tail)
print('FIXED', len(cur[:i_cur]), len(tail))