import sys, os
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
from sx import *
from symgen import ic, rename_power
L = sys.argv[1]   # kicad-libs-v10 path

def header(): return ['kicad_symbol_lib', ['version', '20251024'], ['generator', Q('kicad_symbol_editor')], ['generator_version', Q('10.0')]]

# ---------- power symbols ----------
v1p = loads(open(os.path.join(S, 'v1power.kicad_sym'), encoding='utf8').read())[0]
syms = kids(v1p, 'symbol')
tmpl = next(s for s in syms if s[1] == '+3V3')
rails = [('VIN_DC', 'Raw DC input after fuse (6-18 V)'), ('VDDCPU', 'STM32MP25 CPU core supply (STPMIC25 BUCK1)'),
         ('VDDCORE', 'STM32MP25 core supply (STPMIC25 BUCK2)'), ('VDDGPU', 'STM32MP25 GPU supply (STPMIC25 BUCK3)'),
         ('VDDIO', 'STM32MP25 3.3 V I/O supply (STPMIC25 BUCK4)'), ('VDD_DDR', 'DDR4 1.2 V supply (STPMIC25 BUCK6)'),
         ('VPP_DDR', 'DDR4 2.5 V VPP (STPMIC25 LDO5)'), ('VTT_DDR', 'DDR termination (STPMIC25 LDO3)'),
         ('VREF_DDR', 'DDR reference (STPMIC25 REFDDR)'), ('VDDA1V8_AON', 'STM32MP25 always-on 1.8 V (STPMIC25 LDO1)'),
         ('VDD3V3_USB', 'STM32MP25 USB 3.3 V (STPMIC25 LDO4)'), ('VDD_SDCARD', 'microSD card supply (STPMIC25 LDO7)'),
         ('VDDIO_SDCARD', 'SDMMC1 I/O supply 1.8/3.3 V (STPMIC25 LDO8)'), ('VDD_EMMC', 'eMMC supply (STPMIC25 LDO2)'),
         ('VDD_LDO6', 'STPMIC25 LDO6 spare output'), ('VBAT', 'STM32MP25 backup domain supply'),
         ('+3V3_M2', '3.3 V M.2 Wi-Fi supply (dedicated ST1S40 buck, GPIO enabled)'),
         ('+3V3_AUX', '3.3 V aux supply: Ethernet PHY, audio clocks, PCIe refclk, Pi header (dedicated ST1S40 buck)')]
existing = {s[1] for s in syms}
out = header() + syms + [rename_power(tmpl, n, d) for n, d in rails if n not in existing]
open(os.path.join(L, 'OHDSP_PWR_V10', 'OHDSP_PWR_V10.kicad_sym'), 'w', encoding='utf8').write(dumps(out) + '\n')
print('power symbols', len(out) - 4)

# ---------- power ICs ----------
PI, PO, I, O, B, OC, P, NC = 'power_in', 'power_out', 'input', 'output', 'bidirectional', 'open_collector', 'passive', 'no_connect'
stpmic_left = [(11, 'VIN', PI), (39, 'BUCK1IN', PI), (25, 'BUCK2IN', PI), (24, 'BUCK3IN', PI), (20, 'BUCK4IN', PI),
               (38, 'BUCK5IN', PI), (49, 'BUCK6IN', PI), (50, 'BUCK7IN', PI), (15, 'LDO12IN', PI), (6, 'LDO56IN', PI),
               None, (43, 'LDO3IN', PI), (3, 'LDO78IN', PI), (29, 'VIO', PI), (12, 'VBUS', I), None,
               (1, 'PONKEYn', I), (30, 'WAKEUPn', I), (56, 'PWRCTRL1', I), (55, 'PWRCTRL2', I), (54, 'PWRCTRL3', I),
               None, (33, 'SCL', I), (34, 'SDA', B), (32, 'INTn', OC), (31, 'RSTn', OC)]
