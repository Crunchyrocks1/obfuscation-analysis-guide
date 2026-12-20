> **Level 7 of 7 — Expert**
> You should have completed Levels 5 and 6 first.

# Level 7 — Reading Bytecode When Decompilers Fail

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 6](level-6.md) &nbsp;|&nbsp; Level 7 &nbsp;|&nbsp; [Tools Reference](tools.md) &nbsp;|&nbsp; [Bytecode Value Meanings](bytecode-values.md)

---

**You will learn:**
- Why bytecode always works when decompilers fail
- How the dis output is structured into blocks
- The opcode cheat sheet — what each instruction does in plain English
- Pass 1: scan for all chr arrays and XOR data in one pass
- Pass 2: scan STORE_NAME to map every variable and function name
- Pass 3: read individual function and lambda blocks
- Pass 4: read class __init__ blocks to recover attribute names
- Pass 5: read the state machine in the main function
- How to recover the same complete picture as Pylingual — from bytecode alone

**Time:** About 35–45 minutes

**What you need:** `game_sim.pyc` from Level 5 (pyinstxtractor output), or the saved `reversed.txt` from the dis command

---

## When to Use This Method

| Situation | What to do |
|-----------|-----------|
| Pylingual works and output looks correct | Use Level 6 — the decompiler did the work for you |
| Pylingual gives `65=` characters or truncated lines | Fix the quirks first (see Level 5) then re-run |
| Pylingual errors out or returns a blank file | Use this level |
| You only need the strings, not the full logic | Passes 1–2 are enough |
| You need the full logic reconstructed | Work through all 5 passes |
| You are working offline with no web tool access | Use this level — `dis` is built into Python |

The core reason bytecode always works: Pylingual is software that can crash, misinterpret opcodes, or fail on unusual patterns. The raw bytecode from `dis` is the actual machine-readable instructions — it cannot be "wrong" in that sense. It is more verbose and requires more reading, but it is the ground truth.

---

## Step 1 — Generate and Save the Bytecode

You need the full path to `game_sim.pyc`. Use whichever form works for you:

**Option A — use the full path (works from anywhere):**
```bash
python -c "import dis,marshal; f=open(r'C:\full\path\to\GameSim.exe_extracted\game_sim.pyc','rb'); f.read(16); dis.dis(marshal.loads(f.read()))" > reversed.txt 2>&1
```
Replace `C:\full\path\to\` with the actual folder. For example, if pyinstxtractor was run inside `C:\Users\you\Desktop\rvrse\`, the path is `C:\Users\you\Desktop\rvrse\GameSim.exe_extracted\game_sim.pyc`.

**Option B — navigate to the folder containing `GameSim.exe_extracted`, then run:**
```bash
python -c "import dis,marshal; f=open('GameSim.exe_extracted/game_sim.pyc','rb'); f.read(16); dis.dis(marshal.loads(f.read()))" > reversed.txt 2>&1
```
No path needed — just make sure your terminal is inside the folder that contains the `GameSim.exe_extracted` folder before running this.

> **If you get `FileNotFoundError`:** your terminal is not in the right folder and the path is wrong. Run `dir` (Windows) to see what is in the current folder. If you do not see `GameSim.exe_extracted` listed, navigate to where it is first.

> **If you already ran this in Level 5:** you already have `reversed.txt`. Use that file — no need to run this again.

What each part does:

| Part | What it does |
|------|-------------|
| `import dis,marshal` | Loads the disassembler and the bytecode deserialiser |
| `f=open('...pyc','rb')` | Opens the compiled bytecode file in binary mode |
| `f.read(16)` | Skips the 16-byte header — magic number, bit field, timestamps, file size. The code object starts at byte 17 |
| `marshal.loads(f.read())` | Deserialises the rest of the file into a Python code object |
| `dis.dis(...)` | Prints the disassembly of that code object and all nested code objects inside it |
| `> reversed.txt 2>&1` | Saves both stdout and stderr to a file so you can read it at your own pace |

If you already ran this in Level 5, you have `reversed.txt` already. Use that file.

---

## Step 2 — The Structure of the Output

The output is NOT one continuous block. It is divided into sections by blank lines. Each section is one code object: a function, lambda, class body, or generator expression. The module-level code is always first. Each subsequent block appears in the order it was compiled. All blocks restart counting from offset 0.

Here is the full block map for `reversed.txt`:

```
Block 1  (lines 1–254)   Module-level code — imports, _SP list, constants, all definitions
Block 2  (lines 257–269) genexpr for _SP[0] — chr loop
Blocks 3–10              genexprs for _SP[1] through _SP[8] — all identical pattern
Block 11                 _sp lambda body
Block 12                 _OPT lambda body
Block 13                 _OPF lambda body
Block 14                 _lIlIlIlI function body
Block 15                 _IlIlIlIl function body
Block 16                 _XD lambda body
Block 17                 _XD's inner genexpr
Block 18                 _add lambda
Block 19                 _sub lambda
Block 20                 _clmp outer lambda
Block 21                 _clmp inner lambda (called immediately)
Block 22                 _pct lambda
Block 23                 lI1lIl class body
Block 24                 lI1lIl.__init__ body
Block 25                 IlIl1l class body
Block 26                 IlIl1l.__init__ body
Block 27                 _lIlI lambda
Block 28                 _IlIl function
Block 29                 _lIll function (banner)
Blocks 30–33             genexprs inside _lIll
Block 34                 _IllI function (HUD)
Blocks 35–43             genexprs inside _IllI
Block 44                 _lIlIl function (simulate_tick)
Block 45                 _IIll function (match_stats)
Blocks 46–52             genexprs inside _IIll
Block 53                 _lIlII function (main — state machine)
Blocks 54–59             genexprs inside _lIlII
```

> **Key rule:** genexpr blocks (`0 RETURN_GENERATOR`) all do the same thing — chr loop. They are noise. Skip them on first pass. The function blocks are where the logic is.

---

## Step 3 — Reading the Output: What Each Line Means

Before looking at specific instructions, here is how to read a single line of dis output:

```
  9          26 LOAD_CONST               2 ('')
  ↑           ↑ ↑                        ↑  ↑
  source    byte  instruction name    slot  actual value
  line     offset
