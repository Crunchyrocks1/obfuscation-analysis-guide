> **Level 7 of 8 â€” Expert**
> You should have completed Levels 5 and 6 first.

# Level 7 â€” Extracting Strings from Bytecode

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [â† Level 6](level-6.md) &nbsp;|&nbsp; Level 7 &nbsp;|&nbsp; [â†’ Level 8](level-8.md) &nbsp;|&nbsp; [Tools Reference](tools.md) &nbsp;|&nbsp; [Bytecode Value Meanings](bytecode-values.md)

---

**You will learn:**
- Why bytecode always works when decompilers fail
- How the dis output is structured into blocks
- What each bytecode instruction means in plain English
- Pass 1: find every encoded string in one search
- Pass 2: map every variable and function name from STORE_NAME

**Time:** About 20â€“25 minutes

**What you need:** `game_sim.pyc` from Level 5 (pyinstxtractor output), or the saved `reversed.txt` from the dis command

---

## When to Use This Method

| Situation | What to do |
|-----------|-----------|
| Pylingual works and output looks correct | Use Level 6 â€” the decompiler did the work for you |
| Pylingual gives `65=` characters or truncated lines | Fix the quirks first (see Level 5) then re-run |
| Pylingual errors out or returns a blank file | Use this level |
| You only need the strings, not the full logic | Passes 1â€“2 are enough |
| You need the full logic reconstructed | Continue to Level 8 after this level |
| You are working offline with no web tool access | Use this level â€” `dis` is built into Python |

The core reason bytecode always works: Pylingual is software that can crash, misinterpret opcodes, or fail on unusual patterns. The raw bytecode from `dis` is the actual machine-readable instructions â€” it cannot be "wrong" in that sense. It is more verbose and requires more reading, but it is the ground truth.

---

## Step 1 â€” Generate and Save the Bytecode

You need the full path to `game_sim.pyc`. Use whichever form works for you:

**Option A â€” use the full path (works from anywhere):**
```bash
python -c "import dis,marshal; f=open(r'C:\full\path\to\GameSim.exe_extracted\game_sim.pyc','rb'); f.read(16); dis.dis(marshal.loads(f.read()))" > reversed.txt 2>&1
```
Replace `C:\full\path\to\` with the actual folder. For example, if pyinstxtractor was run inside `C:\Users\you\Desktop\rvrse\`, the path is `C:\Users\you\Desktop\rvrse\GameSim.exe_extracted\game_sim.pyc`.

**Option B â€” navigate to the folder containing `GameSim.exe_extracted`, then run:**
```bash
python -c "import dis,marshal; f=open('GameSim.exe_extracted/game_sim.pyc','rb'); f.read(16); dis.dis(marshal.loads(f.read()))" > reversed.txt 2>&1
```
No path needed â€” just make sure your terminal is inside the folder that contains the `GameSim.exe_extracted` folder before running this.

> **If you get `FileNotFoundError`:** your terminal is not in the right folder and the path is wrong. Run `dir` (Windows) to see what is in the current folder. If you do not see `GameSim.exe_extracted` listed, navigate to where it is first.

> **If you already ran this in Level 5:** you already have `reversed.txt`. Use that file â€” no need to run this again.

What each part does:

| Part | What it does |
|------|-------------|
| `import dis,marshal` | Loads the disassembler and the bytecode deserialiser |
| `f=open('...pyc','rb')` | Opens the compiled bytecode file in binary mode |
| `f.read(16)` | Skips the 16-byte header â€” magic number, bit field, timestamps, file size. The code object starts at byte 17 |
| `marshal.loads(f.read())` | Deserialises the rest of the file into a Python code object |
| `dis.dis(...)` | Prints the disassembly of that code object and all nested code objects inside it |
| `> reversed.txt 2>&1` | Saves both stdout and stderr to a file so you can read it at your own pace |

If you already ran this in Level 5, you have `reversed.txt` already. Use that file.

---

## Step 2 â€” The Structure of the Output

The output is NOT one continuous block. It is divided into sections by blank lines. Each section is one code object: a function, lambda, class body, or generator expression. The module-level code is always first. Each subsequent block appears in the order it was compiled. All blocks restart counting from offset 0.

Here is the full block map for `reversed.txt`:

```
Block 1  (lines 1â€“254)   Module-level code â€” imports, _SP list, constants, all definitions
Block 2  (lines 257â€“269) genexpr for _SP[0] â€” chr loop
Blocks 3â€“10              genexprs for _SP[1] through _SP[8] â€” all identical pattern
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
Blocks 30â€“33             genexprs inside _lIll
Block 34                 _IllI function (HUD)
Blocks 35â€“43             genexprs inside _IllI
Block 44                 _lIlIl function (simulate_tick)
Block 45                 _IIll function (match_stats)
Blocks 46â€“52             genexprs inside _IIll
Block 53                 _lIlII function (main â€” state machine)
Blocks 54â€“59             genexprs inside _lIlII
```

> **Key rule:** genexpr blocks (`0 RETURN_GENERATOR`) all do the same thing â€” chr loop. They are noise. Skip them on first pass. The function blocks are where the logic is.

---

## Step 3 â€” Reading the Output: What Each Line Means

Before looking at specific instructions, here is how to read a single line of dis output:

```
  9          26 LOAD_CONST               2 ('')
  â†‘           â†‘ â†‘                        â†‘  â†‘
  source    byte  instruction name    slot  actual value
  line     offset
