"""Audio_IO (page 5, refs 5xx): audio headers with the V1 pinout and the output mute relays."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
LEGS = [f'{c}{l}' for c in (1, 2, 3, 4) for l in 'PN']
sh = new_sheet('Audio_IO', power_nets=RAILS, global_nets={x + l for l in LEGS for x in ('IN', 'AO')} | {'RELAY_A', 'RELAY_B'})
k = Kit(sh)
sh.text('AUDIO HEADERS AND MUTE RELAYS', 20, 15, 3)
sh.text('Same pinout as the V1 DAC and BUF boards: 4/6, 8/10, 12/14, 16/18 = channels 1-4, + then -. All other pins GND.', 0, -13, 1.5)
HDR = {'Footprint': VFP + 'CONN_DIL_2X10_BOX_1MM', 'MPN': '2x10 2.54 mm boxed header'}
gnd = {p: 'GND' for p in [1, 2, *range(3, 20, 2), 20]}
sh.part(V1 + 'CONN_02X10', 'J501', 0, 0, {**gnd, **{4 + 2 * i: f'IN{l}' for i, l in enumerate(LEGS)}}, value='FROM DAC', bus=True, fields=HDR)
sh.part(V1 + 'CONN_02X10', 'J502', 0, 0, {**gnd, **{4 + 2 * i: f'OUT{l}' for i, l in enumerate(LEGS)}}, value='TO BUF / AMP', bus=True, fields=HDR)
sh.text('Relays released (power off, reset or fault): both legs of every output are connected to GND.', 0, 60, 1.5)
for i in range(4):
    p, n, r = f'{i+1}P', f'{i+1}N', 501 + 2 * i
    k.res_audio(f'R{r}', f'AO{p}', f'RLY{p}'); k.res_audio(f'R{r+1}', f'AO{n}', f'RLY{n}')
    sh.part('OHDSP_Discretes:Omron_G6K-2', f'K{501+i}', 0, 0, {'A1': '+5VD', 'A2': 'COIL_N', '11': f'OUT{p}', '12': 'GND', '14': f'RLY{p}',
            '21': f'OUT{n}', '22': 'GND', '24': f'RLY{n}'}, value='G6K-2F-Y 5V')
sh.text('Both transistors must be on to unmute: Q501 from the controller, Q502 from the monitor.', 0, 120, 1.5)
NM = {'Footprint': ICF + 'SOT-23-3', 'MPN': 'AO3400A (AOS)'}
sh.part(V1 + 'FET-N-GSD', 'Q501', 0, 0, {1: 'RLY_GA', 2: 'RLY_MID', 3: 'COIL_N'}, value='AO3400A', fields=NM)
sh.part(V1 + 'FET-N-GSD', 'Q502', 0, 0, {1: 'RLY_GB', 2: 'GND', 3: 'RLY_MID'}, value='AO3400A', fields=NM)
k.res('R511', 'RELAY_A', 'RLY_GA', '330R'); k.res('R512', 'RLY_GA', 'GND', '10K')
k.res('R513', 'RELAY_B', 'RLY_GB', '330R'); k.res('R514', 'RLY_GB', 'GND', '10K')
sh.part(V1 + 'DIODE_1N4148', 'D501', 0, 0, {1: 'COIL_N', 2: 'COIL_D'}, value='1N4148W',
        fields={'Footprint': VFP + 'DIODE-SOD-123', 'MPN': '1N4148W-7-F (Diodes Inc)'})
k.res('R515', 'COIL_D', '+5VD', '47R')
k.cap('C501', '+5VD', '10u')
sh.text('R515 lets the coil current fall faster, so the relays release sooner.', 0, 123, 1.5)
sh.pwr_flag('RLY_MID')
finish(sh, 'Audio_IO')
