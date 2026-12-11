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
         ('VDD_LDO6', 'STPMIC25 LDO6 spare output'), ('VBAT', 'STM32MP25 backup domain supply')]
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
