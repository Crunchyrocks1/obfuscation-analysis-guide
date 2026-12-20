> **Level 6 of 7 — Expert**
> You should have completed Level 5 first. You need the recovered source file from pyinstxtractor + Pylingual.

# Level 6 — Full Reversal: Obfuscated to Clean Code

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 5](level-5.md) &nbsp;|&nbsp; Level 6 &nbsp;|&nbsp; [Level 7 →](level-7.md) &nbsp;|&nbsp; [Tools Reference](tools.md)

---

**You will learn:**
- How to work through an entire obfuscated file from top to bottom
- How to decode inline chr arrays that did not go through the string pool
- How to rename a class that uses numeric attribute names (`_0`, `_1`, `_A`)
- How to unflatten a full state machine into a plain readable function
- What game_sim.py actually does when every layer is stripped

**Time:** About 30–40 minutes

**What you need:** The recovered `game_sim.py` source from Level 5 (pyinstxtractor → Pylingual Patch Python)

---

## The Starting Point

This is the full file as it comes out of Pylingual. It is 226 lines. The sections are marked with comments in the original — use those as your guide. Work through them in order, one at a time.

```
Imports        lines 1–4
Section 1      String pool — lines 8–19
Section 2      Name-mangled constants — lines 22–28
Section 3      Opaque predicates — lines 31–32
Section 4      Dead code — lines 35–43
Section 5      XOR decoder + encoded strings — lines 46–48
Section 6      Lambda math ops — lines 51–54
Section 7      Player class — lines 57–69
Section 8      Engine class — lines 72–78
Section 9      License check — line 81
Section 10     Fake server connect — lines 84–89
Section 11     Print banner — lines 92–103
Section 12     Print HUD — lines 106–121
Section 13     Simulate tick — lines 124–152
Section 14     Match stats — lines 155–166
Section 15     Main function — lines 169–225
```

---

## Imports

**Obfuscated:**
```python
import time as _t
import random as _r
import sys as _sys
```

**What this is:** The three imports have been given underscore aliases to make them look like private internal variables. At a glance `_t` doesn't read as `time`.

**What to do:** Rename the aliases back to the real module names. Then find and replace every use in the file.

```
_t.sleep   → time.sleep
_r.random  → random.random
_r.uniform → random.uniform
_r.randint → random.randint
_sys.exit  → sys.exit
```

**Clean:**
```python
import time
import random
import sys
```

---

## Section 1 — String Pool (lines 8–19)

**Obfuscated:**
```python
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
```

**What this is:** A list of 9 chr-encoded strings. The lookup function `_sp(N)` returns entry N. Every string in the program lives here — none appear as plain text.

**Decoded index table** (from Level 5):

| Index | Decoded string | What it is |
|-------|---------------|------------|
| 0 | `GameSim v1.3.37` | Version string |
| 1 | `BUILD-2024-ALPHA-X` | Build ID |
| 2 | `FLAG{str1ngs_4r3_3asy}` | Hidden flag |
| 3 | `hunter2_internal_debug` | Debug credential |
| 4 | `http://gameserver.internal/api/v2/auth` | Auth URL |
| 5 | `XXXX-1337-BEEF-DEAD-C0DE` | License key |
| 6 | `Player1` | Default player name |
| 7 | `de_warehouse` | Map name |
| 8 | `deathmatch` | Game mode |

**What to do:**
1. Delete the entire `_SP = [...]` block
2. Delete the `_sp = lambda` line
3. Search the file for every `_sp(N)` and replace it with the decoded string from the table
4. Replace the whole list with named constants so the values are readable throughout the file

**Clean:**
```python
VERSION     = "GameSim v1.3.37"
BUILD       = "BUILD-2024-ALPHA-X"
FLAG        = "FLAG{str1ngs_4r3_3asy}"
DEBUG_CRED  = "hunter2_internal_debug"
AUTH_URL    = "http://gameserver.internal/api/v2/auth"
LICENSE_KEY = "XXXX-1337-BEEF-DEAD-C0DE"
PLAYER_NAME = "Player1"
MAP_NAME    = "de_warehouse"
GAME_MODE   = "deathmatch"
```

---

## Section 2 — Name-Mangled Constants (lines 22–28)

