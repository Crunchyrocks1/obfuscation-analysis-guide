> **Level 8 of 8 — Expert**
> You should have completed Level 7 first.

# Level 8 — Understanding Logic from Bytecode

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 7](level-7.md) &nbsp;|&nbsp; Level 8 &nbsp;|&nbsp; [Tools Reference](tools.md) &nbsp;|&nbsp; [Bytecode Value Meanings](bytecode-values.md)

---

**You will learn:**
- How to track the stack and read a function instruction by instruction
- How to recognise if blocks, loops, and function calls in bytecode
- How to read individual function and lambda blocks
- How to read class `__init__` blocks and recover attribute names
- How to read a state machine from bytecode
- How to produce a complete clean version of the full program

**Time:** About 25–35 minutes

**What you need:** `reversed.txt` from Level 7, and the variable/string map you built in Level 7 Passes 1–2

---

## Step 1 — Pass 3: Reading Function Logic

### The technique: stack tracking

Python's bytecode is a stack machine. Think of the stack as a scratchpad tray — instructions put values on it and take values off it.

| What the instruction does | Stack effect |
|--------------------------|-------------|
| `LOAD_*` anything | Push 1 item onto the tray |
| `BINARY_OP` | Pop 2, push 1 (the result) |
| `COMPARE_OP` | Pop 2, push 1 (True or False) |
| `CALL N` | Pop N arguments + the function, push 1 (the return value) |
| `STORE_*` anything | Pop 1 item off the tray and save it |
| `POP_TOP` | Pop 1 and throw it away |
| `RETURN_VALUE` | Pop 1 and return it |

**To read any function block:**
1. Work line by line, noting what each LOAD puts on the stack
2. When you hit a CALL, the last N things on the stack are its arguments
3. When you hit a STORE, the top of the stack becomes a named variable
4. When you hit a jump, you have found an `if` or loop — trace both branches

### Recognising common patterns

**Function call with arguments:**
```
LOAD_GLOBAL  (function_name)   ← load the function
LOAD_FAST    (arg1)            ← load argument 1
LOAD_CONST   (arg2)            ← load argument 2
CALL         2                 ← call with 2 arguments → result pushed
STORE_FAST   (result)          ← save the result
```
Reads as: `result = function_name(arg1, arg2)`

---

**Attribute read and write:**
```
LOAD_FAST    (obj)             ← load the object
LOAD_ATTR    (_1)              ← push obj._1   (read)

LOAD_CONST   (value)           ← load the value
LOAD_FAST    (obj)             ← load the object
STORE_ATTR   (_1)              ← obj._1 = value  (write)
```

---

**If block (single branch):**
```
... (condition setup) ...
COMPARE_OP               2 (==)
POP_JUMP_FORWARD_IF_FALSE   N      ← if condition is False, jump to N
... (if-body instructions) ...
N: (next instruction after the if)
```
Reads as: `if condition: ... (body) ...`

---

**If/else block:**
```
COMPARE_OP               ...
POP_JUMP_FORWARD_IF_FALSE   ELSE   ← False → go to else
... (if-body) ...
JUMP_FORWARD                END    ← skip the else
ELSE: ... (else-body) ...
END: ...
```

---

**Chained attribute modify (read → compute → write back):**
```
LOAD_FAST   (obj)
LOAD_ATTR   (_1)               ← read obj._1
LOAD_CONST  (5)
BINARY_OP   10 (-)             ← obj._1 - 5
LOAD_FAST   (obj)
STORE_ATTR  (_1)               ← obj._1 = result
```
Reads as: `obj._1 = obj._1 - 5`

---

### Short examples — lambdas

**_sp lambda (reversed.txt lines 392–395)**
```
0 LOAD_GLOBAL 0 (_SP)      # push _SP (the list)
2 LOAD_FAST 0 (lI)         # push argument lI (the index)
4 BINARY_SUBSCR             # pop both, push _SP[lI]
6 RETURN_VALUE              # return _SP[lI]
```
**Python equivalent:** `_sp = lambda lI: _SP[lI]`

---