```

- **Source line** (left column, e.g. `9`) â€” the original Python source file line this came from. Only shown on the first instruction for that line.
- **Byte offset** (e.g. `26`) â€” the position in the bytecode stream. Each instruction is 2 bytes wide. You can ignore these except when following jumps.
- **Instruction name** â€” the verb: what Python is doing here. LOAD means "get this value ready to use". STORE means "save this value to a name". CALL means "run a function".
- **Slot number** (e.g. `2`) â€” an internal index number. It just points into an internal lookup table. **The number itself is not the value**. The value is always in the `()` after it. If it was `5` instead of `2` but still showed `('')`, it would do exactly the same thing â€” the number only matters if you are tracing which slot is shared between two instructions.
- **Value in parentheses** â€” the actual thing being loaded or stored. This is what you care about.

### Instruction quick reference

You do not need to memorise these. Keep this section open as a reference while reading passes.

| Instruction | Plain English |
|-------------|--------------|
| `LOAD_CONST N (value)` | Get this constant value ready to use. The value is whatever is in `()` |
| `LOAD_GLOBAL N (name)` | Get a function or variable defined at the top of the file. `NULL +` before the name just means it is being prepared for a call |
| `LOAD_FAST N (name)` | Get a local variable inside the current function |
| `LOAD_NAME N (name)` | Get a variable from the current scope (used outside functions, e.g. at the top of the file) |
| `LOAD_ATTR N (attr)` | Get a property off an object â€” like `object.attr` |
| `LOAD_METHOD N (method)` | Get a method off an object so it can be called â€” like `object.method(...)` |
| `LOAD_DEREF N (name)` | Get a variable from an outer function (closure variable) |
| `STORE_NAME N (name)` | Save the current value to a variable at module or class level |
| `STORE_FAST N (name)` | Save the current value to a local variable inside a function |
| `STORE_ATTR N (attr)` | Set a property on an object â€” like `object.attr = value` |
| `CALL N` | Call the function that was just loaded, passing N arguments |
| `PRECALL N` | Setup before a call â€” Python 3.11 bookkeeping, ignore it |
| `MAKE_FUNCTION N` | Turn a code object into a callable function. `0` means no defaults or closures. [â†’ all values](bytecode-values.md#make_function-n--function-flags-bitmask) |
| `RETURN_VALUE` | Return this value from the function and exit |
| `RETURN_GENERATOR` | First line of every genexpr â€” marks it as a generator, not a regular function |
| `PUSH_NULL` | Put a placeholder on the stack before loading a function for a call |
| `GET_ITER` | Convert something (like a tuple) into an iterator the loop can step through |
| `KW_NAMES N (tuple)` | The keyword argument names for the next call |

### Math â€” BINARY_OP N means which operator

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

### Comparisons â€” COMPARE_OP N means which comparison

`COMPARE_OP N` compares two values. The `N` tells you which comparison:

| N | Comparison |
|---|-----------|
| 0 | `<` less than |
| 2 | `==` equal to |
| 4 | `>` greater than |
| 5 | `>=` greater than or equal |

### Flow control â€” jumps and loops

| Instruction | Plain English |
|-------------|--------------|
| `POP_JUMP_FORWARD_IF_FALSE N` | If the last check was False, skip ahead (like `if not x:`) |
| `POP_JUMP_FORWARD_IF_TRUE N` | If the last check was True, skip ahead |
| `POP_JUMP_BACKWARD_IF_TRUE N` | If the last check was True, loop back â€” this is the bottom of a while loop |
| `JUMP_FORWARD N` | Always skip ahead â€” the bottom of an if-else branch |
| `JUMP_BACKWARD N` | Always loop back â€” unconditional loop |
| `FOR_ITER N` | Try to get the next value from the iterator. If there are none left, skip to N (end of loop) |
| `POP_TOP` | Throw away the top value â€” used when a function returns something you do not use |

### Containers

| Instruction | Plain English |
|-------------|--------------|
| `BUILD_LIST N` | Create a list `[]` from the last N values |
| `BUILD_TUPLE N` | Create a tuple `()` from the last N values |
| `LIST_EXTEND N` | Add every item from one list into another |
| `BINARY_SUBSCR` | Do `container[index]` â€” get one item from a list or tuple |
| `LOAD_BUILD_CLASS` | Prepare to define a class (always appears at the start of a class block) |

---

## Step 4 â€” Pass 1: Scan for LOAD_CONST Tuples (The String Hunt)

Open `reversed.txt`. Search for `GET_ITER`. Every `GET_ITER` that follows a `LOAD_CONST` with a tuple is a chr array.

Here is the first one, from lines 18â€“27 of `reversed.txt`, annotated line by line:

```
  9          26 LOAD_CONST               2 ('')
