from pathlib import Path
import json,re
p=Path(__file__).resolve().parents[1]
s=(p/'SKILL.md').read_text(encoding='utf-8')
assert s.startswith('---\nname: video-production-director\n')
for f in re.findall(r'(?:references|templates|catalogs)/[a-z-]+\.(?:md|json)',s): assert (p/f).is_file(),f
for f in p.rglob('*.json'): json.loads(f.read_text(encoding='utf-8'))
def load(f): return json.loads((p/f).read_text(encoding='utf-8'))
assert {'purpose','reference','camera','audio','acceptance'} <= load('templates/shotbook.json')['shots'][0].keys()
assert {'new_information','visual_evidence','link_from_previous','motivation_to_next','segments'} <= load('templates/shotbook.json')['shots'][0].keys()
assert {'profile','plan','animatic'} <= load('templates/design-gate.json').keys()
assert (p/'scripts/validate_design.py').is_file()
assert {'start_frame','end_frame_exclusive','evidence','repair','retest'} <= load('templates/review.json')['issues'][0].keys()
assert {'implementation','preview','license','evidence','status'} <= load('templates/motion-asset.json').keys()
for a in load('catalogs/motion.json')['assets']:
    if a['status']=='approved': assert a['preview'] and a['implementation'] and a['license'] and a['evidence']
print('PASS: frontmatter, linked paths, JSON parsing, required fields, asset approval guard')