**Obfuscated:**
```python
lIllI  = 0x64        # 100
lIlIl  = 0x4B        # 75
lIIll  = 0x1E        # 30
IlllI  = 0b00000000  # 0
IlIll  = 0b01000000  # 64
_DEAD1 = 0xDEAD
_DEAD2 = 0xC0FFEE
```

**What this is:** Seven constants with names made entirely of I, l, and 1 characters — deliberately unreadable. The values are written in hex (`0x`) and binary (`0b`) to hide what they are at a glance.

**Convert each one:**

| Obfuscated name | Value | What it is |
|-----------------|-------|-----------|
| `lIllI` | `0x64` = 100 | Max HP |
| `lIlIl` | `0x4B` = 75 | Starting armor |
| `lIIll` | `0x1E` = 30 | Starting ammo |
| `IlllI` | `0b00000000` = 0 | Zero — used to initialize kills, deaths, score |
| `IlIll` | `0b01000000` = 64 | FPS / tick rate |
| `_DEAD1` | `0xDEAD` = 57005 | Dead — only used in dead functions |
| `_DEAD2` | `0xC0FFEE` = 12648430 | Dead — only used in dead functions |

`_DEAD1` and `_DEAD2` are only referenced inside the two functions from Section 4. When you delete those functions, delete these two lines too.

**Clean:**
```python
MAX_HP      = 100
START_ARMOR = 75
START_AMMO  = 30
TICK_RATE   = 64
```

> `IlllI` (zero) only appears as an initializer. After substituting in the classes you can write `0` directly — no named constant needed.

---

## Section 3 — Opaque Predicates (lines 31–32)

**Obfuscated:**
```python
_OPT = lambda lI, Il: ((lI * lI) + (Il * Il)) >= 0   # always True
_OPF = lambda lI:     (lI + 1) * (lI + 1) < 0        # always False
```

**What this is:** Two lambdas used as fake conditions. Sum of squares is never negative → `_OPT` always returns True. A squared number is never negative → `_OPF` always returns False. They exist to wrap real code in fake-looking decision points.

**Verify in Python:**
```bash
python -c "print(((3*3)+(4*4)) >= 0)"   # True
python -c "print(((0+1)*(0+1)) < 0)"    # False
```

**What to do:**

| Where used | What to do |
|-----------|-----------|
| `if _OPT(...):` | Strip the `if` wrapper — keep the indented body, delete `else: pass` if present |
| `if _OPF(...):` | Delete the entire block including the body — it never runs |
| `while _OPT(1, 1):` | The main loop — real exit is `break`. Replace with `while True:` |

Delete both lambda lines after substituting.

**Example — before:**
```python
if _OPT(lIl._4, lIl._5):
    lIl._4 += _r.uniform(-2.5, 2.5)
    lIl._5 += _r.uniform(-2.5, 2.5)
```

**Example — after:**
```python
player.x += random.uniform(-2.5, 2.5)
player.y += random.uniform(-2.5, 2.5)
```

---

## Section 4 — Dead Code (lines 35–43)

**Obfuscated:**
```python
def _lIlIlIlI(lIlI):
    _lll = lIlI ^ (lIlI >> 0x03)
    _llI = _lll & 0xFF
    return _llI ^ _DEAD1

def _IlIlIlIl(lI1l, Il1l):
    if _OPF(0):
        return lI1l ^ Il1l ^ _DEAD2
    return None
```

**What this is:** Two functions that look important but are never called anywhere. The second one uses `_OPF(0)` as its condition — which is always False — so it always returns `None` regardless of input.

**How to verify they are dead:** Search the file for `_lIlIlIlI` and `_IlIlIlIl`. Each name appears only once — in its own definition line. Zero callers.

**What to do:** Delete both functions entirely. Then delete `_DEAD1` and `_DEAD2` from Section 2.

---

## Section 5 — XOR Decoder + Encoded Strings (lines 46–48)

**Obfuscated:**
```python
_XD  = lambda lI, Il: ''.join(chr(b ^ Il) for b in lI)
_HM  = bytes([0xE2,0xC3,0xCE,0xCE,0xCF,0xC4,0xE7,0xD9,0xCD])
_ELM = bytes([0xCF,0xC6,0xC3,0xC7,0xC3,0xC4,0xCB,0xDE,0xCF,0xCE])
```