**_OPT lambda (lines 398–407) — always True**
```
0 LOAD_FAST 0 (lI)         # push lI
2 LOAD_FAST 0 (lI)         # push lI again
4 BINARY_OP 5 (*)          # push lI*lI
6 LOAD_FAST 1 (Il)         # push Il
8 LOAD_FAST 1 (Il)         # push Il again
10 BINARY_OP 5 (*)         # push Il*Il
12 BINARY_OP 0 (+)         # push (lI*lI + Il*Il)
14 LOAD_CONST 1 (0)        # push 0
16 COMPARE_OP 5 (>=)       # push (sum >= 0)
18 RETURN_VALUE
```
**Python equivalent:** `_OPT = lambda lI, Il: (lI*lI + Il*Il) >= 0`

Sum of squares is never negative — this always returns `True`. It is an opaque True predicate used to guard dead branches.

---

**_pct lambda (lines 524–529)**
```
0 LOAD_FAST 0 (lI)         # push lI
2 LOAD_CONST 1 (10)        # push 10
4 BINARY_OP 5 (*)          # push lI * 10
6 LOAD_CONST 2 (100)       # push 100
8 BINARY_OP 2 (//)         # push (lI * 10) // 100
10 RETURN_VALUE
```
**Python equivalent:** `_pct = lambda lI: (lI * 10) // 100` — simplifies to `lI // 10`. Converts HP/armor (0–100) to bar segment count (0–10).

---

### Full worked example — simulate_tick (Block 44, lines 1379–1606)

This is the core function — it runs once per frame and updates all player and engine state. Arguments: `lIl` = Player, `lIlI` = Engine (confirmed from the call site in State 2 where `_lIl = Player()` and `_IlI = Engine()`).

**Lines 1382–1389 — increment frame counter**
```
LOAD_GLOBAL  (_add)
LOAD_FAST    1 (lIlI)
LOAD_ATTR    (_4)              ← engine.frame
LOAD_CONST   (1)
CALL         2                 ← _add(engine.frame, 1)
LOAD_FAST    1 (lIlI)
STORE_ATTR   (_4)              ← engine.frame = result
```
Reads as: `engine.frame += 1`

---

**Lines 1391–1451 — movement simulation (always runs)**
```
LOAD_GLOBAL  (_OPT)
LOAD_FAST    0 (lIl)
LOAD_ATTR    (_4)              ← player.x
LOAD_FAST    0 (lIl)
LOAD_ATTR    (_5)              ← player.y
CALL         2                 ← _OPT(player.x, player.y) — always True
POP_JUMP_FORWARD_IF_FALSE 390  ← dead exit — never taken
```
The `_OPT` guard always returns True, so the movement block always runs:
```
player.x += r.uniform(-2.5, 2.5)
player.y += r.uniform(-2.5, 2.5)
player.z += r.uniform(-0.5, 0.5)
player.yaw = (player.yaw + r.uniform(-15, 15)) % 360
```

---

**Lines 1453–1470 — randomise engine FPS**
```
engine.fps = clamp(engine.fps + r.randint(-3, 3), 20, 144)
```

---

**Lines 1472–1496 — 8% chance: take damage**
```
r.random() < 0.08 → player.hp = max(0, player.hp - r.randint(5, 35))
```

---

**Lines 1498–1542 — 4% chance: heal hp and armor**
```
r.random() < 0.04 →
  player.hp    = clamp(player.hp    + r.randint(10, 25), 0, MAX_HP)
  player.armor = clamp(player.armor + r.randint(5,  15), 0, MAX_HP)
```

---

**Lines 1544–1574 — 15% chance: use ammo (reload if empty)**
```
r.random() < 0.15 and player.ammo > 0 → player.ammo -= 1
if player.ammo == 0: player.ammo = START_AMMO
```

---

**Lines 1576–1600 — 3% chance: score a kill**
```
r.random() < 0.03 → player.kills += 1; player.score += 100
```

---

**Lines 1602–1606 — return value**
```
LOAD_FAST   (lIl)
LOAD_ATTR   (_1)       ← player.hp
LOAD_CONST  (0)
COMPARE_OP  2 (==)     ← player.hp == 0
RETURN_VALUE
```
Reads as: `return player.hp == 0` — True means the player died this tick.

---

