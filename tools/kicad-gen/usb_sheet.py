"""OHDSP V10 Streamer – USB + UI sheet: USB-A host (USBH_HS) with TPS2051C current-limited switch, USB-C device
(USB3DR, USB 2.0 lines, 5.1K Rd), status/user LEDs and user button."""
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
SHEET_UUID = '4f8a2d63-7c1b-4e96-a3d5-1b9e6f2c8a47'
FILE_UUID = 'f6b8d0f2-4a6c-4e8d-0f2b-6c8e0a2d4f95'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_Discretes': LIBS + 'OHDSP_Discretes/OHDSP_Discretes.kicad_sym',
           'OHDSP_Connectors': LIBS + 'OHDSP_Connectors/OHDSP_Connectors.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', '+5V', 'VDDIO'}
sh.rail_nets = {'USBH_VBUS', 'USBC_VBUS'}
sh.global_nets = {'USBH_DP', 'USBH_DM', 'USB3DR_DP', 'USB3DR_DM', 'UCPD1_CC1', 'UCPD1_CC2', 'USB_VBUS_SENSE',
                  'USBH_PWR_EN', 'USBH_OCn', 'LED_STATUS', 'LED_USER', 'USER_BTNn'}
V1 = 'OHDSP_V1_Symbols:'
FP = {'R0402': 'OHDSP-Passives:R_0402_1005Metric', 'C0402': 'OHDSP-Passives:C_0402_1005Metric',
      'C0805': 'OHDSP-Passives:C_0805_2012Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R0402'], 'MPN': mpn})

def cap(ref, x, y, net, val, mpn, size='0402', volt='10V'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}', fields={'Footprint': FP['C' + size], 'MPN': mpn})

R0, R10K, R100K, C100N = 'RC0402JR-070RL', 'RC0402FR-0710KL', 'RC0402FR-07100KL', 'CC0402KRX7R7BB104'
ESD = {'MPN': 'USBLC6-2SC6 (ST)'}

sh.text('OHDSP V10 STREAMER - USB HOST (USB-A), USB DEVICE (USB-C), LEDS AND USER BUTTON', 20, 15, 3)

# ---------------- USB-A host ----------------
X, Y = 30, 60
sh.text('USB-A host on USBH_HS. TPS2051C: 0.5 A current limit, EN from USBH_PWR_EN (PJ3), /FLT -> USBH_OCn (PJ4).', X, Y - 25, 1.5)
sh.text('USB-A shield to GND; 100 uF bulk on VBUS (USB 2.0 downstream-port requirement is 120 uF total).', X, Y - 21.5, 1.5)
sh.part('OHDSP_Discretes:TPS2051CDBV', 'U1001', X + 25, Y + 10, {5: '+5V', 1: 'USBH_VBUS', 2: 'GND', 3: 'USBH_OCn', 4: 'USBH_PWR_EN'},
        value='TPS2051C')
cap('C1001', X, Y + 40, '+5V', '1uF', 'GRM155R61C105KA12', volt='16V')
res('R1001', X + 15, Y + 40, 'USBH_PWR_EN', 'GND', '100K', R100K)
res('R1002', X + 30, Y + 40, 'USBH_OCn', 'VDDIO', '10K', R10K)
sh.part(V1 + 'CP1', 'C1002', X + 50, Y + 40, {1: 'USBH_VBUS', 2: 'GND'}, value='100uF/6V3',
        fields={'Footprint': 'OHDSP-Passives:CP_EIA-3528-21_Kemet-B', 'MPN': 'T491B107M006AT (Kemet)'})
cap('C1003', X + 65, Y + 40, 'USBH_VBUS', '100nF', C100N)
sh.part('OHDSP_Connectors:USB_A', 'J1001', X + 110, Y + 10, {1: 'USBH_VBUS', 2: 'USBH_DM', 3: 'USBH_DP', 4: 'GND', 'SH': 'GND'},
        value='USB-A')
sh.part('OHDSP_Discretes:USBLC6-2SC6', 'U1002', X + 110, Y + 55, {1: 'USBH_DP', 6: 'USBH_DP', 3: 'USBH_DM', 4: 'USBH_DM',
        2: 'GND', 5: 'USBH_VBUS'}, value='USBLC6-2SC6', fields=ESD)