**What this is:**
- `_XD` is the decode function — XOR each byte with the key and convert to a character
- `_HM` is `"HiddenMsg"` encoded with key `0xAA`
- `_ELM` is `"eliminated"` encoded with key `0xAA`

**Decode:**
```bash
python -c "k=0xAA; print(''.join(chr(b^k) for b in [0xE2,0xC3,0xCE,0xCE,0xCF,0xC4,0xE7,0xD9,0xCD]))"
# HiddenMsg

python -c "k=0xAA; print(''.join(chr(b^k) for b in [0xCF,0xC6,0xC3,0xC7,0xC3,0xC4,0xCB,0xDE,0xCF,0xCE]))"
# eliminated
```

**What to do:**
1. Find every `_XD(_HM, 0xAA)` in the file → replace with `HIDDEN_MSG`
2. Find every `_XD(_ELM, 0xAA)` in the file → replace with `ELIMINATED`
3. Delete `_XD`, `_HM`, `_ELM`

**Clean — add with the other constants:**
```python
HIDDEN_MSG = "HiddenMsg"
ELIMINATED = "eliminated"
```

---

## Section 6 — Lambda Math Ops (lines 51–54)

**Obfuscated:**
```python
_add  = lambda lI, Il:         lI + Il
_sub  = lambda lI, Il:         lI - Il
_clmp = lambda lI, lI1, lIl: (lambda a, b, c: b if a < b else (c if a > c else a))(lI, lI1, lIl)
_pct  = lambda lI:            (lI * 0xA) // 0x64
```

**What this is:** Four lambdas wrapping basic operations. `_add` and `_sub` are literally just `+` and `-`. `_clmp` keeps a value between a min and max. `_pct` converts a value to a 0–10 range for the HUD bar.

**Decode `_clmp`:** The inner lambda is called immediately with the same three arguments. Reading it: if `value < min` return `min`, if `value > max` return `max`, otherwise return `value`. That is `max(lo, min(hi, value))`.

**Decode `_pct`:** `(value * 0xA) // 0x64` = `(value * 10) // 100` = `value // 10`. Returns how many of 10 segments to fill in a progress bar.

**What to do:** Delete all four lines. Replace every use inline:

```
_add(a, b)         →  a + b
_sub(a, b)         →  a - b
_clmp(v, lo, hi)   →  max(lo, min(hi, v))
_pct(v)            →  v // 10
```

---

## Section 7 — Player Class (lines 57–69)

**Obfuscated:**
```python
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
```

**What this is:** The player class. Three layers of obfuscation hit at once:
1. The class name `lI1lIl` is unreadable
2. The first parameter is `lIl` instead of `self` — this is legal Python but very unusual
3. Every attribute is named with a number or hex digit (`_0` through `_A`) instead of a word

The comments in the original source are your map. The obfuscator left them in. Use them.

**Rename map:**

| Old attribute | Decoded value | New attribute |
|--------------|--------------|---------------|
| `lIl._0 = _sp(0x06)` | `"Player1"` | `self.name = PLAYER_NAME` |
| `lIl._1 = lIllI` | `100` | `self.hp = MAX_HP` |
| `lIl._2 = lIlIl` | `75` | `self.armor = START_ARMOR` |
| `lIl._3 = lIIll` | `30` | `self.ammo = START_AMMO` |
| `lIl._4 = 0.0` | — | `self.x = 0.0` |
| `lIl._5 = 0.0` | — | `self.y = 0.0` |
| `lIl._6 = 0.0` | — | `self.z = 0.0` |
| `lIl._7 = 0.0` | — | `self.yaw = 0.0` |
| `lIl._8 = IlllI` | `0` | `self.kills = 0` |
| `lIl._9 = IlllI` | `0` | `self.deaths = 0` |
| `lIl._A = IlllI` | `0` | `self.score = 0` |

> Every place in the rest of the file that accesses `._0`, `._1`, `._A`, etc. on a player object must be updated too. The rename applies everywhere, not just inside `__init__`.