```

- **Source line** (left column, e.g. `9`) — the original Python source file line this came from. Only shown on the first instruction for that line.
- **Byte offset** (e.g. `26`) — the position in the bytecode stream. Each instruction is 2 bytes wide. You can ignore these except when following jumps.
- **Instruction name** — the verb: what Python is doing here. LOAD means "get this value ready to use". STORE means "save this value to a name". CALL means "run a function".
- **Slot number** (e.g. `2`) — an internal index number. It just points into an internal lookup table. **The number itself is not the value**. The value is always in the `()` after it. If it was `5` instead of `2` but still showed `('')`, it would do exactly the same thing — the number only matters if you are tracing which slot is shared between two instructions.
- **Value in parentheses** — the actual thing being loaded or stored. This is what you care about.

### Instruction quick reference

You do not need to memorise these. Keep this section open as a reference while reading passes.

| Instruction | Plain English |
|-------------|--------------|
| `LOAD_CONST N (value)` | Get this constant value ready to use. The value is whatever is in `()` |
| `LOAD_GLOBAL N (name)` | Get a function or variable defined at the top of the file. `NULL +` before the name just means it is being prepared for a call |
| `LOAD_FAST N (name)` | Get a local variable inside the current function |
| `LOAD_NAME N (name)` | Get a variable from the current scope (used outside functions, e.g. at the top of the file) |
| `LOAD_ATTR N (attr)` | Get a property off an object — like `object.attr` |
| `LOAD_METHOD N (method)` | Get a method off an object so it can be called — like `object.method(...)` |
| `LOAD_DEREF N (name)` | Get a variable from an outer function (closure variable) |
| `STORE_NAME N (name)` | Save the current value to a variable at module or class level |
| `STORE_FAST N (name)` | Save the current value to a local variable inside a function |
| `STORE_ATTR N (attr)` | Set a property on an object — like `object.attr = value` |
| `CALL N` | Call the function that was just loaded, passing N arguments |
| `PRECALL N` | Setup before a call — Python 3.11 bookkeeping, ignore it |
| `MAKE_FUNCTION N` | Turn a code object into a callable function. `0` means no defaults or closures. [→ all values](bytecode-values.md#make_function-n--function-flags-bitmask) |
| `RETURN_VALUE` | Return this value from the function and exit |
| `RETURN_GENERATOR` | First line of every genexpr — marks it as a generator, not a regular function |
| `PUSH_NULL` | Put a placeholder on the stack before loading a function for a call |
| `GET_ITER` | Convert something (like a tuple) into an iterator the loop can step through |
| `KW_NAMES N (tuple)` | The keyword argument names for the next call |

### Math — BINARY_OP N means which operator

`BINARY_OP N` performs a math or bitwise operation. The `N` tells you which one:

| Code | Operator | Meaning |
|------|----------|---------|
| 0 | `+` | Add |
| 1 | `&` | Bitwise AND |
| 2 | `//` | Floor divide |
| 5 | `*` | Multiply |
| 6 | `%` | Modulo (also string formatting) |
| 9 | `>>` | Right shift |
| 10 | `-` | Subtract |
| 11 | `/` | True divide |
| 12 | `^` | Bitwise XOR |
| 13 | `+=` | In-place add |

### Comparisons — COMPARE_OP N means which comparison

`COMPARE_OP N` compares two values. The `N` tells you which comparison:

| N | Comparison |
|---|-----------|
| 0 | `<` less than |
| 2 | `==` equal to |
| 4 | `>` greater than |
| 5 | `>=` greater than or equal |

### Flow control — jumps and loops

| Instruction | Plain English |
|-------------|--------------|
| `POP_JUMP_FORWARD_IF_FALSE N` | If the last check was False, skip ahead (like `if not x:`) |
| `POP_JUMP_FORWARD_IF_TRUE N` | If the last check was True, skip ahead |
| `POP_JUMP_BACKWARD_IF_TRUE N` | If the last check was True, loop back — this is the bottom of a while loop |
| `JUMP_FORWARD N` | Always skip ahead — the bottom of an if-else branch |
| `JUMP_BACKWARD N` | Always loop back — unconditional loop |
| `FOR_ITER N` | Try to get the next value from the iterator. If there are none left, skip to N (end of loop) |
| `POP_TOP` | Throw away the top value — used when a function returns something you do not use |

### Containers

| Instruction | Plain English |
|-------------|--------------|
| `BUILD_LIST N` | Create a list `[]` from the last N values |
| `BUILD_TUPLE N` | Create a tuple `()` from the last N values |
| `LIST_EXTEND N` | Add every item from one list into another |
| `BINARY_SUBSCR` | Do `container[index]` — get one item from a list or tuple |
| `LOAD_BUILD_CLASS` | Prepare to define a class (always appears at the start of a class block) |

---

## Step 4 — Pass 1: Scan for LOAD_CONST Tuples (The String Hunt)

Open `reversed.txt`. Search for `GET_ITER`. Every `GET_ITER` that follows a `LOAD_CONST` with a tuple is a chr array.

Here is the first one, from lines 18–27 of `reversed.txt`, annotated line by line:

```
  9          26 LOAD_CONST               2 ('')
```
Source line 9. Load an empty string `''`. This is the separator that `join` will use — empty means no spaces between characters, so they form one word.

```
             28 LOAD_METHOD              6 (join)
```
Get the `join` method from that empty string. `join` takes a list of characters and glues them into one string. The `6` is just its slot number — ignore it.

```
             50 LOAD_CONST               3 (<code object <genexpr>...)
```
Load the instructions for a generator expression — the chr-loop blueprint. This is not a string; it is executable code. The long address in the value (`0x000...`) is a memory address, not useful to you.

