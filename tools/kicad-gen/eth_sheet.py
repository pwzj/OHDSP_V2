"""OHDSP V10 Streamer – Ethernet sheet: ETH1 RGMII -> RTL8211F-CG -> RJ45 magjack.
Circuit copied from ST MB1936 (STM32MP257F-EV1) Ethernet1 sheet (PCB pad nets; schematic conversion lost them)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from schgen import Lib
from neat import NeatSheet as Sheet
from rootsheet import add_sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '2c9e4a17-6b8d-4f35-9e2a-7d1c3b5f8e90'
FILE_UUID = 'c1e3a5b7-9d2f-4b6a-8c0e-4f6a8c0e2b73'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_Discretes': LIBS + 'OHDSP_Discretes/OHDSP_Discretes.kicad_sym',
           'OHDSP_Connectors': LIBS + 'OHDSP_Connectors/OHDSP_Connectors.kicad_sym',
           'OHDSP_IC_Interface': LIBS + 'OHDSP_IC_Interface/OHDSP_IC_Interface.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10', paper='A2')
sh.power_nets = {'GND', '+3V3_AUX'}
MPU_NETS = ['ETH1_TX_CTL', 'ETH1_GTX_CLK', 'ETH1_TXD0', 'ETH1_TXD1', 'ETH1_TXD2', 'ETH1_TXD3', 'ETH1_RX_CTL',
            'ETH1_RX_CLK', 'ETH1_RXD0', 'ETH1_RXD1', 'ETH1_RXD2', 'ETH1_RXD3', 'ETH1_CLK125', 'ETH1_CLK',
            'ETH1_MDC', 'ETH1_MDIO', 'ETH1_PHY_INTn', 'ETH1_PHY_RSTn']
sh.rail_nets = {'ETH_DVDD33', 'ETH_AVDD33', 'ETH_1V0', 'ETH_AVDD10', 'ETH_DVDD10'}
sh.global_nets = set(MPU_NETS)
V1 = 'OHDSP_V1_Symbols:'
FP = {'R0201': 'OHDSP-Passives:R_0201_0603Metric', 'R0402': 'OHDSP-Passives:R_0402_1005Metric',
      'R0603': 'OHDSP-Passives:R_0603_1608Metric', 'C0402': 'OHDSP-Passives:C_0402_1005Metric',
      'C0603': 'OHDSP-Passives:C_0603_1608Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False, size='0402'):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R' + size], 'MPN': mpn})

def cap(ref, x, y, net, val, mpn, size='0402', volt='10V'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}', fields={'Footprint': FP['C' + size], 'MPN': mpn})

def ind(ref, x, y, a, b, val, fp, mpn):
    sh.part(V1 + 'INDUCTOR', ref, x, y, {1: a, 2: b}, value=val, fields={'Footprint': fp, 'MPN': mpn})

R0, R22, R4K7, R1K5 = 'RC0402JR-070RL', 'RC0201FR-0722RL', 'RC0402FR-074K7L', 'RC0402FR-071K5L'
C100N, C22U, C10P = 'CC0402KRX7R7BB104', 'GRM188R60J226MEA0', 'CC0402JRNPO9BN100'

sh.text('OHDSP V10 STREAMER - GIGABIT ETHERNET: ETH1 RGMII -> RTL8211F-CG -> RJ45 MAGJACK (as ST MB1936 Ethernet1)', 20, 15, 3)

# ---- PHY
PX, PY = 250, 175
PHY = {20: 'PHY_TXC', 19: 'PHY_TXCTL', 18: 'PHY_TXD0', 17: 'PHY_TXD1', 16: 'PHY_TXD2', 15: 'PHY_TXD3',
       27: 'PHY_RXC', 26: 'PHY_RXCTL', 25: 'PHY_RXD0', 24: 'PHY_RXD1', 23: 'PHY_RXD2', 22: 'PHY_RXD3',
       13: 'ETH1_MDC', 14: 'ETH1_MDIO', 31: 'ETH1_PHY_INTn', 12: 'ETH1_PHY_RSTn', 35: 'PHY_CLKOUT',
       37: 'PHY_XTAL_IN', 36: 'PHY_XTAL_OUT',
       1: 'MDI0_P', 2: 'MDI0_N', 4: 'MDI1_P', 5: 'MDI1_N', 6: 'MDI2_P', 7: 'MDI2_N', 9: 'MDI3_P', 10: 'MDI3_N',
       32: 'PHY_LED0', 33: 'PHY_LED1', 34: 'PHY_LED2', 39: 'PHY_RSET', 30: 'PHY_REG_OUT', 41: 'GND',
       11: 'ETH_AVDD33', 40: 'ETH_AVDD33', 28: 'ETH_DVDD33', 29: 'ETH_DVDD33',
       3: 'ETH_AVDD10', 8: 'ETH_AVDD10', 38: 'ETH_AVDD10', 21: 'ETH_DVDD10'}
sh.part('OHDSP_IC_Interface:RTL8211F-CG', 'U801', PX, PY, PHY, value='RTL8211F-CG',
        fields={'MPN': 'RTL8211F-CG (Realtek)'})

# ---- RGMII series resistors (22R at the source end, as EV1)
sh.text('RGMII: 22R series at each source (TX at the MPU end, RX/CLK125 at the PHY end). Route as 50 ohm, length-matched.', 20, 26, 1.5, near='U801')
TX = [('R801', 'ETH1_GTX_CLK', 'PHY_TXC'), ('R802', 'ETH1_TX_CTL', 'PHY_TXCTL'), ('R803', 'ETH1_TXD0', 'PHY_TXD0'),
      ('R804', 'ETH1_TXD1', 'PHY_TXD1'), ('R805', 'ETH1_TXD2', 'PHY_TXD2'), ('R806', 'ETH1_TXD3', 'PHY_TXD3')]
RX = [('R807', 'ETH1_RX_CLK', 'PHY_RXC'), ('R808', 'ETH1_RX_CTL', 'PHY_RXCTL'), ('R809', 'ETH1_RXD0', 'PHY_RXD0'),
      ('R810', 'ETH1_RXD1', 'PHY_RXD1'), ('R811', 'ETH1_RXD2', 'PHY_RXD2'), ('R812', 'ETH1_RXD3', 'PHY_RXD3')]
for i, (r, a, b) in enumerate(TX + RX):
    res(r, 25 + i * 16, 55, a, b, '22R', R22, size='0201')
res('R813', 25, 110, 'PHY_CLKOUT', 'PHY_CLK125', '22R', R22, size='0201')
res('R814', 41, 110, 'PHY_CLK125', 'ETH1_CLK125', '0R', R0)
sh.text('CLKOUT 125 MHz -> ETH1_CLK125 (PH9).', 20, 132, 1.5, near='U801')

# ---- MDIO / interrupt / reset
res('R815', 80, 110, 'ETH1_MDC', 'ETH_DVDD33', '1K5', R1K5)
res('R816', 96, 110, 'ETH1_MDIO', 'ETH_DVDD33', '1K5', R1K5)
res('R817', 112, 110, 'ETH1_PHY_INTn', 'ETH_DVDD33', '1K5', R1K5)
res('R818', 128, 110, 'ETH1_PHY_RSTn', 'ETH_DVDD33', '10K', 'RC0402FR-0710KL')
sh.text('PHYRSTB from PJ9 (hold low >= 10 ms after power-up; Linux reset-gpios).', 80, 132, 1.5, near='U801')

# ---- 25 MHz reference: crystal fitted, MPU ETH1_CLK option
XX, XY = 45, 170
sh.text('25 MHz: crystal fitted (R819/R820). Option: fit R821 and omit X801/R819/R820 to clock the PHY from ETH1_CLK (PF3).', 20, XY - 20, 1.5, near='X801')
sh.part('OHDSP_Discretes:Crystal_GND24', 'X801', XX, XY + 10, {1: 'XTAL_A', 3: 'XTAL_B', 2: 'GND', 4: 'GND'},
        value='25MHz', fields={'MPN': 'NX3225GA-25MHZ-EXS00A-CG06750 (NDK)'})
cap('C801', XX - 25, XY + 30, 'XTAL_A', '10pF', C10P, volt='50V')
cap('C802', XX + 25, XY + 30, 'XTAL_B', '10pF', C10P, volt='50V')
res('R819', XX - 25, XY + 60, 'XTAL_A', 'PHY_XTAL_OUT', '0R', R0)
res('R820', XX, XY + 60, 'XTAL_B', 'PHY_XTAL_IN', '0R', R0)
res('R821', XX + 25, XY + 60, 'ETH1_CLK', 'PHY_XTAL_IN', '22R', R22, dnp=True, size='0201')
res('R822', XX + 50, XY + 60, 'PHY_RSET', 'GND', '2K49 1%', 'RC0402FR-072K49L')

# ---- config straps (on the MPU-side RX nets, as EV1): PHYAD=001, PLL on, TX/RX delay enabled
SX, SY = 25, 290
sh.text('Straps: PHYAD[2:0] = 001 (RXD3 up, RXC/RXCTL down), PLLOFF = 0 (RXD2 down), TXDLY = RXDLY = 1 (RXD1/RXD0 up).', SX, SY - 25, 1.5, near='U801')
sh.text('Fit one of each up/down pair. Linux phy-mode "rgmii-id" overrides the delay straps anyway.', SX, SY - 21.5, 1.5, near='U801')
STRAP = [('ETH1_RXD3', True), ('ETH1_RX_CLK', False), ('ETH1_RX_CTL', False), ('ETH1_RXD2', False),
         ('ETH1_RXD1', True), ('ETH1_RXD0', True)]
n = 823
for i, (net, up) in enumerate(STRAP):
    res(f'R{n}', SX + i * 32, SY, net, 'ETH_DVDD33', '4K7', R4K7, dnp=not up); n += 1
    res(f'R{n}', SX + i * 32 + 16, SY, net, 'GND', '4K7', R4K7, dnp=up); n += 1
# n == 835
# LED / LDO straps + LEDs (EV1: LED0 pull-up, LED1 pull-down, LED2 pull-down + green LED)
LX, LY = 270, 290
sh.text('LED0/LED1 set CFG_LDO (3.3 V RGMII I/O, as EV1); LED polarity follows the strap.', LX, LY - 25, 1.5, near='U801')
res('R835', LX, LY, 'PHY_LED0', 'ETH_DVDD33', '4K7', R4K7)
res('R836', LX + 16, LY, 'PHY_LED1', 'GND', '4K7', R4K7)
res('R837', LX + 32, LY, 'PHY_LED2', 'GND', '4K7', R4K7)
sh.part(V1 + 'LED', 'D801', LX + 58, LY, {1: 'PHY_LED2', 2: 'LED2_K'}, value='Green',
        fields={'Footprint': 'OHDSP-V1-Footprints:SMD-0603-LED', 'MPN': '19-217/G7C-AN1P2/6T (Everlight)'})
res('R838', LX + 85, LY, 'LED2_K', 'GND', '270R', 'RC0402FR-07270RL')
res('R839', LX + 105, LY, 'ETH_DVDD33', 'JACK_LED1_A', '510R', 'RC0402FR-07510RL')
res('R840', LX + 125, LY, 'JACK_LED2_K', 'GND', '510R', 'RC0402FR-07510RL')

# ---- magjack
JX, JY = 440, 165
sh.part('OHDSP_Connectors:RJ45_Magjack_48F-01GYDXNL', 'J801', JX, JY,
        {1: 'MDI0_P', 2: 'MDI0_N', 3: 'MDI1_P', 4: 'MDI1_N', 7: 'MDI2_P', 8: 'MDI2_N', 9: 'MDI3_P', 10: 'MDI3_N',
         5: 'JACK_CT', 6: 'JACK_CT', 11: 'JACK_LED1_A', 12: 'PHY_LED0', 13: 'PHY_LED1', 14: 'JACK_LED2_K',
         15: 'GND', 16: 'GND'}, value='48F-01GYDXNL')
cap('C803', JX - 60, JY + 45, 'JACK_CT', '100nF', C100N)
sh.text('MDI: 100 ohm differential pairs, keep the PHY close to the jack.', JX - 70, JY - 40, 1.5)

# ---- PHY supplies (EV1: ferrites from 3V3, internal switching regulator for 1.0 V)
YY = 360
sh.text('Supplies: +3V3_AUX (dedicated buck) via ferrites; 1.0 V from the PHY switching regulator (REG_OUT -> 4.7 uH), 0R to AVDD10 / DVDD10.', 20, YY - 22, 1.5, near='U801')
FB = 'OHDSP-Passives:L_0603_1608Metric'
ind('L801', 25, YY, '+3V3_AUX', 'ETH_DVDD33', '100R@100MHz', FB, 'BLM18EG101TN1D (Murata)')
ind('L802', 45, YY, '+3V3_AUX', 'ETH_AVDD33', '100R@100MHz', FB, 'BLM18EG101TN1D (Murata)')
ind('L803', 65, YY, 'PHY_REG_OUT', 'ETH_1V0', '4.7uH', 'OHDSP-Passives:L_1210_3225Metric', 'LQH32PN4R7NN0L (Murata)')
res('R841', 85, YY, 'ETH_1V0', 'ETH_AVDD10', '0R', 'RC0603JR-070RL', size='0603')
res('R842', 105, YY, 'ETH_1V0', 'ETH_DVDD10', '0R', 'RC0603JR-070RL', size='0603')
CAPS = [('ETH_DVDD33', '22uF')] * 2 + [('ETH_DVDD33', '100nF')] * 5 + [('ETH_AVDD33', '22uF')] + [('ETH_AVDD33', '100nF')] * 3 + \
       [('ETH_1V0', '22uF'), ('ETH_1V0', '100nF'), ('ETH_DVDD10', '22uF'), ('ETH_DVDD10', '100nF'),
        ('ETH_AVDD10', '22uF')] + [('ETH_AVDD10', '100nF')] * 3
for i, (net, v) in enumerate(CAPS):
    big = v == '22uF'
    cap(f'C{804 + i}', 130 + i * 16, YY, net, v, C22U if big else C100N, size='0603' if big else '0402', volt='6V3' if big else '10V')

# flags: rails fed through ferrites / 0R / the PHY's own regulator
for net in ['ETH_DVDD33', 'ETH_AVDD33', 'ETH_1V0', 'ETH_AVDD10', 'ETH_DVDD10']:
    sh.pwr_flag(net)

sh.write(PRJ + 'Ethernet.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/eth_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'Ethernet', SHEET_UUID, 10, 315, 76.2)
print('Ethernet: connections', len(sh.expected))