**Clean:**
```python
class Player:
    def __init__(self):
        self.name   = PLAYER_NAME
        self.hp     = MAX_HP
        self.armor  = START_ARMOR
        self.ammo   = START_AMMO
        self.x      = 0.0
        self.y      = 0.0
        self.z      = 0.0
        self.yaw    = 0.0
        self.kills  = 0
        self.deaths = 0
        self.score  = 0
```

---

## Section 8 — Engine Class (lines 72–78)

**Obfuscated:**
```python
class IlIl1l:
    def __init__(lIl):
        lIl._0 = IlIll       # fps
        lIl._1 = _sp(0x07)   # map
        lIl._2 = _sp(0x08)   # mode
        lIl._3 = IlIll       # tick_rate
        lIl._4 = IlllI       # frame
```

**What this is:** The game engine/session class. Same pattern as Player: mangled class name, `lIl` instead of `self`, numeric attribute names.

**Rename map:**

| Old attribute | Decoded value | New attribute |
|--------------|--------------|---------------|
| `lIl._0 = IlIll` | `64` | `self.fps = TICK_RATE` |
| `lIl._1 = _sp(0x07)` | `"de_warehouse"` | `self.map = MAP_NAME` |
| `lIl._2 = _sp(0x08)` | `"deathmatch"` | `self.mode = GAME_MODE` |
| `lIl._3 = IlIll` | `64` | `self.tick_rate = TICK_RATE` |
| `lIl._4 = IlllI` | `0` | `self.frame = 0` |

**Clean:**
```python
class Engine:
    def __init__(self):
        self.fps       = TICK_RATE
        self.map       = MAP_NAME
        self.mode      = GAME_MODE
        self.tick_rate = TICK_RATE
        self.frame     = 0
```

---

## Section 9 — License Check (line 81)

**Obfuscated:**
```python
_lIlI = lambda lI: lI == _sp(0x05)
```

**What this is:** A one-line lambda that checks whether its input equals the license key (`_sp(5)` = `"XXXX-1337-BEEF-DEAD-C0DE"`). In the main function it is called as `_lIlI(_sp(5))` — it passes the license key to itself, so the check always passes.

**Clean:**
```python
def check_license(key):
    return key == LICENSE_KEY
```

---

## Section 10 — Fake Server Connect (lines 84–89)

**Obfuscated:**
```python
def _IlIl():
    _url = _sp(0x04)
    _tok = _sp(0x03)
    if _OPF(1):
        return True
    return False
```

**What this is:** A function that looks like it connects to a server and returns success or failure. But `_OPF(1)` is always False — the `return True` branch can never be reached. The function always returns False.

**What this reveals:** The auth URL and debug credential are loaded into local variables and then not used. The network call was disabled using an opaque predicate. This is a common pattern in malware — the live connection is activated by switching the predicate.

**Clean:**
```python
def connect_to_server():
    url   = AUTH_URL       # http://gameserver.internal/api/v2/auth
    token = DEBUG_CRED     # hunter2_internal_debug
    return False           # network call disabled (opaque predicate blocked it)
```

---

## Section 11 — Print Banner (lines 92–103)

**Obfuscated:**
```python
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
```

**What this is:** Prints a startup banner. The labels "Map", "Mode", "Tick Rate", and "Hz" are inline chr arrays — they did not go through the string pool, so they were not decoded in the pool step. This is the second place inline chr arrays hide: scattered through function bodies instead of the pool.

**Decode the inline chr arrays here:**
```bash
python -c "print(''.join(chr(x) for x in [77,97,112]))"
# Map

python -c "print(''.join(chr(x) for x in [77,111,100,101]))"
# Mode

python -c "print(''.join(chr(x) for x in [84,105,99,107,32,82,97,116,101]))"
# Tick Rate

python -c "print(''.join(chr(x) for x in [72,122]))"
# Hz
```

**Clean:**
```python
def print_banner():
    line = '=' * 60
    print(line)
    print('  ' + VERSION + '  |  ' + BUILD)
    print(line)
    print('  Map       : ' + MAP_NAME)
    print('  Mode      : ' + GAME_MODE)
    print('  Tick Rate : ' + str(TICK_RATE) + ' Hz')
    print(line)
```

---

## Section 12 — Print HUD (lines 106–121)

