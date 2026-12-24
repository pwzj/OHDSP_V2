"""Channel_1 (page 3, refs 3xx): both legs of channel 1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

channel_sheet('Channel_1', 3, 1, 'VOL_SDI', 'VOL_CHAIN')
