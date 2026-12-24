"""Write the four-layer factory limits into the KiCad project (or a copy): python rules.py file.kicad_pro"""
import json, sys
p = sys.argv[1]; j = json.load(open(p, encoding='utf8'))
ds = j.setdefault('board', {}).setdefault('design_settings', {}); r = ds.setdefault('rules', {})
r.update(min_clearance=.15, min_track_width=.15, min_via_diameter=.6, min_through_hole_diameter=.3, min_via_annular_width=.15, min_hole_to_hole=.25,
         min_hole_clearance=.2, min_copper_edge_clearance=.3, min_connection=.15, solder_mask_to_copper_clearance=0.0, min_resolved_spokes=1)
for c in j.setdefault('net_settings', {}).setdefault('classes', []):
    if c['name'] == 'Default': c.update(clearance=.15, track_width=.25, via_diameter=.6, via_drill=.3)
json.dump(j, open(p, 'w', encoding='utf8', newline='\n'), indent=2); open(p, 'a').write('\n')