**Complete clean version:**
```python
def simulate_tick(player, engine):
    engine.frame += 1

    # always runs (opaque predicate guard)
    player.x   += random.uniform(-2.5, 2.5)
    player.y   += random.uniform(-2.5, 2.5)
    player.z   += random.uniform(-0.5, 0.5)
    player.yaw  = (player.yaw + random.uniform(-15, 15)) % 360

    engine.fps = clamp(engine.fps + random.randint(-3, 3), 20, 144)

    if random.random() < 0.08:
        player.hp = max(0, player.hp - random.randint(5, 35))

    if random.random() < 0.04:
        player.hp    = clamp(player.hp    + random.randint(10, 25), 0, MAX_HP)
        player.armor = clamp(player.armor + random.randint(5,  15), 0, MAX_HP)

    if random.random() < 0.15 and player.ammo > 0:
        player.ammo -= 1
    if player.ammo == 0:
        player.ammo = START_AMMO

    if random.random() < 0.03:
        player.kills += 1
        player.score += 100

    return player.hp == 0
```

---

## Step 2 — Pass 4: Reading Class __init__ Blocks

When a class is defined, `dis` emits the class body block first, then immediately after it the `__init__` block. Find the class in Block 1 by looking for `LOAD_BUILD_CLASS`:

```
288 LOAD_BUILD_CLASS
290 LOAD_CONST 39 (code object lI1lIl)
292 MAKE_FUNCTION 0
294 LOAD_CONST 40 ("lI1lIl")
296 CALL 2
298 STORE_NAME 28 (lI1lIl)
```

This tells you: a class named `lI1lIl` is being defined. Jump to its `__init__` block and read each `STORE_ATTR` — each one is an attribute assignment. Work backwards from the STORE_ATTR to see what value was loaded.

### lI1lIl (Player) — __init__ (lines 544–590)

| Attribute | Value loaded | Clean name |
|-----------|-------------|-----------|
| `_0` | `_sp(6)` = `"Player1"` | `self.name` |
| `_1` | `lIllI` = 100 | `self.hp` |
| `_2` | `lIlIl` = 75 | `self.armor` |
| `_3` | `lIIll` = 30 | `self.ammo` |
| `_4` | `0.0` | `self.x` |
| `_5` | `0.0` | `self.y` |
| `_6` | `0.0` | `self.z` |
| `_7` | `0.0` | `self.yaw` |
| `_8` | `IlllI` = 0 | `self.kills` |
| `_9` | `IlllI` = 0 | `self.deaths` |
| `_A` | `IlllI` = 0 | `self.score` |

### IlIl1l (Engine) — __init__ (lines 605–629)

| Attribute | Value loaded | Clean name |
|-----------|-------------|-----------|
| `_0` | `IlIll` = 64 | `self.fps` |
| `_1` | `_sp(7)` = `"de_warehouse"` | `self.map` |
| `_2` | `_sp(8)` = `"deathmatch"` | `self.mode` |
| `_3` | `IlIll` = 64 | `self.tick_rate` |
| `_4` | `IlllI` = 0 | `self.frame` |

---

## Step 3 — Pass 5: Reading the State Machine

The main function (`_lIlII`) starts at line 1674 (Block 53). The structure is a `while True:` loop with a chain of `if _ST == N:` checks.

**Find the state variable** — first STORE_FAST in the block:
```
0 LOAD_CONST 1 (0)
2 STORE_FAST 0 (_ST)      ← _ST starts at 0
```

**Find each state** — search for `COMPARE_OP 2 (==)` on `_ST`. Each one starts a new state:

| State | Lines | What it does | Transitions to |
|-------|-------|-------------|---------------|
| 0 | 1697–1744 | Print banner, check license (exits if fail), fake server connect, create Player + Engine | → 1 |
| 1 | 1751–1819 | Print "Connecting...", sleep, print "Loading map:", sleep, exec `print('  GO!')`, sleep | → 2 |
| 2 | 1821–1864 | Main loop: if frame ≥ 500 → end game; simulate_tick, print HUD, sleep, frame++; if dead → respawn | → 3 or 4 |
| 3 | 1866–1924 | deaths++, reset hp/armor/ammo, print elimination message | → 2 |
| 4 | 1926–1938 | Call match_stats | → 5 |
| 5 | 1940–1946 | Return — exits | — |

**The `__name__` check** at the bottom of Block 1:
```
LOAD_NAME  (__name__)
LOAD_CONST ((95, 95, 109, 97, 105, 110, 95, 95))   ← "__main__" chr-encoded
COMPARE_OP 2 (==)
POP_JUMP_FORWARD_IF_FALSE ...
LOAD_NAME  (_lIlII)
CALL 0                                              ← _lIlII()
```
This is `if __name__ == '__main__': _lIlII()`. Even `"__main__"` is chr-encoded.

