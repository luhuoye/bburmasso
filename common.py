from pathlib import Path
import sys
BASE = Path(sys._MEIPASS) if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
def fonts():
    return [p for p in (BASE/'fonts').glob('*') if p.suffix.lower() in ('.ttf','.otf')]
def chars():
    return [chr(i) for i in range(0xA000,0xA48D)]