```
Source line 9. Load an empty string `''`. This is the separator that `join` will use â€” empty means no spaces between characters, so they form one word.

```
             28 LOAD_METHOD              6 (join)
```
Get the `join` method from that empty string. `join` takes a list of characters and glues them into one string. The `6` is just its slot number â€” ignore it.

```
             50 LOAD_CONST               3 (<code object <genexpr>...)
```
Load the instructions for a generator expression â€” the chr-loop blueprint. This is not a string; it is executable code. The long address in the value (`0x000...`) is a memory address, not useful to you.

```
             52 MAKE_FUNCTION            0
```
Wrap those instructions into a callable function. `0` means no extra flags (no default arguments, no closures needed). â†’ [What other values mean](bytecode-values.md#make_function-n--function-flags-bitmask)

```
             54 LOAD_CONST               4 ((71, 97, 109, 101, 83, 105, 109, 32, 118, 49, 46, 51, 46, 51, 55))
```
**This is what you want.** Load the tuple of numbers. Each number is a chr code point. The `4` is the slot index â€” ignore it. The value in `()` is the actual data.

```
             56 GET_ITER
```
Convert that tuple into an iterator â€” something the loop can step through one number at a time.

```
             58 PRECALL                  0
             62 CALL                     0
```
Call the chr-loop function with the iterator. `PRECALL` is just Python 3.11 setup â€” ignore it. `CALL 0` means call with 0 extra arguments (the iterator is already set up). This runs `chr(n) for n in (71, 97, ...)` and produces a stream of characters.

```
             72 PRECALL                  1
             76 CALL                     1