---

## Step 4 — Full Findings Summary

After all five passes, this is the complete picture recovered entirely from bytecode:

```
CONSTANTS
---------
lIllI  = 100       → MAX_HP
lIlIl  = 75        → START_ARMOR
lIIll  = 30        → START_AMMO
IlIll  = 64        → TICK_RATE
_DEAD1 = 57005     → dead constant (never used outside dead functions)
_DEAD2 = 12648430  → dead constant (never used outside dead functions)

STRING POOL (_SP)
-----------------
_SP[0] = "GameSim v1.3.37"
_SP[1] = "BUILD-2024-ALPHA-X"
_SP[2] = "FLAG{str1ngs_4r3_3asy}"          ← the flag
_SP[3] = "hunter2_internal_debug"
_SP[4] = "http://gameserver.internal/api/v2/auth"
_SP[5] = "XXXX-1337-BEEF-DEAD-C0DE"
_SP[6] = "Player1"
_SP[7] = "de_warehouse"
_SP[8] = "deathmatch"

XOR STRINGS (key = 0xAA)
------------------------
_HM  → "HiddenMsg"
_ELM → "eliminated"

FUNCTIONS
---------
_sp(lI)              → _SP[lI]            string pool lookup
_OPT(lI, Il)         → (lI²+Il²) >= 0    always True (opaque predicate)
_OPF(lI)             → (lI+1)² < 0       always False (opaque predicate)
_lIlIlIlI(lIlI)      → dead              never called
_IlIlIlIl(lI1l,Il1l) → dead              never called
_XD(lI, Il)          → XOR decode        ''.join(chr(b^Il) for b in lI)
_add(lI, Il)         → lI + Il
_sub(lI, Il)         → lI - Il
_clmp(lI,lI1,lIl)    → clamp(lI,lI1,lIl)
_pct(lI)             → lI // 10          value to bar segment count
_lIlI(lI)            → lI == _sp(5)      license check
_IlIl()              → False             fake server connect (always fails)
_lIll()              → print banner
_IllI(lIl,lIlI)      → print HUD
_lIlIl(lIl,lIlI)     → simulate_tick     one frame of game simulation
_IIll(lIl)           → match_stats
_lIlII()             → main              state machine, 6 states

CLASS lI1lIl (Player)
---------------------
._0 = "Player1"      → .name
._1 = 100            → .hp
._2 = 75             → .armor
._3 = 30             → .ammo
._4 = 0.0            → .x
._5 = 0.0            → .y
._6 = 0.0            → .z
._7 = 0.0            → .yaw
._8 = 0              → .kills
._9 = 0              → .deaths
._A = 0              → .score

CLASS IlIl1l (Engine)
---------------------
._0 = 64             → .fps
._1 = "de_warehouse" → .map
._2 = "deathmatch"   → .mode
._3 = 64             → .tick_rate
._4 = 0              → .frame

STATE MACHINE (_lIlII)
-----------------------
State 0 → print banner, check license, fake connect, create Player+Engine  → 1
State 1 → "Connecting...", sleep, "Loading map:", sleep, exec("print('  GO!')"), sleep  → 2
State 2 → loop: if _fr>=500 → 4; simulate_tick, print_hud, sleep, _fr+=1; if dead → 3
State 3 → deaths++, reset hp/armor/ammo, print elimination message  → 2
State 4 → print match stats  → 5
State 5 → return (exit)
```

---

## You Learned

- Stack tracking is the universal technique — every instruction either pushes, pops, or does both, and knowing that lets you read any function
- `LOAD_BUILD_CLASS` marks a class definition — the `__init__` block follows immediately and each `STORE_ATTR` is one attribute
- State machines have one entry (`_ST = 0`), one exit (`RETURN_VALUE`), and each transition is a `STORE_FAST (_ST)` followed by a `JUMP_BACKWARD`
- `BINARY_OP 12` is XOR — whenever you see it next to `LOAD_GLOBAL (_DEAD1)`, you are inside a dead function
- Five passes on this file produced exactly the same complete picture as the Pylingual decompiler — from raw bytecode alone

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 7](level-7.md) &nbsp;|&nbsp; Level 8 &nbsp;|&nbsp; [Tools Reference](tools.md) &nbsp;|&nbsp; [Bytecode Value Meanings](bytecode-values.md)
