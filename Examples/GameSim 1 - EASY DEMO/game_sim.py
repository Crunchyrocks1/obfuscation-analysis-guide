# v2.1 - GameSim runtime core
import time as _t
import random as _r
import sys as _sys

# ===== SECTION 1: STRING POOL (chr() + XOR encoding) =====
# All readable strings are hidden — good demo for strings command vs decompile
_SP = [
    ''.join(chr(x) for x in [71,97,109,101,83,105,109,32,118,49,46,51,46,51,55]),
    ''.join(chr(x) for x in [66,85,73,76,68,45,50,48,50,52,45,65,76,80,72,65,45,88]),
    ''.join(chr(x) for x in [70,76,65,71,123,115,116,114,49,110,103,115,95,52,114,51,95,51,97,115,121,125]),
    ''.join(chr(x) for x in [104,117,110,116,101,114,50,95,105,110,116,101,114,110,97,108,95,100,101,98,117,103]),
    ''.join(chr(x) for x in [104,116,116,112,58,47,47,103,97,109,101,115,101,114,118,101,114,46,105,110,116,101,114,110,97,108,47,97,112,105,47,118,50,47,97,117,116,104]),
    ''.join(chr(x) for x in [88,88,88,88,45,49,51,51,55,45,66,69,69,70,45,68,69,65,68,45,67,48,68,69]),
    ''.join(chr(x) for x in [80,108,97,121,101,114,49]),
    ''.join(chr(x) for x in [100,101,95,119,97,114,101,104,111,117,115,101]),
    ''.join(chr(x) for x in [100,101,97,116,104,109,97,116,99,104]),
]
_sp = lambda lI: _SP[lI]

# ===== SECTION 2: NAME-MANGLED CONSTANTS (hex/binary/octal) =====
lIllI  = 0x64        # 100
lIlIl  = 0x4B        # 75
lIIll  = 0x1E        # 30
IlllI  = 0b00000000  # 0
IlIll  = 0b01000000  # 64
_DEAD1 = 0xDEAD
_DEAD2 = 0xC0FFEE

# ===== SECTION 3: OPAQUE PREDICATES =====
_OPT = lambda lI, Il: ((lI * lI) + (Il * Il)) >= 0   # always True
_OPF = lambda lI:     (lI + 1) * (lI + 1) < 0        # always False

# ===== SECTION 4: DEAD CODE (never called) =====
def _lIlIlIlI(lIlI):
    _lll = lIlI ^ (lIlI >> 0x03)
    _llI = _lll & 0xFF
    return _llI ^ _DEAD1

def _IlIlIlIl(lI1l, Il1l):
    if _OPF(0):
        return lI1l ^ Il1l ^ _DEAD2
    return None

# ===== SECTION 5: XOR DECODER + ENCODED STRINGS =====
_XD  = lambda lI, Il: ''.join(chr(b ^ Il) for b in lI)
_HM  = bytes([0xE2,0xC3,0xCE,0xCE,0xCF,0xC4,0xE7,0xD9,0xCD])          # "HiddenMsg"  XOR 0xAA
_ELM = bytes([0xCF,0xC6,0xC3,0xC7,0xC3,0xC4,0xCB,0xDE,0xCF,0xCE])     # "eliminated" XOR 0xAA

# ===== SECTION 6: LAMBDA-WRAPPED MATH OPS =====
_add  = lambda lI, Il:         lI + Il
_sub  = lambda lI, Il:         lI - Il
_clmp = lambda lI, lI1, lIl: (lambda a, b, c: b if a < b else (c if a > c else a))(lI, lI1, lIl)
_pct  = lambda lI:            (lI * 0xA) // 0x64

