"""Maintient l'ecran et le PC eveilles pendant le telechargement, la session de jeu et le build Casa."""
import ctypes, time
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
k32 = ctypes.windll.kernel32
while True:
    k32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
    time.sleep(30)