**Obfuscated:**
```python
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
```

**What this is:** A HUD line printed to the terminal using `\r` to overwrite itself every frame. Every label is an inline chr array. The `_pct` lambda turns HP and armor into a 0–10 count for the bar segments.

**Decode the inline chr arrays:**
```bash
python -c "print(''.join(chr(x) for x in [70,114,97,109,101]))"           # Frame
python -c "print(''.join(chr(x) for x in [70,80,83]))"                    # FPS
python -c "print(''.join(chr(x) for x in [72,80]))"                       # HP
python -c "print(''.join(chr(x) for x in [65,82,77]))"                    # ARM
python -c "print(''.join(chr(x) for x in [65,77,77,79]))"                 # AMMO
python -c "print(''.join(chr(x) for x in [88,89,90]))"                    # XYZ
python -c "print(''.join(chr(x) for x in [89,65,87]))"                    # YAW
python -c "print(''.join(chr(x) for x in [75,47,68]))"                    # K/D
python -c "print(''.join(chr(x) for x in [83,67,79,82,69]))"              # SCORE
```

**Decode `_pct(lIl._1)`:** `_pct(v)` = `v // 10`. With `lIl._1` = `player.hp`, this gives how many `#` segments to show out of 10.

**Clean:**
```python
def print_hud(player, engine):
    hp_bar    = '#' * (player.hp    // 10) + '-' * (10 - player.hp    // 10)
    armor_bar = '#' * (player.armor // 10) + '-' * (10 - player.armor // 10)
    print(
        '\r[Frame %06d]  FPS: %3d  |  HP [%s] %3d  ARM [%s] %3d  |  '
        'AMMO: %2d/90  |  XYZ: (%7.2f, %7.2f, %7.2f)  '
        'YAW: %6.1f  |  K/D: %d/%d  SCORE: %d'
        % (engine.frame, engine.fps,
           hp_bar, player.hp, armor_bar, player.armor,
           player.ammo, player.x, player.y, player.z, player.yaw,
           player.kills, player.deaths, player.score),
        end='', flush=True
    )
```

---

## Section 13 — Simulate Tick (lines 124–152)

**Obfuscated:**
```python
def _lIlIl(lIl: lI1lIl, lIlI: IlIl1l):
    lIlI._4 = _add(lIlI._4, 1)

    if _OPT(lIl._4, lIl._5):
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
```

**What this is:** One game simulation step — called once per frame. It moves the player, fluctuates FPS, applies damage, handles healing, uses ammo, reloads when empty, scores kills, and returns True if the player's HP hit zero this tick.

**What to do, line by line:**

| Obfuscated line | What to do | Clean result |
|----------------|-----------|-------------|
| `lIlI._4 = _add(lIlI._4, 1)` | Rename + inline `_add` | `engine.frame += 1` |
| `if _OPT(lIl._4, lIl._5):` | Strip opaque True wrapper — keep body | _(remove the if, keep the 4 lines inside)_ |
| `lIlI._0 = _clmp(_add(lIlI._0, _r.randint(-3,3)), 20, 144)` | Rename + inline `_add` and `_clmp` | `engine.fps = max(20, min(144, engine.fps + random.randint(-3, 3)))` |
| `if _r.random() < (8 * 0.01):` | Simplify the constant | `if random.random() < 0.08:` |
| `lIl._1 = max(0, _sub(lIl._1, _r.randint(5,35)))` | Rename + inline `_sub` | `player.hp = max(0, player.hp - random.randint(5, 35))` |
| `lIl._1 = _clmp(_add(lIl._1, ...), 0, lIllI)` | Rename + inline, `lIllI` = `MAX_HP` | `player.hp = max(0, min(MAX_HP, player.hp + random.randint(10, 25)))` |
| `lIl._3 = _sub(lIl._3, 1)` | Rename + inline | `player.ammo -= 1` |
| `lIl._3 = lIIll` | Rename, `lIIll` = `START_AMMO` | `player.ammo = START_AMMO` |
| `return lIl._1 == 0` | Rename | `return player.hp == 0` |