# ===== PLAYER (all attributes name-mangled) =====
class lI1lIl:
    def __init__(lIl):
        lIl._0 = _sp(0x06)   # name
        lIl._1 = lIllI       # health
        lIl._2 = lIlIl       # armor
        lIl._3 = lIIll       # ammo
        lIl._4 = 0.0         # x
        lIl._5 = 0.0         # y
        lIl._6 = 0.0         # z
        lIl._7 = 0.0         # yaw
        lIl._8 = IlllI       # kills
        lIl._9 = IlllI       # deaths
        lIl._A = IlllI       # score

# ===== ENGINE (all attributes name-mangled) =====
class IlIl1l:
    def __init__(lIl):
        lIl._0 = IlIll       # fps
        lIl._1 = _sp(0x07)   # map
        lIl._2 = _sp(0x08)   # mode
        lIl._3 = IlIll       # tick_rate
        lIl._4 = IlllI       # frame

# ===== SECTION 7: LICENSE CHECK =====
_lIlI = lambda lI: lI == _sp(0x05)

# ===== SECTION 8: FAKE SERVER CONNECT (URL/token visible via strings tool) =====
def _IlIl():
    _url = _sp(0x04)
    _tok = _sp(0x03)
    if _OPF(1):
        return True
    return False

# ===== PRINT BANNER =====
def _lIll():
    _l = '=' * 60
    print(_l)
    print('  ' + _sp(0) + '  |  ' + _sp(1))
    print(_l)
    print('  ' + ''.join(chr(x) for x in [77,97,112]) +
          '       : ' + _sp(7))
    print('  ' + ''.join(chr(x) for x in [77,111,100,101]) +
          '      : ' + _sp(8))
    print('  ' + ''.join(chr(x) for x in [84,105,99,107,32,82,97,116,101]) +
          ' : ' + str(IlIll) + ' ' + ''.join(chr(x) for x in [72,122]))
    print(_l)

# ===== PRINT HUD =====
def _IllI(lIl: lI1lIl, lIlI: IlIl1l):
    _bH = '#' * _pct(lIl._1) + '-' * (10 - _pct(lIl._1))
    _bA = '#' * _pct(lIl._2) + '-' * (10 - _pct(lIl._2))
    print(
        '\r[' + ''.join(chr(x) for x in [70,114,97,109,101]) +
        ' %06d]  ' % lIlI._4 +
        ''.join(chr(x) for x in [70,80,83]) + ': %3d  |  ' % lIlI._0 +
        ''.join(chr(x) for x in [72,80]) + ' [%s] %3d  ' % (_bH, lIl._1) +
        ''.join(chr(x) for x in [65,82,77]) + ' [%s] %3d  |  ' % (_bA, lIl._2) +
        ''.join(chr(x) for x in [65,77,77,79]) + ': %2d/90  |  ' % lIl._3 +
        ''.join(chr(x) for x in [88,89,90]) + ': (%7.2f, %7.2f, %7.2f)  ' % (lIl._4, lIl._5, lIl._6) +
        ''.join(chr(x) for x in [89,65,87]) + ': %6.1f  |  ' % lIl._7 +
        ''.join(chr(x) for x in [75,47,68]) + ': %d/%d  ' % (lIl._8, lIl._9) +
        ''.join(chr(x) for x in [83,67,79,82,69]) + ': %d' % lIl._A,
        end='', flush=True
    )

# ===== SIMULATE TICK — returns True on player death =====
def _lIlIl(lIl: lI1lIl, lIlI: IlIl1l):
    lIlI._4 = _add(lIlI._4, 1)

    if _OPT(lIl._4, lIl._5):           # opaque True — always updates
        lIl._4 += _r.uniform(-2.5, 2.5)
        lIl._5 += _r.uniform(-2.5, 2.5)
        lIl._6 += _r.uniform(-0.5, 0.5)
        lIl._7  = (lIl._7 + _r.uniform(-15, 15)) % 360

    lIlI._0 = _clmp(_add(lIlI._0, _r.randint(-3, 3)), 20, 144)

    if _r.random() < (8 * 0.01):
        lIl._1 = max(0, _sub(lIl._1, _r.randint(5, 35)))

    if _r.random() < (4 * 0.01):
        lIl._1 = _clmp(_add(lIl._1, _r.randint(10, 25)), 0, lIllI)
        lIl._2 = _clmp(_add(lIl._2, _r.randint(5,  15)), 0, lIllI)

    if _r.random() < (15 * 0.01) and lIl._3 > 0:
        lIl._3 = _sub(lIl._3, 1)

    if lIl._3 == 0:
        lIl._3 = lIIll

    if _r.random() < (3 * 0.01):
        lIl._8 = _add(lIl._8, 1)
        lIl._A = _add(lIl._A, 100)

    return lIl._1 == 0