```
             52 MAKE_FUNCTION            0
```
Wrap those instructions into a callable function. `0` means no extra flags (no default arguments, no closures needed). → [What other values mean](bytecode-values.md#make_function-n--function-flags-bitmask)

```
             54 LOAD_CONST               4 ((71, 97, 109, 101, 83, 105, 109, 32, 118, 49, 46, 51, 46, 51, 55))
```
**This is what you want.** Load the tuple of numbers. Each number is a chr code point. The `4` is the slot index — ignore it. The value in `()` is the actual data.

```
             56 GET_ITER
```
Convert that tuple into an iterator — something the loop can step through one number at a time.

```
             58 PRECALL                  0
             62 CALL                     0
```
Call the chr-loop function with the iterator. `PRECALL` is just Python 3.11 setup — ignore it. `CALL 0` means call with 0 extra arguments (the iterator is already set up). This runs `chr(n) for n in (71, 97, ...)` and produces a stream of characters.

```
             72 PRECALL                  1
             76 CALL                     1
```
Call `''.join(...)` with 1 argument (the stream of characters). `CALL 1` = 1 argument. This produces the final decoded string.

**The whole block in one line of Python:** `''.join(chr(n) for n in (71, 97, 109, 101, 83, 105, 109, 32, 118, 49, 46, 51, 46, 51, 55))` → `GameSim v1.3.37`

The tuple on the `LOAD_CONST` line just before `GET_ITER` is your chr array. Convert it: each number is an ASCII code point. `chr(71)` = `G`, `chr(97)` = `a`, and so on.

### The 9 string pool entries (Block 1, lines 20–95)

These are assembled at the top of the module into the `_SP` list:

| reversed.txt line | Tuple | Decoded string | What it is |
|-------------------|-------|---------------|-----------|
| 22 | `(71, 97, 109, 101, 83, 105, 109, 32, 118, 49, 46, 51, 46, 51, 55)` | `GameSim v1.3.37` | Version string |
| 33 | `(66, 85, 73, 76, 68, 45, 50, 48, 50, 52, 45, 65, 76, 80, 72, 65, 45, 88)` | `BUILD-2024-ALPHA-X` | Build ID |
| 44 | `(70, 76, 65, 71, 123, 115, 116, 114, 49, 110, 103, 115, 95, 52, 114, 51, 95, 51, 97, 115, 121, 125)` | `FLAG{str1ngs_4r3_3asy}` | Hidden flag |
| 55 | `(104, 117, 110, 116, 101, 114, 50, 95, 105, 110, 116, 101, 114, 110, 97, 108, 95, 100, 101, 98, 117, 103)` | `hunter2_internal_debug` | Debug credential |
| 66 | `(104, 116, 116, 112, 58, 47, 47, 103, 97, 109, 101, 115, 101, 114, 118, 101, 114, 46, 105, 110, 116, 101, 114, 110, 97, 108, 47, 97, 112, 105, 47, 118, 50, 47, 97, 117, 116, 104)` | `http://gameserver.internal/api/v2/auth` | Auth URL |
| 77 | `(88, 88, 88, 88, 45, 49, 51, 51, 55, 45, 66, 69, 69, 70, 45, 68, 69, 65, 68, 45, 67, 48, 68, 69)` | `XXXX-1337-BEEF-DEAD-C0DE` | License key |
| 88 | `(80, 108, 97, 121, 101, 114, 49)` | `Player1` | Default player name |
| 99 | `(100, 101, 95, 119, 97, 114, 101, 104, 111, 117, 115, 101)` | `de_warehouse` | Map name |
| 110 | `(100, 101, 97, 116, 104, 109, 97, 116, 99, 104)` | `deathmatch` | Game mode |

### The XOR byte arrays (Block 1, lines 148–159)

A different pattern: `bytes([...])` built from a tuple, then passed to `_XD` with a key. Look for `BUILD_LIST 0` + `LIST_EXTEND` + `CALL 1` + `STORE_NAME`:

```
248 LOAD_CONST 33 ((226, 195, 206, 206, 207, 196, 231, 217, 205))
...
262 STORE_NAME 22 (_HM)

256 LOAD_CONST 34 ((207, 198, 195, 199, 195, 196, 203, 222, 207, 206))
...
262 STORE_NAME 23 (_ELM)
```

To find the XOR key: search for `LOAD_CONST 23 (170)` near a `LOAD_GLOBAL (_XD)` + `CALL 2` sequence. In this file you will find it at line 1549 in the `_IIll` (match stats) block:

```
280 LOAD_GLOBAL 17 (NULL + _XD)
282 LOAD_GLOBAL 18 (_HM)
284 LOAD_CONST 23 (170)
286 CALL 2
```

Key is `170` (= `0xAA`). Decode:

```bash
python -c "k=0xAA; print(''.join(chr(b^k) for b in [226,195,206,206,207,196,231,217,205]))"
# HiddenMsg

python -c "k=0xAA; print(''.join(chr(b^k) for b in [207,198,195,199,195,196,203,222,207,206]))"
# eliminated
```

### Inline chr arrays inside function blocks

These appear scattered through function bodies — they did not go through the string pool. The same GET_ITER pattern finds them:

| Function block | reversed.txt line | Tuple | Decoded string |
|---------------|-------------------|-------|---------------|
| _lIll (banner) | 696 | `(77, 97, 112)` | `Map` |
| _lIll (banner) | 719 | `(77, 111, 100, 101)` | `Mode` |
| _lIll (banner) | 742 | `(84, 105, 99, 107, 32, 82, 97, 116, 101)` | `Tick Rate` |
| _lIll (banner) | 764 | `(72, 122)` | `Hz` |
| _IllI (HUD) | 882 | `(70, 114, 97, 109, 101)` | `Frame` |
| _IllI (HUD) | 904 | `(70, 80, 83)` | `FPS` |
| _IllI (HUD) | 932 | `(72, 80)` | `HP` |
| _IllI (HUD) | 964 | `(65, 82, 77)` | `ARM` |
| _IllI (HUD) | 996 | `(65, 77, 77, 79)` | `AMMO` |
| _IllI (HUD) | 1024 | `(88, 89, 90)` | `XYZ` |
| _IllI (HUD) | 1052 | `(89, 65, 87)` | `YAW` |
| _IllI (HUD) | 1016 | `(75, 47, 68)` | `K/D` |
| _IllI (HUD) | 1037 | `(83, 67, 79, 82, 69)` | `SCORE` |
| _IIll (stats) | 1409 | `(77, 65, 84, 67, 72, 32, 79, 86, 69, 82, 32, 45, 45, 32, 70, 73, 78, 65, 76, 32, 83, 84, 65, 84, 83)` | `MATCH OVER -- FINAL STATS` |
| _IIll (stats) | 1428 | `(80, 108, 97, 121, 101, 114)` | `Player` |
| _IIll (stats) | 1447 | `(75, 105, 108, 108, 115)` | `Kills` |
| _IIll (stats) | 1468 | `(68, 101, 97, 116, 104, 115)` | `Deaths` |
| _IIll (stats) | 1489 | `(75, 47, 68)` | `K/D` |
| _IIll (stats) | 1514 | `(83, 99, 111, 114, 101)` | `Score` |
| _IIll (stats) | 1540 | `(68, 101, 98, 117, 103)` | `Debug` |
| _lIlII (main, state 0) | 1717 | `(76, 105, 99, 101, 110, 115, 101, 32, 99, 104, 101, 99, 107, 32, 102, 97, 105, 108, 101, 100, 46)` | `License check failed.` |
| _lIlII (main, state 1) | 1757 | `(67, 111, 110, 110, 101, 99, 116, 105, 110, 103, 32, 116, 111, 32, 109, 97, 116, 99, 104, 32, 115, 101, 114, 118, 101, 114, 46, 46, 46)` | `Connecting to match server...` |
| _lIlII (main, state 1) | 1777 | `(76, 111, 97, 100, 105, 110, 103, 32, 109, 97, 112, 58, 32)` | `Loading map: ` |
| _lIlII (main, state 3) | 1910 | `(82, 101, 115, 112, 97, 119, 110, 105, 110, 103, 46, 46, 46)` | `Respawning...` |

### The exec payload (main function, state 1, line 1800)

A special chr array is passed directly to `exec()` instead of `print()`:

```
202 LOAD_GLOBAL 27 (NULL + exec)
204 LOAD_CONST 4 ("")
206 LOAD_METHOD 5 (join)
208 LOAD_CONST 15 (code object <genexpr>)
210 MAKE_FUNCTION 0 (No arguments)
212 LOAD_CONST 16 ((112, 114, 105, 110, 116, 40, 39, 32, 32, 71, 79, 33, 39, 41))
214 GET_ITER
216 CALL 0
218 CALL 1
220 CALL 1    ← this is the exec() call
```

Decode it:

```bash
python -c "print(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))"
# print('  GO!')
```

The payload is harmless here — it just prints `  GO!`. Always decode exec contents before you trust them.

---

## Step 5 — Pass 2: Scan for STORE_NAME (The Variable Map)

`STORE_NAME` in Block 1 (the module-level block, lines 1–254) assigns every module-level name. Working backward from each `STORE_NAME` to what was just loaded gives you the complete variable and function inventory.

Quick method: search `reversed.txt` for `STORE_NAME` and collect only the names in `()`. This takes under 2 minutes and gives you the full picture before reading a single function body.

### Complete STORE_NAME table (Block 1)

| reversed.txt line | STORE_NAME | What was assigned | Meaning |
|-------------------|-----------|-------------------|---------|
| 4 | `_t` | `import time` | time module alias |
| 9 | `_r` | `import random` | random module alias |
| 14 | `_sys` | `import sys` | sys module alias |
| 23 | `_SP` | `BUILD_LIST 9` | List of 9 chr-decoded strings |
| 98–99 | `_SP` | `BUILD_LIST 9` after all 9 joins | String pool list |
| 102 | `_sp` | lambda (code object) | String pool lookup function |
| 105 | `lIllI` | `LOAD_CONST (100)` | Max HP = 100 |
| 108 | `lIlIl` | `LOAD_CONST (75)` | Start armor = 75 |
| 111 | `lIIll` | `LOAD_CONST (30)` | Start ammo = 30 |
| 114 | `IlllI` | `LOAD_CONST (0)` | Zero initialiser |
| 117 | `IlIll` | `LOAD_CONST (64)` | Tick rate / FPS = 64 |
| 120 | `_DEAD1` | `LOAD_CONST (57005)` | Dead constant 1 (0xDEAD) |
| 123 | `_DEAD2` | `LOAD_CONST (12648430)` | Dead constant 2 (0xC0FFEE) |
| 127 | `_OPT` | lambda (code object) | Opaque True predicate |
| 131 | `_OPF` | lambda (code object) | Opaque False predicate |
| 135 | `_lIlIlIlI` | function (code object) | Dead function 1 |
| 139 | `_IlIlIlIl` | function (code object) | Dead function 2 |
| 143 | `_XD` | lambda (code object) | XOR decoder |
| 151 | `_HM` | `bytes([226,195,...])` | Encoded "HiddenMsg" |
| 159 | `_ELM` | `bytes([207,198,...])` | Encoded "eliminated" |
| 163 | `_add` | lambda (code object) | Add wrapper |
| 167 | `_sub` | lambda (code object) | Subtract wrapper |
| 171 | `_clmp` | lambda (code object) | Clamp wrapper |
| 175 | `_pct` | lambda (code object) | Percent-to-bar converter |
| 183 | `lI1lIl` | `LOAD_BUILD_CLASS` → class | Player class |
| 191 | `IlIl1l` | `LOAD_BUILD_CLASS` → class | Engine class |
| 195 | `_lIlI` | lambda (code object) | License check |
| 199 | `_IlIl` | function (code object) | Fake server connect |
| 203 | `_lIll` | function (code object) | Print banner |
| 212 | `_IllI` | function (code object) + annotations | Print HUD |
| 221 | `_lIlIl` | function (code object) + annotations | Simulate tick |
| 228 | `_IIll` | function (code object) + annotations | Match stats |
| 232 | `_lIlII` | function (code object) | Main function |

> After this pass you know every name in the module, what it is (constant, lambda, function, class), and what value it holds. You can now tackle individual function blocks in any order.

---

## Step 6 — Pass 3: Reading Function Logic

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

### Full worked example — simulate_tick (Block 44, reversed.txt lines 1379–1606)

This is the most important function in game_sim. It runs once per frame and updates all player and engine state. Argument `lIl` = Player, `lIlI` = Engine (confirmed from the call site in State 2 where `_lIl = Player()` and `_IlI = Engine()`).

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
POP_JUMP_FORWARD_IF_FALSE 390  ← dead code exit — never taken
```
The `_OPT` guard always returns True (sum of squares ≥ 0), so the movement block always runs:
```
player.x += r.uniform(-2.5, 2.5)    ← lines 1400–1411
player.y += r.uniform(-2.5, 2.5)    ← lines 1413–1424
player.z += r.uniform(-0.5, 0.5)    ← lines 1426–1437
player.yaw = (player.yaw + r.uniform(-15, 15)) % 360   ← lines 1439–1451
```

---

**Lines 1453–1470 — randomise engine FPS**
```
LOAD_GLOBAL  (_clmp)
LOAD_GLOBAL  (_add)
LOAD_FAST    1 (lIlI)
LOAD_ATTR    (_0)              ← engine.fps
LOAD_GLOBAL  (_r)
LOAD_ATTR    (randint)
LOAD_CONST   (-3)
LOAD_CONST   (3)
CALL         2                 ← r.randint(-3, 3)
CALL         2                 ← _add(engine.fps, randint)
LOAD_CONST   (20)
LOAD_CONST   (144)
CALL         3                 ← _clmp(result, 20, 144)
LOAD_FAST    1 (lIlI)
STORE_ATTR   (_0)              ← engine.fps = result
```
Reads as: `engine.fps = clamp(engine.fps + r.randint(-3, 3), 20, 144)`

---

**Lines 1472–1496 — 8% chance: take damage**
```
LOAD_GLOBAL  (_r)  LOAD_ATTR (random)  CALL 0  ← r.random()
LOAD_CONST   (0.08)
COMPARE_OP   0 (<)                             ← r.random() < 0.08
POP_JUMP_FORWARD_IF_FALSE  674                 ← skip if no damage this tick
  player.hp = max(0, _sub(player.hp, r.randint(5, 35)))
```
Reads as: `if r.random() < 0.08: player.hp = max(0, player.hp - r.randint(5, 35))`

---

**Lines 1498–1542 — 4% chance: heal hp and armor**
```
r.random() < 0.04 → POP_JUMP_FORWARD_IF_FALSE 980
  player.hp    = clamp(player.hp    + r.randint(10, 25), 0, MAX_HP)
  player.armor = clamp(player.armor + r.randint(5,  15), 0, MAX_HP)
```

---

**Lines 1544–1574 — 15% chance: use ammo (reload if empty)**
```
r.random() < 0.15  AND  player.ammo > 0  → player.ammo -= 1
if player.ammo == 0: player.ammo = START_AMMO   (30)
```

---

**Lines 1576–1600 — 3% chance: score a kill**
```
r.random() < 0.03 → player.kills += 1
                    player.score += 100
```

---

**Line 1602–1606 — return value**
```
LOAD_FAST   (lIl)
LOAD_ATTR   (_1)       ← player.hp
LOAD_CONST  (0)
COMPARE_OP  2 (==)     ← player.hp == 0
RETURN_VALUE
```
Reads as: `return player.hp == 0` — the function returns True when the player dies.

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

    if random.random() < 0.08:                             # 8% — take damage
        player.hp = max(0, player.hp - random.randint(5, 35))

    if random.random() < 0.04:                             # 4% — heal
        player.hp    = clamp(player.hp    + random.randint(10, 25), 0, MAX_HP)
        player.armor = clamp(player.armor + random.randint(5,  15), 0, MAX_HP)

    if random.random() < 0.15 and player.ammo > 0:        # 15% — fire
        player.ammo -= 1
    if player.ammo == 0:
        player.ammo = START_AMMO

    if random.random() < 0.03:                            # 3% — kill
        player.kills += 1
        player.score += 100

    return player.hp == 0                                 # True = player died this tick
```

### Example 1 — _sp lambda (lines 392–395)

```
0 LOAD_GLOBAL 0 (_SP)      # push _SP (the list)
2 LOAD_FAST 0 (lI)         # push argument lI (the index)
4 BINARY_SUBSCR             # pop both, push _SP[lI]
6 RETURN_VALUE              # return _SP[lI]
```

**Python equivalent:** `_sp = lambda lI: _SP[lI]`

### Example 2 — _OPT lambda (lines 398–407)

```
0 LOAD_FAST 0 (lI)         # push lI
2 LOAD_FAST 0 (lI)         # push lI again
4 BINARY_OP 5 (*)          # pop two, push lI*lI
6 LOAD_FAST 1 (Il)         # push Il
8 LOAD_FAST 1 (Il)         # push Il again
10 BINARY_OP 5 (*)         # pop two, push Il*Il
12 BINARY_OP 0 (+)         # pop two, push (lI*lI + Il*Il)
14 LOAD_CONST 1 (0)        # push 0
16 COMPARE_OP 5 (>=)       # pop two, push (sum >= 0)
18 RETURN_VALUE             # return result
```

**Python equivalent:** `_OPT = lambda lI, Il: (lI*lI + Il*Il) >= 0`

Sum of squares is never negative, so this always returns `True`. It is an opaque True predicate.

### Example 3 — _OPF lambda (lines 410–419)

```
0 LOAD_FAST 0 (lI)         # push lI
2 LOAD_CONST 1 (1)         # push 1
4 BINARY_OP 0 (+)          # push (lI + 1)
6 LOAD_FAST 0 (lI)         # push lI
8 LOAD_CONST 1 (1)         # push 1
10 BINARY_OP 0 (+)         # push (lI + 1)
12 BINARY_OP 5 (*)         # push (lI+1)*(lI+1)
14 LOAD_CONST 2 (0)        # push 0
16 COMPARE_OP 0 (<)        # push ((lI+1)*(lI+1) < 0)
18 RETURN_VALUE             # return result
```

**Python equivalent:** `_OPF = lambda lI: (lI+1)*(lI+1) < 0`

A squared number is never negative, so this always returns `False`. It is an opaque False predicate.

### Example 4 — _pct lambda (lines 524–529)

```
0 LOAD_FAST 0 (lI)         # push lI
2 LOAD_CONST 1 (10)        # push 10
4 BINARY_OP 5 (*)          # push lI * 10
6 LOAD_CONST 2 (100)       # push 100
8 BINARY_OP 2 (//)         # push (lI * 10) // 100
10 RETURN_VALUE             # return result
```

**Python equivalent:** `_pct = lambda lI: (lI * 10) // 100`

This simplifies to `lI // 10`. It converts an HP/armor value (0–100) into a count of bar segments (0–10).

### Dead function check — _lIlIlIlI (lines 422–437)

```
0 LOAD_FAST 0 (lIlI)       # push argument
2 LOAD_FAST 0 (lIlI)       # push argument again
4 LOAD_CONST 1 (3)         # push 3
6 BINARY_OP 9 (>>)         # push lIlI >> 3  (right shift by 3)
8 BINARY_OP 12 (^)         # push lIlI ^ (lIlI >> 3)   (XOR)
10 STORE_FAST 1 (_lll)     # _lll = lIlI ^ (lIlI >> 3)

12 LOAD_FAST 1 (_lll)      # push _lll
14 LOAD_CONST 2 (255)      # push 255
16 BINARY_OP 1 (&)         # push _lll & 0xFF
18 STORE_FAST 2 (_llI)     # _llI = _lll & 0xFF

20 LOAD_FAST 2 (_llI)      # push _llI
22 LOAD_GLOBAL 0 (_DEAD1)  # push _DEAD1 (57005)
24 BINARY_OP 12 (^)        # push _llI ^ _DEAD1
26 RETURN_VALUE             # return result
```

**Python equivalent:** `def _lIlIlIlI(lIlI): _lll = lIlI ^ (lIlI >> 3); _llI = _lll & 0xFF; return _llI ^ _DEAD1`

The function uses `_DEAD1` (the constant named to signal dead code). To confirm it is never called: search `reversed.txt` for `_lIlIlIlI` as a `LOAD_GLOBAL` operand. It never appears — only its definition `STORE_NAME 18 (_lIlIlIlI)` at line 135. Zero callers confirms it is dead.

---

## Step 7 — Pass 4: Reading Class __init__ Blocks

When a class is defined, `dis` emits the class body block first (setting `__module__` and `__qualname__`), then immediately after it the `__init__` block. The pattern in Block 1 is:

```
288 LOAD_BUILD_CLASS
290 LOAD_CONST 39 (code object lI1lIl)
292 MAKE_FUNCTION 0 (No arguments)
294 LOAD_CONST 40 ("lI1lIl")
296 CALL 2
298 STORE_NAME 28 (lI1lIl)
```

This tells you: a class named `lI1lIl` is being defined. Jump to its `__init__` block (Block 24, lines 544–590) and read each `STORE_ATTR`:

### lI1lIl.__init__ (lines 544–590)

Each group: load a value, load `lIl` (self), `STORE_ATTR` (name).

| reversed.txt lines | Bytecode | Value loaded | Attribute | Clean meaning |
|-------------------|---------|-------------|-----------|--------------|
| 544–548 | `LOAD_GLOBAL (_sp)` + `LOAD_CONST (6)` + `CALL 1` → `STORE_ATTR (_0)` | `_sp(6)` = `"Player1"` | `_0` | `self.name` |
| 550–552 | `LOAD_GLOBAL (lIllI)` → `STORE_ATTR (_1)` | `lIllI` = 100 | `_1` | `self.hp` |
| 554–556 | `LOAD_GLOBAL (lIlIl)` → `STORE_ATTR (_2)` | `lIlIl` = 75 | `_2` | `self.armor` |
| 558–560 | `LOAD_GLOBAL (lIIll)` → `STORE_ATTR (_3)` | `lIIll` = 30 | `_3` | `self.ammo` |
| 562–564 | `LOAD_CONST (0.0)` → `STORE_ATTR (_4)` | `0.0` | `_4` | `self.x` |
| 566–568 | `LOAD_CONST (0.0)` → `STORE_ATTR (_5)` | `0.0` | `_5` | `self.y` |
| 570–572 | `LOAD_CONST (0.0)` → `STORE_ATTR (_6)` | `0.0` | `_6` | `self.z` |
| 574–576 | `LOAD_CONST (0.0)` → `STORE_ATTR (_7)` | `0.0` | `_7` | `self.yaw` |
| 578–580 | `LOAD_GLOBAL (IlllI)` → `STORE_ATTR (_8)` | `IlllI` = 0 | `_8` | `self.kills` |
| 582–584 | `LOAD_GLOBAL (IlllI)` → `STORE_ATTR (_9)` | `IlllI` = 0 | `_9` | `self.deaths` |
| 586–588 | `LOAD_GLOBAL (IlllI)` → `STORE_ATTR (_A)` | `IlllI` = 0 | `_A` | `self.score` |

### IlIl1l.__init__ (lines 605–629)

| reversed.txt lines | Value loaded | Attribute | Clean meaning |
|-------------------|-------------|-----------|--------------|
| 605–607 | `LOAD_GLOBAL (IlIll)` = 64 | `_0` | `self.fps` |
| 609–613 | `_sp(7)` = `"de_warehouse"` | `_1` | `self.map` |
| 615–619 | `_sp(8)` = `"deathmatch"` | `_2` | `self.mode` |
| 621–623 | `LOAD_GLOBAL (IlIll)` = 64 | `_3` | `self.tick_rate` |
| 625–627 | `LOAD_GLOBAL (IlllI)` = 0 | `_4` | `self.frame` |

---

## Step 8 — Pass 5: Reading the State Machine (Main Function)

The main function (`_lIlII`) starts at line 1674. It is the longest block — Block 53. The structure is a `while True:` loop with a chain of `if _ST == N:` checks. The state variable is `_ST`.

### Step 1 — Identify the state variable

```
1674  0 LOAD_CONST 1 (0)
1675  2 STORE_FAST 0 (_ST)      ← _ST starts at 0
```

### Step 2 — Find each state

Each state is a `LOAD_FAST (_ST)` + `LOAD_CONST (N)` + `COMPARE_OP 2 (==)` + `POP_JUMP_FORWARD_IF_FALSE` group. Work down the block collecting the state numbers:

- Line 1692: `LOAD_FAST (_ST)` + `LOAD_CONST (0)` + `COMPARE_OP 2 (==)` → State 0
- Line 1746: `LOAD_FAST (_ST)` + `LOAD_CONST (1)` + `COMPARE_OP 2 (==)` → State 1
- Line 1821: `LOAD_FAST (_ST)` + `LOAD_CONST (2)` + `COMPARE_OP 2 (==)` → State 2
- Line 1866: `LOAD_FAST (_ST)` + `LOAD_CONST (3)` + `COMPARE_OP 2 (==)` → State 3
- Line 1926: `LOAD_FAST (_ST)` + `LOAD_CONST (4)` + `COMPARE_OP 2 (==)` → State 4
- Line 1940: `LOAD_FAST (_ST)` + `LOAD_CONST (5)` + `COMPARE_OP 2 (==)` → State 5

### Step 3 — Walk each state

**State 0 (lines 1697–1744): Startup**

```
1697  34 LOAD_GLOBAL 3 (NULL + _lIll)   # call print_banner()
1699  36 CALL 0
...
1705  46 LOAD_GLOBAL 7 (NULL + _lIlI)   # call _lIlI(...)
1706  48 LOAD_GLOBAL 9 (NULL + _sp)
1707  50 LOAD_CONST 3 (5)
1709  52 CALL 1                           # _sp(5) = license key
1710  54 CALL 1                           # _lIlI(license_key)
1711  56 POP_JUMP_FORWARD_IF_TRUE 64     # if check passes, skip the exit
...
1717  68 LOAD_CONST 6 ((76, 105, 99, ...))  # "License check failed."
...
1724  80 LOAD_GLOBAL 13 (NULL + _sys)
1726  82 LOAD_ATTR 7 (exit)
1727  84 LOAD_CONST 2 (1)
1728  86 CALL 1                           # sys.exit(1)
...
1730  90 LOAD_GLOBAL 17 (NULL + _IlIl)   # call fake server connect
1731  92 CALL 0
...
1734  96 LOAD_GLOBAL 19 (NULL + lI1lIl)  # _lIl = Player()
1736  98 CALL 0
1737  100 STORE_FAST 1 (_lIl)
...
1738  102 LOAD_GLOBAL 21 (NULL + IlIl1l) # _IlI = Engine()
1740  104 CALL 0
1741  106 STORE_FAST 2 (_IlI)
...
1742  108 LOAD_CONST 2 (1)
1743  110 STORE_FAST 0 (_ST)              # _ST = 1
```

**State 1 (lines 1751–1819): Connecting messages**

```
1757  134 LOAD_CONST 9 ((67, 111, 110, ...))  # "Connecting to match server..."
...   (print it)
1765  148 LOAD_GLOBAL 23 (NULL + _t)
...   LOAD_ATTR (sleep) → LOAD_CONST (0.8) → CALL   # sleep(0.8)
...
1777  170 LOAD_CONST 12 ((76, 111, 97, 100, ...))  # "Loading map: "
...   (print it + _sp(7))
...   CALL 1 → sleep(0.5)
...
1800  202 LOAD_GLOBAL 27 (NULL + exec)
1800  212 LOAD_CONST 16 ((112,114,105,110,116,...))  # exec payload → print('  GO!')
...   exec(chr array)
...   sleep(0.3)
1818  240 LOAD_CONST 18 (2)
1819  242 STORE_FAST 0 (_ST)              # _ST = 2
```

**State 2 (lines 1821–1864): Main game loop**

```
1826  254 LOAD_FAST 3 (_fr)
1827  256 LOAD_CONST 19 (500)
1828  258 COMPARE_OP 5 (>=)              # _fr >= 500?
1829  260 POP_JUMP_FORWARD_IF_FALSE ...
1831  262 LOAD_CONST 20 (4)
1832  264 STORE_FAST 0 (_ST)              # → _ST = 4 (end game)
1834  266 JUMP_BACKWARD ...               # continue

1836  268 LOAD_GLOBAL 29 (NULL + _lIlIl) # _dead = _lIlIl(_lIl, _IlI)
...
1840  278 LOAD_GLOBAL 31 (NULL + _IllI)  # _IllI(_lIl, _IlI) — print HUD
...
1848  288 LOAD_GLOBAL 23 (NULL + _t)     # sleep(0.05)
...
1854  298 LOAD_FAST 3 (_fr)
1856  300 LOAD_CONST 2 (1)
1857  302 BINARY_OP 13 (+=)              # _fr += 1
...
1859  306 LOAD_FAST 4 (_dead)
1860  308 POP_JUMP_FORWARD_IF_FALSE ...
1862  310 LOAD_CONST 22 (3)
1863  312 STORE_FAST 0 (_ST)              # if dead → _ST = 3
```

**State 3 (lines 1866–1924): Respawn**

```
1871  324 LOAD_GLOBAL 33 (NULL + _add)
...   _add(_lIl._9, 1) → STORE_ATTR (_9)    # _lIl._9 += 1  (deaths++)

1879  338 LOAD_GLOBAL 36 (lIllI)             # lIllI = 100
1880  340 LOAD_FAST 1 (_lIl)
1881  342 STORE_ATTR 19 (_1)                 # _lIl._1 = 100  (hp reset)

1883  344 LOAD_CONST 23 (50)
1884  346 LOAD_FAST 1 (_lIl)
1885  348 STORE_ATTR 20 (_2)                 # _lIl._2 = 50  (armor reset)

1887  350 LOAD_GLOBAL 42 (lIIll)             # lIIll = 30
1888  352 LOAD_FAST 1 (_lIl)
1889  354 STORE_ATTR 22 (_3)                 # _lIl._3 = 30  (ammo reset)

...   print("\n  *** " + name + " was " + _XD(_ELM,0xAA) + "! Respawning... ***")

1922  410 LOAD_CONST 18 (2)
1923  412 STORE_FAST 0 (_ST)                 # _ST = 2  (loop back)
```

**State 4 (lines 1926–1938): End of match**

```
1931  424 LOAD_GLOBAL 53 (NULL + _IIll)     # call match_stats(_lIl)
1932  426 LOAD_FAST 1 (_lIl)
1933  428 CALL 1
...
1936  432 LOAD_CONST 3 (5)
1937  434 STORE_FAST 0 (_ST)                 # _ST = 5
```

**State 5 (lines 1940–1946): Exit**

```
1940  438 LOAD_FAST 0 (_ST)
1942  440 LOAD_CONST 3 (5)
1943  442 COMPARE_OP 2 (==)
1944  444 POP_JUMP_FORWARD_IF_FALSE ...
1945  446 LOAD_CONST 0 (None)
1946  448 RETURN_VALUE                       # return — exits the function
```

### The __name__ check (lines 1951–1956)

At the bottom of Block 1 (the module-level block):

```
234 LOAD_NAME 37 (__name__)
...
239 LOAD_CONST 53 ((95, 95, 109, 97, 105, 110, 95, 95))   # "__main__"
...
243 COMPARE_OP 2 (==)
244 POP_JUMP_FORWARD_IF_FALSE ...
...
248 LOAD_NAME 36 (_lIlII)
...
250 CALL 0                                   # _lIlII()
```

This is `if __name__ == '__main__': _lIlII()`. The string `"__main__"` is chr-encoded here too.

---

## Step 9 — Full Findings Summary

After all five passes you have the complete picture. This is the same information Pylingual would give you, recovered entirely from bytecode:

```
CONSTANTS
---------
lIllI  = 100       → MAX_HP
lIlIl  = 75        → START_ARMOR
lIIll  = 30        → START_AMMO
IlIll  = 64        → TICK_RATE
_DEAD1 = 57005     → dead (never used outside dead functions)
_DEAD2 = 12648430  → dead (never used outside dead functions)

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
_IlIlIlIl(lI1l,Il1l) → dead              never called (uses _OPF internally)
_XD(lI, Il)          → XOR decode        ''.join(chr(b^Il) for b in lI)
_add(lI, Il)         → lI + Il           add wrapper
_sub(lI, Il)         → lI - Il           subtract wrapper
_clmp(lI,lI1,lIl)    → clamp(lI,lI1,lIl) clamp to range
_pct(lI)             → lI // 10          value to bar segment count
_lIlI(lI)            → lI == _sp(5)      license check
_IlIl()              → False             fake server connect (always fails)
_lIll()              → print banner      version/build/map/mode header
_IllI(lIl,lIlI)      → print HUD        frame/fps/hp/armor/ammo/xyz/yaw/kd/score
_lIlIl(lIl,lIlI)     → simulate_tick    one frame of game simulation
_IIll(lIl)           → match_stats      end-of-match stats printer
_lIlII()             → main             state machine, 6 states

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

- The `dis` module is a last-resort decompiler that always works because it reads raw bytecode instructions, not reconstructed source
- The output is divided into blocks by blank lines — one block per code object (function, lambda, class body, genexpr)
- Genexpr blocks all do the same thing (chr loop) — identify and skip them on first pass
- `STORE_NAME` in Block 1 gives the complete module-level variable and function inventory in one scan
- The chr array pattern (`LOAD_CONST tuple` + `GET_ITER`) is identical everywhere — once you know the pattern, you can spot every encoded string in the whole file in a single search
- `BINARY_OP 12` is XOR — whenever you see it next to `LOAD_GLOBAL (_DEAD1)`, you are inside a dead function
- Class attributes are recovered from `STORE_ATTR` lines in the `__init__` block — read what was loaded just above each one
- State machines have one entry (`_ST = 0`), one exit (`RETURN_VALUE`), and each state transition is a `STORE_FAST (_ST)` followed by a `JUMP_BACKWARD`
- Passes 1 and 2 alone recover all strings, all constants, and all names — enough to understand what the program does without reading a single function body
- Five passes on this file produced exactly the same complete picture as the Pylingual decompiler

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 6](level-6.md) &nbsp;|&nbsp; Level 7 &nbsp;|&nbsp; [Tools Reference](tools.md) &nbsp;|&nbsp; [Bytecode Value Meanings](bytecode-values.md)

---

[References](references.md)