**Clean:**
```python
def simulate_tick(player, engine):
    engine.frame += 1

    # Move player randomly each tick
    player.x   += random.uniform(-2.5, 2.5)
    player.y   += random.uniform(-2.5, 2.5)
    player.z   += random.uniform(-0.5, 0.5)
    player.yaw  = (player.yaw + random.uniform(-15, 15)) % 360

    # Fluctuate FPS between 20 and 144
    engine.fps = max(20, min(144, engine.fps + random.randint(-3, 3)))

    # 8% chance: take damage
    if random.random() < 0.08:
        player.hp = max(0, player.hp - random.randint(5, 35))

    # 4% chance: heal and gain armor
    if random.random() < 0.04:
        player.hp    = max(0, min(MAX_HP, player.hp    + random.randint(10, 25)))
        player.armor = max(0, min(MAX_HP, player.armor + random.randint(5,  15)))

    # 15% chance: use one round of ammo
    if random.random() < 0.15 and player.ammo > 0:
        player.ammo -= 1

    # Reload when empty
    if player.ammo == 0:
        player.ammo = START_AMMO

    # 3% chance: score a kill
    if random.random() < 0.03:
        player.kills += 1
        player.score += 100

    return player.hp == 0
```

---

## Section 14 — Match Stats (lines 155–166)

**Obfuscated:**
```python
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
```

**What this is:** End-of-match stats printer. Every label is an inline chr array. The last line prints `Debug  : HiddenMsg = FLAG{str1ngs_4r3_3asy}` — the flag appears in the program's visible output.

**Decode the inline chr arrays:**
```bash
python -c "print(''.join(chr(x) for x in [77,65,84,67,72,32,79,86,69,82,32,45,45,32,70,73,78,65,76,32,83,84,65,84,83]))"
# MATCH OVER -- FINAL STATS

python -c "print(''.join(chr(x) for x in [80,108,97,121,101,114]))"   # Player
python -c "print(''.join(chr(x) for x in [75,105,108,108,115]))"      # Kills
python -c "print(''.join(chr(x) for x in [68,101,97,116,104,115]))"   # Deaths
python -c "print(''.join(chr(x) for x in [75,47,68]))"                # K/D
python -c "print(''.join(chr(x) for x in [83,99,111,114,101]))"       # Score
python -c "print(''.join(chr(x) for x in [68,101,98,117,103]))"       # Debug
```

**Clean:**
```python
def print_match_stats(player):
    print('\n\n' + '=' * 60)
    print('  MATCH OVER -- FINAL STATS')
    print('=' * 60)
    print('  Player : ' + player.name)
    print('  Kills  : ' + str(player.kills))
    print('  Deaths : ' + str(player.deaths))
    print('  K/D    : %.2f' % (player.kills / max(1, player.deaths)))
    print('  Score  : ' + str(player.score))
    print('=' * 60)
    print('  Debug  : ' + HIDDEN_MSG + ' = ' + FLAG)
    print('=' * 60)
```

---

## Section 15 — Main Function (lines 169–225)

This is the most obfuscated section. It uses both control flow flattening and opaque predicates at the same time.

**Obfuscated:**
```python
def _lIlII():
    _ST  = 0
    _lIl = None
    _IlI = None
    _fr  = 0

    while _OPT(1, 1):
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
```

**Step 1 — Map every state.**

The state machine has six states. Read each one and write down what it does in plain words:

| State | What it does | Next state |
|-------|-------------|-----------|
| 0 | Print banner, check license, connect, create player + engine | → 1 |
| 1 | Print "Connecting..." messages, run the exec payload | → 2 |
| 2 | Main game loop — run tick, print HUD. At 500 frames stop. If dead, respawn | → 3 or 4 |
| 3 | Player died — increment deaths, reset HP/armor/ammo, print elimination message | → 2 |
| 4 | Print final match stats | → 5 |
| 5 | `break` — exit the loop |

**Step 2 — Decode the inline chr arrays in the state machine.**