```
Call `''.join(...)` with 1 argument (the stream of characters). `CALL 1` = 1 argument. This produces the final decoded string.

**The whole block in one line of Python:** `''.join(chr(n) for n in (71, 97, 109, 101, 83, 105, 109, 32, 118, 49, 46, 51, 46, 51, 55))` â†’ `GameSim v1.3.37`

The tuple on the `LOAD_CONST` line just before `GET_ITER` is your chr array. Convert it: each number is an ASCII code point. `chr(71)` = `G`, `chr(97)` = `a`, and so on.

### The 9 string pool entries (Block 1, lines 20â€“95)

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

### The XOR byte arrays (Block 1, lines 148â€“159)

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

These appear scattered through function bodies â€” they did not go through the string pool. The same GET_ITER pattern finds them:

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
220 CALL 1    â† this is the exec() call
```

Decode it:

```bash
python -c "print(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))"
# print('  GO!')
```

The payload is harmless here â€” it just prints `  GO!`. Always decode exec contents before you trust them.

---

## Step 5 â€” Pass 2: Scan for STORE_NAME (The Variable Map)

`STORE_NAME` in Block 1 (the module-level block, lines 1â€“254) assigns every module-level name. Working backward from each `STORE_NAME` to what was just loaded gives you the complete variable and function inventory.

Quick method: search `reversed.txt` for `STORE_NAME` and collect only the names in `()`. This takes under 2 minutes and gives you the full picture before reading a single function body.

### Complete STORE_NAME table (Block 1)

| reversed.txt line | STORE_NAME | What was assigned | Meaning |
|-------------------|-----------|-------------------|---------|
| 4 | `_t` | `import time` | time module alias |
| 9 | `_r` | `import random` | random module alias |
| 14 | `_sys` | `import sys` | sys module alias |
| 23 | `_SP` | `BUILD_LIST 9` | List of 9 chr-decoded strings |
| 98â€“99 | `_SP` | `BUILD_LIST 9` after all 9 joins | String pool list |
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
| 183 | `lI1lIl` | `LOAD_BUILD_CLASS` â†’ class | Player class |
| 191 | `IlIl1l` | `LOAD_BUILD_CLASS` â†’ class | Engine class |
| 195 | `_lIlI` | lambda (code object) | License check |
| 199 | `_IlIl` | function (code object) | Fake server connect |
| 203 | `_lIll` | function (code object) | Print banner |
| 212 | `_IllI` | function (code object) + annotations | Print HUD |
| 221 | `_lIlIl` | function (code object) + annotations | Simulate tick |
| 228 | `_IIll` | function (code object) + annotations | Match stats |
| 232 | `_lIlII` | function (code object) | Main function |

> After this pass you know every name in the module, what it is (constant, lambda, function, class), and what value it holds. Continue to Level 8 to read the actual function logic.

---

## You Learned

- The `dis` module is a last-resort decompiler that always works because it reads raw bytecode instructions, not reconstructed source
- The output is divided into blocks by blank lines â€” one block per code object (function, lambda, class body, genexpr)
- Genexpr blocks all do the same thing (chr loop) â€” identify and skip them on first pass
- `STORE_NAME` in Block 1 gives the complete module-level variable and function inventory in one scan
- The chr array pattern (`LOAD_CONST tuple` + `GET_ITER`) is identical everywhere â€” once you know it, you can find every encoded string in the whole file in a single search
- Passes 1 and 2 alone recover all strings, all constants, and all names â€” enough to understand what the program does without reading a single function body

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [â† Level 6](level-6.md) &nbsp;|&nbsp; Level 7 &nbsp;|&nbsp; [â†’ Level 8](level-8.md) &nbsp;|&nbsp; [Tools Reference](tools.md) &nbsp;|&nbsp; [Bytecode Value Meanings](bytecode-values.md)