stpmic_right = [(40, 'VLX1', O), (42, 'VOUT1', I), (26, 'VLX2', O), (28, 'VOUT2', I), (23, 'VLX3', O), (21, 'VOUT3', I),
                (19, 'VLX4', O), (17, 'VOUT4', I), (37, 'VLX5', O), (35, 'VOUT5', I), (48, 'VLX6', O), (46, 'VOUT6', I),
                (51, 'VLX7', O), (53, 'VOUT7', I), None, (14, 'LDO1OUT', PO), (16, 'LDO2OUT', PO), (44, 'LDO3OUT', PO),
                (45, 'REFDDR', PO), (13, 'LDO4OUT', PO), (7, 'LDO5OUT', PO), (5, 'LDO6OUT', PO), (4, 'LDO7OUT', PO),
                (2, 'LDO8OUT', PO), (8, 'INTLDO', PO)]
stpmic_bottom = [(9, 'GNDLDO', PI), (10, 'AGND', PI), (41, 'PGND1', PI), (27, 'PGND2', PI), (22, 'PGND3', PI),
                 (18, 'PGND4', PI), (36, 'PGND5', PI), (47, 'PGND6', PI), (52, 'PGND7', PI), (57, 'EP', PI)]
pm = ic('STPMIC25APQR', stpmic_left, stpmic_right, stpmic_bottom,
        footprint='OHDSP-ICs-Semis:ST_VQFN-56-1EP_6.5x6.5mm_P0.4mm',
        datasheet='https://www.st.com/resource/en/datasheet/stpmic25.pdf',
        description='PMIC for STM32MP25: 7 bucks, 8 LDOs, DDR VTT/VREF, I2C. A-variant NVM (DDR4, as STM32MP257F-EV1)',
        keywords='PMIC STM32MP25 DDR4', fp_filters='*VQFN*56*6.5x6.5*',
        extra={'MPN': 'STPMIC25APQR', 'Manufacturer': 'STMicroelectronics'})
st1s40 = ic('ST1S40IPUR', [(1, 'VINA', PI), (6, 'VINSW', PI), (2, 'EN', I)], [(7, 'SW', O), (3, 'FB', I), (5, 'NC', NC)],
            [(4, 'GND', PI), (8, 'PGND', PI), (9, 'EP', PI)],
            footprint='OHDSP-ICs-Semis:ST_VFQFPN-8-1EP_4x4mm_P0.8mm',
            datasheet='https://www.st.com/resource/en/datasheet/st1s40.pdf',
            description='3 A, 4-18 V synchronous step-down regulator, 850 kHz, DFN8 4x4', keywords='buck regulator',
            fp_filters='*DFN*8*4x4*', extra={'MPN': 'ST1S40IPUR', 'Manufacturer': 'STMicroelectronics'})
lib = header() + [pm, st1s40]
os.makedirs(os.path.join(L, 'OHDSP_IC_Power'), exist_ok=True)
open(os.path.join(L, 'OHDSP_IC_Power', 'OHDSP_IC_Power.kicad_sym'), 'w', encoding='utf8').write(dumps(lib) + '\n')
print('power ICs ok')