```bash
python -c "print(''.join(chr(x) for x in [76,105,99,101,110,115,101,32,99,104,101,99,107,32,102,97,105,108,101,100,46]))"
# License check failed.

python -c "print(''.join(chr(x) for x in [67,111,110,110,101,99,116,105,110,103,32,116,111,32,109,97,116,99,104,32,115,101,114,118,101,114,46,46,46]))"
# Connecting to match server...

python -c "print(''.join(chr(x) for x in [76,111,97,100,105,110,103,32,109,97,112,58,32]))"
# Loading map: 

python -c "print(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))"
# print('  GO!')   ← the exec payload

python -c "print(''.join(chr(x) for x in [82,101,115,112,97,119,110,105,110,103,46,46,46]))"
# Respawning...

python -c "print(''.join(chr(x) for x in [95,95,109,97,105,110,95,95]))"
# __main__
```

**Step 3 — Write the states in order as plain code.**

Each state becomes a block of normal code. The state variable and all `_ST = N` lines are removed — they were only needed to route between blocks in the loop.

**Clean:**
```python
def main():
    # State 0 — startup
    print_banner()
    print()
    if not check_license(LICENSE_KEY):
        print('License check failed.')
        sys.exit(1)
    connect_to_server()
    player = Player()
    engine = Engine()

    # State 1 — connecting
    print('  Connecting to match server...')
    time.sleep(0.8)
    print('  Loading map: ' + engine.map)
    time.sleep(0.5)
    print('  GO!')
    print()
    time.sleep(0.3)

    # State 2 — game loop (state 3 inlined as the respawn block)
    frame = 0
    while True:
        if frame >= 500:
            break
        dead = simulate_tick(player, engine)
        print_hud(player, engine)
        time.sleep(0.05)
        frame += 1
        if dead:
            # State 3 — respawn
            player.deaths += 1
            player.hp     = MAX_HP
            player.armor  = 50
            player.ammo   = START_AMMO
            print('\n  *** ' + player.name + ' was eliminated! Respawning... ***')

    # State 4 — end of match
    print_match_stats(player)


if __name__ == '__main__':
    main()
```

**Before:** 57 lines of state machine. **After:** 30 lines of plain Python.

---

## The Complete Clean File

This is the entire file after all layers are stripped. 226 obfuscated lines → 128 clean lines.