# ---------------- USB-C device ----------------
X, Y = 230, 60
sh.text('USB-C device on USB3DR (USB 2.0 lines only; COMBOPHY used for PCIe). 5.1K Rd on CC1/CC2 = sink.', X, Y - 25, 1.5)
sh.text('VBUS is sensed only (56K/100K -> USB_VBUS_SENSE, PF10); it does not power the board. UCPD links DNP.', X, Y - 21.5, 1.5)
sh.part('OHDSP_Connectors:USB_C_Receptacle_USB2.0_16P', 'J1002', X + 25, Y + 40,
        {'A4': 'USBC_VBUS', 'A9': 'USBC_VBUS', 'B4': 'USBC_VBUS', 'B9': 'USBC_VBUS', 'A5': 'USBC_CC1', 'B5': 'USBC_CC2',
         'A6': 'USB3DR_DP', 'B6': 'USB3DR_DP', 'A7': 'USB3DR_DM', 'B7': 'USB3DR_DM', 'A8': 'NC', 'B8': 'NC',
         'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'SH': 'GND'}, value='USB-C')
res('R1003', X + 80, Y + 10, 'USBC_CC1', 'GND', '5K1 1%', 'RC0402FR-075K1L')
res('R1004', X + 95, Y + 10, 'USBC_CC2', 'GND', '5K1 1%', 'RC0402FR-075K1L')
res('R1005', X + 110, Y + 10, 'USBC_CC1', 'UCPD1_CC1', '0R', R0, dnp=True)
res('R1006', X + 125, Y + 10, 'USBC_CC2', 'UCPD1_CC2', '0R', R0, dnp=True)
res('R1007', X + 80, Y + 45, 'USBC_VBUS', 'USB_VBUS_SENSE', '56K', 'RC0402FR-0756KL')
res('R1008', X + 95, Y + 45, 'USB_VBUS_SENSE', 'GND', '100K', R100K)
cap('C1004', X + 110, Y + 45, 'USBC_VBUS', '1uF', 'GRM155R61C105KA12', volt='16V')
sh.part('OHDSP_Discretes:USBLC6-2SC6', 'U1003', X + 90, Y + 85, {1: 'USB3DR_DP', 6: 'USB3DR_DP', 3: 'USB3DR_DM', 4: 'USB3DR_DM',
        2: 'GND', 5: 'USBC_VBUS'}, value='USBLC6-2SC6', fields=ESD)

# ---------------- LEDs + button ----------------
X, Y = 30, 190
sh.text('LEDs driven directly by GPIO (3.3 V, ~1.5 mA). User button active low, 10K pull-up + 100 nF debounce.', X, Y - 25, 1.5)
LED = 'OHDSP-V1-Footprints:SMD-0603-LED'
res('R1009', X, Y, 'LED_STATUS', 'LED_STATUS_A', '1K', 'RC0402FR-071KL')
sh.part(V1 + 'LED', 'D1001', X, Y + 25, {1: 'LED_STATUS_A', 2: 'GND'}, value='Green',
        fields={'Footprint': LED, 'MPN': '19-217/G7C-AN1P2/6T (Everlight)'})
res('R1010', X + 45, Y, 'LED_USER', 'LED_USER_A', '1K', 'RC0402FR-071KL')
sh.part(V1 + 'LED', 'D1002', X + 45, Y + 25, {1: 'LED_USER_A', 2: 'GND'}, value='Blue',
        fields={'Footprint': LED, 'MPN': '19-217/BHC-ZL1M2RY/6T (Everlight)'})
sh.part(V1 + 'SWITCH', 'SW1001', X + 95, Y + 25, {1: 'USER_BTNn', 2: 'GND'}, value='USER',
        fields={'Footprint': 'OHDSP-V1-Footprints:SW_TACT_SMD', 'MPN': 'TSS644S (or V1 tact switch)'})
res('R1011', X + 120, Y, 'USER_BTNn', 'VDDIO', '10K', R10K)
cap('C1005', X + 135, Y, 'USER_BTNn', '100nF', C100N)

sh.write(PRJ + 'USB_UI.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/usb_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'USB_UI', SHEET_UUID, 12, 365.76, 76.2)
print('USB_UI: connections', len(sh.expected))