# ---------- memory ----------
mt = {'A1': 'VDDQ', 'A2': 'VSSQ', 'A3': 'DQ8', 'A7': 'UDQS_c', 'A8': 'VSSQ', 'A9': 'VDDQ', 'B1': 'VPP', 'B2': 'VSS', 'B3': 'VDD', 'B7': 'UDQS_t', 'B8': 'DQ9', 'B9': 'VDD', 'C1': 'VDDQ', 'C2': 'DQ12', 'C3': 'DQ10', 'C7': 'DQ11', 'C8': 'DQ13', 'C9': 'VSSQ', 'D1': 'VDD', 'D2': 'VSSQ', 'D3': 'DQ14', 'D7': 'DQ15', 'D8': 'VSSQ', 'D9': 'VDDQ', 'E1': 'VSS', 'E2': 'UDM_n/UDBI_n', 'E3': 'VSSQ', 'E7': 'LDM_n/LDBI_n', 'E8': 'VSSQ', 'E9': 'VSS', 'F1': 'VSSQ', 'F2': 'VDDQ', 'F3': 'LDQS_c', 'F7': 'DQ1', 'F8': 'VDDQ', 'F9': 'ZQ', 'G1': 'VDDQ', 'G2': 'DQ0', 'G3': 'LDQS_t', 'G7': 'VDD', 'G8': 'VSS', 'G9': 'VDDQ', 'H1': 'VSSQ', 'H2': 'DQ4', 'H3': 'DQ2', 'H7': 'DQ3', 'H8': 'DQ5', 'H9': 'VSSQ', 'J1': 'VDD', 'J2': 'VDDQ', 'J3': 'DQ6', 'J7': 'DQ7', 'J8': 'VDDQ', 'J9': 'VDD', 'K1': 'VSS', 'K2': 'CKE', 'K3': 'ODT', 'K7': 'CK_t', 'K8': 'CK_c', 'K9': 'VSS', 'L1': 'VDD', 'L2': 'WE_n/A14', 'L3': 'ACT_n', 'L7': 'CS_n', 'L8': 'RAS_n/A16', 'L9': 'VDD', 'M1': 'VREFCA', 'M2': 'BG0', 'M3': 'A10/AP', 'M7': 'A12/BC_n', 'M8': 'CAS_n/A15', 'M9': 'VSS', 'N1': 'VSS', 'N2': 'BA0', 'N3': 'A4', 'N7': 'A3', 'N8': 'BA1', 'N9': 'TEN', 'P1': 'RESET_n', 'P2': 'A6', 'P3': 'A0', 'P7': 'A1', 'P8': 'A5', 'P9': 'ALERT_n', 'R1': 'VDD', 'R2': 'A8', 'R3': 'A2', 'R7': 'A9', 'R8': 'A7', 'R9': 'VPP', 'T1': 'VSS', 'T2': 'A11', 'T3': 'PAR', 'T7': 'NC', 'T8': 'A13', 'T9': 'VDD'}
by = {v: k for k, v in mt.items() if not v.startswith(('VDD', 'VSS', 'VPP'))}
def P_(name, t): return (by[name], name, t)
left = [P_(f'A{i}' if i not in (10, 12) else {10: 'A10/AP', 12: 'A12/BC_n'}[i], I) for i in range(14)] + \
       [P_('BA0', I), P_('BA1', I), P_('BG0', I), None, P_('WE_n/A14', I), P_('CAS_n/A15', I), P_('RAS_n/A16', I),
        P_('ACT_n', I), P_('CS_n', I), P_('CKE', I), P_('ODT', I), P_('CK_t', I), P_('CK_c', I), None,
        P_('RESET_n', I), P_('ALERT_n', OC), P_('PAR', I), P_('TEN', I), P_('ZQ', P), P_('VREFCA', PI), P_('NC', NC)]
right = [P_(f'DQ{i}', B) for i in range(8)] + [P_('LDQS_t', B), P_('LDQS_c', B), P_('LDM_n/LDBI_n', B), None] + \
        [P_(f'DQ{i}', B) for i in range(8, 16)] + [P_('UDQS_t', B), P_('UDQS_c', B), P_('UDM_n/UDBI_n', B)]
top = [(k, v, PI) for k, v in sorted(mt.items()) if v == 'VDD'] + [(k, v, PI) for k, v in sorted(mt.items()) if v == 'VDDQ'] + \
      [(k, v, PI) for k, v in sorted(mt.items()) if v == 'VPP']
bottom = [(k, v, PI) for k, v in sorted(mt.items()) if v == 'VSS'] + [(k, v, PI) for k, v in sorted(mt.items()) if v == 'VSSQ']
assert len(left) - 2 + len(right) - 1 + len(top) + len(bottom) == 96
mem = ic('MT40A1G16TB-062E', left, right, bottom, top, footprint='OHDSP-ICs-Semis:Micron_FBGA-96_7.5x13mm_P0.8mm',
         datasheet='https://www.micron.com/products/memory/dram-components/ddr4-sdram',
         description='DDR4 SDRAM 16 Gb (1 G x16), FBGA-96 7.5x13 mm. Same 96-ball x16 pinout as MT40A512M16 (8 Gb).',
         keywords='DDR4 SDRAM x16', fp_filters='*FBGA*96*', extra={'MPN': 'MT40A1G16TB-062E IT:F', 'Manufacturer': 'Micron'})
open(os.path.join(L, 'OHDSP_IC_Memory', 'OHDSP_IC_Memory.kicad_sym'), 'w', encoding='utf8').write(dumps(header() + [mem]) + '\n') if os.makedirs(os.path.join(L, 'OHDSP_IC_Memory'), exist_ok=True) is None else None
print('memory ok')
