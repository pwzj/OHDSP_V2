"""OHDSP V10 Streamer – Raspberry Pi compatible 40-pin header (BCM numbering, 3.3 V logic).
PCM pins join I2S header H3's bus through 0R links."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from schgen import Lib, Sheet
from rootsheet import add_sheet
from gpio_alloc import ALLOC

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '8a2f6c41-9d3e-4b57-a1c8-2e7f5d9b3a64'
FILE_UUID = 'b7c9e1f3-5a2d-4c8e-9f1a-3d5c7e9a1b42'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', '+5V', '+3V3_AUX'}
PI = sorted(n for n, _ in ALLOC.values() if n.startswith('PI_'))
sh.global_nets = set(PI) | {'H3_BCLK', 'H3_LRCLK', 'H3_SD0', 'H3_SD2'}
V1 = 'OHDSP_V1_Symbols:'
FP = {'R0402': 'OHDSP-Passives:R_0402_1005Metric', 'R0805': 'OHDSP-Passives:R_0805_2012Metric',
      'C0402': 'OHDSP-Passives:C_0402_1005Metric', 'C0805': 'OHDSP-Passives:C_0805_2012Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False, size='0402'):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R' + size], 'MPN': mpn})

def cap(ref, x, y, net, val, mpn, size='0402', volt='10V'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}', fields={'Footprint': FP['C' + size], 'MPN': mpn})

R0, R0_0805 = 'RC0402JR-070RL', 'RC0805JR-070RL'

sh.text('OHDSP V10 STREAMER - RASPBERRY PI COMPATIBLE 40-PIN HEADER (3.3 V GPIO, BCM pin functions)', 20, 15, 3)
sh.text('Function map: I2C1 -> I2C8, UART0 -> USART1, SPI0 -> SPI8, PWM0/1 -> TIM3_CH2 / TIM10_CH1, GPCLK0 -> TIM3_CH4.', 20, 25, 1.5)
sh.text('ID EEPROM pins (GPIO0/1) are plain GPIO: use the Linux i2c-gpio driver. SPI1 (GPIO16-21) is not available.', 20, 29, 1.5)

# header pin -> net (Pi physical numbering)
J = {1: 'PI_3V3', 2: 'PI_5V', 3: 'PI_SDA', 4: 'PI_5V', 5: 'PI_SCL', 6: 'GND', 7: 'PI_GPCLK0', 8: 'PI_TXD', 9: 'GND',
     10: 'PI_RXD', 11: 'PI_GPIO17', 12: 'PI_PCM_CLK', 13: 'PI_GPIO27', 14: 'GND', 15: 'PI_GPIO22', 16: 'PI_GPIO23',
     17: 'PI_3V3', 18: 'PI_GPIO24', 19: 'PI_MOSI', 20: 'GND', 21: 'PI_MISO', 22: 'PI_GPIO25', 23: 'PI_SCLK',
     24: 'PI_CE0', 25: 'GND', 26: 'PI_CE1', 27: 'PI_ID_SD', 28: 'PI_ID_SC', 29: 'PI_GPIO5', 30: 'GND', 31: 'PI_GPIO6',
     32: 'PI_PWM0', 33: 'PI_PWM1', 34: 'GND', 35: 'PI_PCM_FS', 36: 'PI_GPIO16', 37: 'PI_GPIO26', 38: 'PI_PCM_DIN',
     39: 'GND', 40: 'PI_PCM_DOUT'}
used = {v for v in J.values()}
assert set(PI) <= used, set(PI) - used
sh.part(V1 + 'CONN_02X20', 'J1101', 120, 110, J, value='Pi 40-pin',
        fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X20', 'MPN': '2x20 2.54 mm header (Pi HAT position)'})

# power
X, Y = 220, 50
sh.text('Header supplies: 0R links let the 5 V / 3.3 V pins be isolated (e.g. if a HAT back-feeds 5 V).', X, Y - 15.5, 1.5)
sh.text('PI_3V3 comes from +3V3_AUX (dedicated 3 A buck): HATs can draw ~1 A from the 3.3 V pins.', X, Y - 12, 1.5)
res('R1101', X, Y + 10, '+5V', 'PI_5V', '0R 2A', R0_0805, size='0805')
cap('C1101', X + 15, Y + 10, 'PI_5V', '10uF', 'GRM21BR61A106KE19', size='0805')
res('R1102', X + 35, Y + 10, '+3V3_AUX', 'PI_3V3', '0R', R0_0805, size='0805')
cap('C1102', X + 50, Y + 10, 'PI_3V3', '100nF', 'CC0402KRX7R7BB104')

# pull-ups as on a Pi
Y = 100
sh.text('Pull-ups as on a Raspberry Pi: 1K8 on I2C SDA/SCL, 3K9 on the ID EEPROM pins.', X, Y - 16, 1.5)
res('R1103', X, Y + 10, 'PI_SDA', 'PI_3V3', '1K8', 'RC0402FR-071K8L')
res('R1104', X + 15, Y + 10, 'PI_SCL', 'PI_3V3', '1K8', 'RC0402FR-071K8L')
res('R1105', X + 30, Y + 10, 'PI_ID_SD', 'PI_3V3', '3K9', 'RC0402FR-073K9L')
res('R1106', X + 45, Y + 10, 'PI_ID_SC', 'PI_3V3', '3K9', 'RC0402FR-073K9L')

# PCM -> H3 bus
Y = 150
sh.text('PCM / I2S (GPIO18-21) has no spare SAI/I2S block: 0R links join the H3 header-side nets.', X, Y - 19, 1.5)
sh.text('Fitted by default so a Pi DAC HAT works; remove if H3 and the Pi header are used by different boards.', X, Y - 15.5, 1.5)
res('R1107', X, Y + 10, 'PI_PCM_CLK', 'H3_BCLK', '0R', R0)
res('R1108', X + 15, Y + 10, 'PI_PCM_FS', 'H3_LRCLK', '0R', R0)
res('R1109', X + 30, Y + 10, 'PI_PCM_DOUT', 'H3_SD0', '0R', R0)
res('R1110', X + 45, Y + 10, 'PI_PCM_DIN', 'H3_SD2', '0R', R0)
sh.text('H3_SD0 = I2S3_SDO (data out of the MPU), H3_SD2 = I2S3_SDI (data in).', X, Y + 34, 1.5)

# flags for the 0R-fed header rails
for net, fx, fy in [('PI_5V', 300.0, 45.72), ('PI_3V3', 320.04, 45.72)]:
    sh.label(net, fx, fy, 0); sh.wire(fx, fy, fx, fy + 5.08); sh.flag(fx, fy + 5.08, 180)

sh.write(PRJ + 'Pi_Header.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/pi_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'Pi_Header', SHEET_UUID, 13, 365.76, 127)
print('Pi_Header: connections', len(sh.expected))
