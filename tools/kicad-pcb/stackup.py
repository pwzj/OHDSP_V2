"""Write the 6-layer stackup and the impedance net classes into the Streamer board and project files.
Edits only the stackup block and the net classes; placement and routing are left alone. Close the project in KiCad first.
  python tools/kicad-pcb/stackup.py <repo root>
"""
import sys, os, re, json
P = os.path.join(sys.argv[1], 'OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/Streamer-STM32MP257F')
# PCBWay 6-layer 1.6 mm, 1 oz, entry 1 of their stackup list (pressed thicknesses)
PP, PM, CORE = (0.1195, 4.45, '2116 RC58%'), (0.175, 4.74, '7628 RC46%'), (0.43, 4.6, 'FR4')
def cu(n): return f'(layer "{n}" (type "copper") (thickness 0.035))'
def di(i, kind, d): return f'(layer "dielectric {i}" (type "{kind}") (thickness {d[0]}) (material "{d[2]}") (epsilon_r {d[1]}) (loss_tangent 0.02))'
L = ['(layer "F.SilkS" (type "Top Silk Screen"))', '(layer "F.Paste" (type "Top Solder Paste"))', '(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
     cu('F.Cu'), di(1, 'prepreg', PP), cu('In1.Cu'), di(2, 'core', CORE), cu('In2.Cu'), di(3, 'prepreg', PM), cu('In3.Cu'), di(4, 'core', CORE), cu('In4.Cu'), di(5, 'prepreg', PP), cu('B.Cu'),
     '(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))', '(layer "B.Paste" (type "Bottom Solder Paste"))', '(layer "B.SilkS" (type "Bottom Silk Screen"))',
     '(copper_finish "ENIG")', '(dielectric_constraints yes)']
t = open(P + '.kicad_pcb', encoding='utf8').read()
t = re.sub(r'\n\t\t\(stackup\n.*?\n\t\t\)', '', t, flags=re.S)
t = t.replace('\t(setup\n', '\t(setup\n\t\t(stackup\n' + ''.join('\t\t\t' + x + '\n' for x in L) + '\t\t)\n', 1)
open(P + '.kicad_pcb', 'w', encoding='utf8').write(t)
# name: (track, diff width, diff gap, net name patterns). Ohms: PCBWay 2116 / JLCPCB 3313, 2D field solver
C = {'DDR_55R': (.135, .1, .15, ['/DDR/DDR_*']),                                  # 56 / 53
     'DDR_100R_DIFF': (.1, .1, .15, ['/DDR/DDR_CLK_*', '/DDR/DDR_DQS*']),         # 102 / 100
     'SE_50R': (.15, .15, .15, ['ETH1_*', 'SDMMC*', '/Storage/SD_CLK']),          # 54 / 50
     'USB_90R_DIFF': (.14, .14, .15, ['USBH_D?', 'USB3DR_D?']),                   # 91 / 88
     'PCIE_90R_DIFF': (.14, .14, .15, ['/PCIe_M2/PCIE_?X?', '/PCIe_M2/PCIE_CLKOUT_?', '/PCIe_M2/CLK0_?', '/PCIe_M2/M2_REFCLK_?', 'Net-(U1E-PCIE_CLKIN?)', 'Net-(U1E-COMBOPHY_TX*)']),   # 91 / 88, AN5489 table 20
     'MDI_100R_DIFF': (.12, .12, .2, ['/Ethernet/MDI*']),                         # 102 / 99
     'HEADER_RIBBON': (.1, .1, .8, ['Net-(J30?-P*)', 'Net-(J90?-P*)', '/Audio/H?_MCLK', 'SPI2_*', 'SPI4_*', 'SPI5_*', 'SPI7_*', 'J30?_RST', 'I2S_H?_RSTn', 'CTRL_MUTE'])}  # on In2 with In3 clear: 80 / 90
j = json.load(open(P + '.kicad_pro', encoding='utf8')); ns = j['net_settings']; d = [c for c in ns['classes'] if c['name'] == 'Default'][0]
ns['classes'] = [d]; ns['netclass_patterns'] = []
for i, (n, (w, dw, g, pats)) in enumerate(sorted(C.items(), key=lambda x: 'DIFF' not in x[0])):
    ns['classes'].append(dict(d, name=n, priority=i, track_width=w, diff_pair_width=dw, diff_pair_gap=g, diff_pair_via_gap=.25))
    ns['netclass_patterns'] += [dict(netclass=n, pattern=p) for p in pats]
json.dump(j, open(P + '.kicad_pro', 'w', encoding='utf8'), indent=2); open(P + '.kicad_pro', 'a').write('\n')