# ===== MATCH STATS =====
def _IIll(lIl: lI1lIl):
    print('\n\n' + '=' * 60)
    print('  ' + ''.join(chr(x) for x in [77,65,84,67,72,32,79,86,69,82,32,45,45,32,70,73,78,65,76,32,83,84,65,84,83]))
    print('=' * 60)
    print('  ' + ''.join(chr(x) for x in [80,108,97,121,101,114]) + ' : ' + lIl._0)
    print('  ' + ''.join(chr(x) for x in [75,105,108,108,115])    + '  : ' + str(lIl._8))
    print('  ' + ''.join(chr(x) for x in [68,101,97,116,104,115]) + ' : ' + str(lIl._9))
    print('  ' + ''.join(chr(x) for x in [75,47,68])              + '    : %.2f' % (lIl._8 / max(1, lIl._9)))
    print('  ' + ''.join(chr(x) for x in [83,99,111,114,101])     + '  : ' + str(lIl._A))
    print('=' * 60)
    print('  ' + ''.join(chr(x) for x in [68,101,98,117,103])     + '  : ' + _XD(_HM, 0xAA) + ' = ' + _sp(2))
    print('=' * 60)

# ===== MAIN — control flow flattening via state machine =====
def _lIlII():
    _ST  = 0
    _lIl = None
    _IlI = None
    _fr  = 0

    while _OPT(1, 1):       # opaque True — the real exit is `break` in state 5
        if _ST == 0:
            _lIll()
            print()
            if not _lIlI(_sp(5)):
                print(''.join(chr(x) for x in [76,105,99,101,110,115,101,32,99,104,101,99,107,32,102,97,105,108,101,100,46]))
                _sys.exit(1)
            _IlIl()
            _lIl = lI1lIl()
            _IlI = IlIl1l()
            _ST  = 1

        elif _ST == 1:
            print('  ' + ''.join(chr(x) for x in [67,111,110,110,101,99,116,105,110,103,32,116,111,32,109,97,116,99,104,32,115,101,114,118,101,114,46,46,46]))
            _t.sleep(0.8)
            print('  ' + ''.join(chr(x) for x in [76,111,97,100,105,110,103,32,109,97,112,58,32]) + _sp(7))
            _t.sleep(0.5)
            exec(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))
            print()
            _t.sleep(0.3)
            _ST = 2

        elif _ST == 2:
            if _fr >= 500:
                _ST = 4
                continue
            _dead = _lIlIl(_lIl, _IlI)
            _IllI(_lIl, _IlI)
            _t.sleep(0.05)
            _fr += 1
            if _dead:
                _ST = 3

        elif _ST == 3:
            _lIl._9 = _add(_lIl._9, 1)
            _lIl._1 = lIllI
            _lIl._2 = 50
            _lIl._3 = lIIll
            print('\n  *** ' + _lIl._0 + ' was ' + _XD(_ELM, 0xAA) + '! ' +
                  ''.join(chr(x) for x in [82,101,115,112,97,119,110,105,110,103,46,46,46]) + ' ***')
            _ST = 2

        elif _ST == 4:
            _IIll(_lIl)
            _ST = 5

        elif _ST == 5:
            break

if __name__ == ''.join(chr(x) for x in [95,95,109,97,105,110,95,95]):
    _lIlII()