```python
import time
import random
import sys

VERSION     = "GameSim v1.3.37"
BUILD       = "BUILD-2024-ALPHA-X"
FLAG        = "FLAG{str1ngs_4r3_3asy}"
DEBUG_CRED  = "hunter2_internal_debug"
AUTH_URL    = "http://gameserver.internal/api/v2/auth"
LICENSE_KEY = "XXXX-1337-BEEF-DEAD-C0DE"
PLAYER_NAME = "Player1"
MAP_NAME    = "de_warehouse"
GAME_MODE   = "deathmatch"

MAX_HP      = 100
START_ARMOR = 75
START_AMMO  = 30
TICK_RATE   = 64

HIDDEN_MSG  = "HiddenMsg"
ELIMINATED  = "eliminated"


class Player:
    def __init__(self):
        self.name   = PLAYER_NAME
        self.hp     = MAX_HP
        self.armor  = START_ARMOR
        self.ammo   = START_AMMO
        self.x      = 0.0
        self.y      = 0.0
        self.z      = 0.0
        self.yaw    = 0.0
        self.kills  = 0
        self.deaths = 0
        self.score  = 0


class Engine:
    def __init__(self):
        self.fps       = TICK_RATE
        self.map       = MAP_NAME
        self.mode      = GAME_MODE
        self.tick_rate = TICK_RATE
        self.frame     = 0


def check_license(key):
    return key == LICENSE_KEY


def connect_to_server():
    url   = AUTH_URL       # http://gameserver.internal/api/v2/auth
    token = DEBUG_CRED     # hunter2_internal_debug
    return False           # network call disabled (opaque predicate blocked it)


def print_banner():
    line = '=' * 60
    print(line)
    print('  ' + VERSION + '  |  ' + BUILD)
    print(line)
    print('  Map       : ' + MAP_NAME)
    print('  Mode      : ' + GAME_MODE)
    print('  Tick Rate : ' + str(TICK_RATE) + ' Hz')
    print(line)


def print_hud(player, engine):
    hp_bar    = '#' * (player.hp    // 10) + '-' * (10 - player.hp    // 10)
    armor_bar = '#' * (player.armor // 10) + '-' * (10 - player.armor // 10)
    print(
        '\r[Frame %06d]  FPS: %3d  |  HP [%s] %3d  ARM [%s] %3d  |  '
        'AMMO: %2d/90  |  XYZ: (%7.2f, %7.2f, %7.2f)  '
        'YAW: %6.1f  |  K/D: %d/%d  SCORE: %d'
        % (engine.frame, engine.fps,
           hp_bar, player.hp, armor_bar, player.armor,
           player.ammo, player.x, player.y, player.z, player.yaw,
           player.kills, player.deaths, player.score),
        end='', flush=True
    )


def simulate_tick(player, engine):
    engine.frame += 1

    # Move player randomly each tick
    player.x   += random.uniform(-2.5, 2.5)
    player.y   += random.uniform(-2.5, 2.5)
    player.z   += random.uniform(-0.5, 0.5)
    player.yaw  = (player.yaw + random.uniform(-15, 15)) % 360

    # Fluctuate FPS between 20 and 144
    engine.fps = max(20, min(144, engine.fps + random.randint(-3, 3)))

    # 8% chance: take damage
    if random.random() < 0.08:
        player.hp = max(0, player.hp - random.randint(5, 35))

    # 4% chance: heal and gain armor
    if random.random() < 0.04:
        player.hp    = max(0, min(MAX_HP, player.hp    + random.randint(10, 25)))
        player.armor = max(0, min(MAX_HP, player.armor + random.randint(5,  15)))

    # 15% chance: use one round of ammo
    if random.random() < 0.15 and player.ammo > 0:
        player.ammo -= 1

    # Reload when empty
    if player.ammo == 0:
        player.ammo = START_AMMO

    # 3% chance: score a kill
    if random.random() < 0.03:
        player.kills += 1
        player.score += 100

    return player.hp == 0


def print_match_stats(player):
    print('\n\n' + '=' * 60)
    print('  MATCH OVER -- FINAL STATS')
    print('=' * 60)
    print('  Player : ' + player.name)
    print('  Kills  : ' + str(player.kills))
    print('  Deaths : ' + str(player.deaths))
    print('  K/D    : %.2f' % (player.kills / max(1, player.deaths)))
    print('  Score  : ' + str(player.score))
    print('=' * 60)
    print('  Debug  : ' + HIDDEN_MSG + ' = ' + FLAG)
    print('=' * 60)


def main():
    print_banner()
    print()
    if not check_license(LICENSE_KEY):
        print('License check failed.')
        sys.exit(1)
    connect_to_server()
    player = Player()
    engine = Engine()

    print('  Connecting to match server...')
    time.sleep(0.8)
    print('  Loading map: ' + engine.map)
    time.sleep(0.5)
    print('  GO!')
    print()
    time.sleep(0.3)

    frame = 0
    while True:
        if frame >= 500:
            break
        dead = simulate_tick(player, engine)
        print_hud(player, engine)
        time.sleep(0.05)
        frame += 1
        if dead:
            player.deaths += 1
            player.hp     = MAX_HP
            player.armor  = 50
            player.ammo   = START_AMMO
            print('\n  *** ' + player.name + ' was eliminated! Respawning... ***')

    print_match_stats(player)


if __name__ == '__main__':
    main()
```

---

## You Learned

- Inline chr arrays appear in two places — the string pool AND scattered through function bodies. Search the whole file for `chr(x) for x in` to find all of them.
- `self` can be replaced with any parameter name in Python — `lIl` was used instead to make class bodies unreadable
- Numeric attribute names (`_0` through `_A`) hide what each attribute is — the comments in the original were your map; always read the comments even when names are unreadable
- The opaque True wrapper `if _OPT(...):` around movement meant the movement always happened — once stripped, those four lines just run directly
- State machines have one entry point (state 0) and one exit (the break) — always read cases in state number order
- State 3 (respawn) loops back to state 2 (game loop) — this became an `if dead:` block inside the loop, not a separate section
- The `exec()` payload was hiding in state 1 — always decode exec contents before running anything
- 226 obfuscated lines became 128 clean lines — less than 60% of the original size

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 5](level-5.md) &nbsp;|&nbsp; Level 6 &nbsp;|&nbsp; [Level 7 →](level-7.md) &nbsp;|&nbsp; [Tools Reference](tools.md)

---

[References](references.md)
