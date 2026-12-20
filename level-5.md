> **Level 5 of 6 — Expert**
> You should have read Levels 1 through 4 first.

# Level 5 — Reversing a Python Executable

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 4](level-4.md) &nbsp;|&nbsp; Level 5 &nbsp;|&nbsp; [Level 6 →](level-6.md) &nbsp;|&nbsp; [Tools Reference](tools.md)

---

**You will learn:**
- How Python gets turned into an EXE and what that means for reversing
- How to identify which tool built the EXE using one command
- How to extract and decompile a PyInstaller EXE step by step
- What to do when decompilation fails (Python 3.11+)
- How to apply Levels 1–4 to what you recover

**Time:** About 25–30 minutes

**Tools needed:** `pip install pyinstxtractor-ng flare-floss decompyle3`

---

## The Big Picture — How Python Becomes an EXE

A Python script cannot run on a machine that does not have Python installed. Packaging tools solve this by bundling the Python interpreter, your script, and all required libraries into one EXE file.

The result looks like a normal Windows program. Under the hood it is a container. When you run it, the container unpacks itself into a temp folder and runs the Python code inside.

There are several tools that do this. Each one leaves different fingerprints. Knowing which tool was used tells you exactly how to get the code back out.

---

## Step 1 — Identify the Packaging Tool

Run this command. It scans the binary and prints all readable text. Takes about 10 seconds.

```bash
floss GameSim.exe --only static
```

Then look at the output. Here is what each tool leaves behind:

| What you see | Tool | How to extract |
|--------------|------|----------------|
| `_MEIPASS`, `PYZ.pyz`, `PYINSTALLER_` | **PyInstaller** | `pyinstxtractor-ng target.exe` |
| `library.zip`, `python3xx.dll` in same folder | **py2exe** | unzip `library.zip` |
| `frozen_application_bits` | **cx_Freeze** | unzip the zip inside |
| None of the above — looks like C/C++ binary | **Nuitka** | Needs Ghidra (much harder) |

The raw FLOSS output is hundreds of lines. Pipe it through a filter to only see what matters:

```
floss GameSim.exe --only static 2>nul | findstr /i "MEIPASS PYINSTALLER PYZ pyiboot sgame"
```

The `2>nul` hides FLOSS's own INFO log lines so only the matches print.

That cuts the noise down to just the fingerprint lines:

```
PYINSTALLER_SUPPRESS_SPLASH_SCREEN
PYINSTALLER_RESET_ENVIRONMENT
_MEIPASS
_pyinstaller_pyz
PYZ archive entry not found in the TOC!
spyiboot01_bootstrap
sgame_sim
zPYZ.pyz
```

`_MEIPASS`, `PYINSTALLER_`, `zPYZ.pyz` — PyInstaller confirmed.

You will also see lines like `bpython311.dll`, `sgame_sim`, `zPYZ.pyz` with a single-letter prefix. Those are PyInstaller's internal archive type codes:

```
s  → script        sgame_sim = your script (the .pyc you want)
b  → binary file   bpython311.dll = embedded DLL
z  → compressed    zPYZ.pyz = the compressed Python archive
o  → option/flag
7  → zlib + UPX packed
```

`sgame_sim` is the most useful line — the `s` prefix tells you it is a script, and `game_sim` is the name. That is your target `.pyc` after extraction.

> **Alternative — GUI tool:** Download **Detect It Easy** from GitHub (horsicq/Detect-It-Easy). Drag the EXE onto it. It reads the file and shows the packer name. No command line needed.

---

## Step 2 — Extract the .pyc Files

Install the tool once:

```bash
pip install pyinstxtractor-ng
```

Run it:

```bash
pyinstxtractor-ng GameSim.exe
```

That is the whole command. What you should see:

```
[+] Processing GameSim.exe
[+] Pyinstaller version: 2.1+
[+] Python version: 3.11
[+] Length of package: 7728467 bytes
[+] Found 64 files in CArchive
[+] Beginning extraction...please standby
[+] Possible entry point: game_sim.pyc
[+] Found 99 files in PYZ archive
[+] Successfully extracted pyinstaller archive: GameSim.exe
```

A folder called `GameSim.exe_extracted` is created. Inside it: `game_sim.pyc` — the compiled bytecode of the original script.

---

## Step 3 — Get the Python Source Back

A `.pyc` file is compiled Python. The goal is to get readable Python source code back. Only drop to bytecode if that fails.

```
Try in this order:
  1. Pylingual — Patch Python   (easiest, web tool, works on 3.11+)
  2. decompyle3 / uncompyle6   (command line, Python ≤ 3.10)
  3. bytecode disassembly       (last resort, always works, hardest to read)
```

---

### Option 1 — Pylingual (easiest, start here for 3.11+)

Go to **https://pylingual.io** and upload your `.pyc` file.

Pylingual shows three tabs across the top:

```
Original Bytecode  |  Patch Python  |  Empty Editor
```

**Always choose Patch Python.** This gives you back Python source code — readable, editable, can be saved and opened in VSCode. The other two options are for advanced use and are harder to work with.

After it decompiles, copy the output and save it as a `.py` file.

> **Known Pylingual quirks:**
>
> **1 — Lost variable name:** The string pool may appear as `65 = [...]` instead of `_SP = [...]`. Pylingual substituted the bytecode line number for the lost variable name. Use find-and-replace: `65 =` → `_SP =`.
>
> **2 — Truncated list:** Pylingual sometimes cuts off large lists mid-way, leaving an unclosed `[`. If the `_SP` list in VSCode ends abruptly with no closing `]`, the decompile failed for that block. Replace the entire broken `65 = [...]` block and the `_sp =` line below it with the pool copied directly from the original `.py` source file — the values there are correct and complete.

---

### Option 2 — Command line decompilers (Python 3.10 or older)

```bash
# Python 3.9 – 3.10
decompyle3 script.pyc > recovered.py

# Python 3.8 or older
uncompyle6 script.pyc > recovered.py
```

If the extractor told you the Python version is 3.11 or newer, skip this — use Pylingual instead.

---

### Option 3 — Bytecode disassembly (last resort)

Use this only if Patch Python gives you nothing usable. It does not give you Python source — it gives you raw bytecode instructions. Harder to read but always works on any Python version.

```bash
python -c "import dis,marshal; f=open(r'C:\full\path\to\GameSim.exe_extracted\game_sim.pyc','rb'); f.read(16); dis.dis(marshal.loads(f.read()))"
```

Replace `C:\full\path\to\` with the folder where pyinstxtractor created `GameSim.exe_extracted`. Or `cd` to that folder first and use a short path.

The useful part is the `LOAD_CONST` lines — they show every chr array, number, and string in the code. You can decode those directly with one-liners even without readable source.

---

## Step 4 — Read What You Recovered

---

### If you used Patch Python (Pylingual)

You have a `.py` file you can open in VSCode. The obfuscation is still there — names are mangled, strings are still chr arrays — but it is readable Python. Apply Levels 1–4 in order.

The first things to look for and decode immediately:

**The string pool** — a list at the top where every entry is a chr array. It may be named `_SP` or show as `65 =` if Pylingual lost the name. Run each line below — all 9 entries, copy-paste ready:

```bash
python -c "print(''.join(chr(x) for x in [71,97,109,101,83,105,109,32,118,49,46,51,46,51,55]))"
python -c "print(''.join(chr(x) for x in [66,85,73,76,68,45,50,48,50,52,45,65,76,80,72,65,45,88]))"
python -c "print(''.join(chr(x) for x in [70,76,65,71,123,115,116,114,49,110,103,115,95,52,114,51,95,51,97,115,121,125]))"
python -c "print(''.join(chr(x) for x in [104,117,110,116,101,114,50,95,105,110,116,101,114,110,97,108,95,100,101,98,117,103]))"
python -c "print(''.join(chr(x) for x in [104,116,116,112,58,47,47,103,97,109,101,115,101,114,118,101,114,46,105,110,116,101,114,110,97,108,47,97,112,105,47,118,50,47,97,117,116,104]))"
python -c "print(''.join(chr(x) for x in [88,88,88,88,45,49,51,51,55,45,66,69,69,70,45,68,69,65,68,45,67,48,68,69]))"
python -c "print(''.join(chr(x) for x in [80,108,97,121,101,114,49]))"
python -c "print(''.join(chr(x) for x in [100,101,95,119,97,114,101,104,111,117,115,101]))"
python -c "print(''.join(chr(x) for x in [100,101,97,116,104,109,97,116,99,104]))"
```

Or paste each number list into **CyberChef** → "From Charcode" recipe. No code needed.

**The XOR key** — look for `_XD(something, 170)`. The `170` is the key (0xAA in decimal). Decode the byte arrays near it:

```bash
python -c "k=170; print(''.join(chr(b^k) for b in [226,195,206,206,207,196,231,217,205]))"
```

**The exec line** — search the file for `exec(`. Decode the chr array inside before doing anything else:

```bash
python -c "print(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))"
# Output: print('  GO!')
```

---

### If you used bytecode disassembly (fallback)

You do not have source code — you have raw instructions. The useful lines are the `LOAD_CONST` entries that contain tuples of numbers. Those are your chr arrays.

```
  11   LOAD_CONST  (70, 76, 65, 71, 123, 115, 116, 114, 49, 110, 103, 115, 95, 52, 114, 51, 95, 51, 97, 115, 121, 125)
  12   LOAD_CONST  (104, 117, 110, 116, 101, 114, 50, 95, 105, 110, 116, 101, 114, 110, 97, 108, 95, 100, 101, 98, 117, 103)
  13   LOAD_CONST  (104, 116, 116, 112, 58, 47, 47, 103, 97, 109, ...)
```

Copy each tuple and decode it the same way — one-liner or CyberChef. The process is the same, just harder to navigate since there is no structure visible.

---

## Step 5 — Full Findings from GameSim.exe

Here is what an analyst would recover, one per finding:

---

**Finding 1 — String Pool (9 strings)**

Decode all 9 chr arrays from the bytecode constants:

```bash
python -c "print(''.join(chr(x) for x in [71,97,109,101,83,105,109,32,118,49,46,51,46,51,55]))"
python -c "print(''.join(chr(x) for x in [66,85,73,76,68,45,50,48,50,52,45,65,76,80,72,65,45,88]))"
python -c "print(''.join(chr(x) for x in [70,76,65,71,123,115,116,114,49,110,103,115,95,52,114,51,95,51,97,115,121,125]))"
python -c "print(''.join(chr(x) for x in [104,117,110,116,101,114,50,95,105,110,116,101,114,110,97,108,95,100,101,98,117,103]))"
python -c "print(''.join(chr(x) for x in [104,116,116,112,58,47,47,103,97,109,101,115,101,114,118,101,114,46,105,110,116,101,114,110,97,108,47,97,112,105,47,118,50,47,97,117,116,104]))"
python -c "print(''.join(chr(x) for x in [88,88,88,88,45,49,51,51,55,45,66,69,69,70,45,68,69,65,68,45,67,48,68,69]))"
python -c "print(''.join(chr(x) for x in [80,108,97,121,101,114,49]))"
python -c "print(''.join(chr(x) for x in [100,101,95,119,97,114,101,104,111,117,115,101]))"
python -c "print(''.join(chr(x) for x in [100,101,97,116,104,109,97,116,99,104]))"
```

| Index | Decoded String |
|-------|---------------|
| 0 | `GameSim v1.3.37` |
| 1 | `BUILD-2024-ALPHA-X` |
| 2 | `FLAG{str1ngs_4r3_3asy}` |
| 3 | `hunter2_internal_debug` |
| 4 | `http://gameserver.internal/api/v2/auth` |
| 5 | `XXXX-1337-BEEF-DEAD-C0DE` |
| 6 | `Player1` |
| 7 | `de_warehouse` |
| 8 | `deathmatch` |

One string pool gave you: a hidden flag, a debug credential, an internal URL, and a license key.

---

**Finding 2 — XOR-Encoded Byte Arrays**

The bytecode also shows two byte array constants:

```
_HM  = bytes([0xE2, 0xC3, 0xCE, 0xCE, 0xCF, 0xC4, 0xE7, 0xD9, 0xCD])
_ELM = bytes([0xCF, 0xC6, 0xC3, 0xC7, 0xC3, 0xC4, 0xCB, 0xDE, 0xCF, 0xCE])
```

The key `0xAA` appears nearby in the source. One-liner to decode:

```bash
python -c "k=0xAA; print(''.join(chr(b^k) for b in [0xE2,0xC3,0xCE,0xCE,0xCF,0xC4,0xE7,0xD9,0xCD]))"
# Output: HiddenMsg

python -c "k=0xAA; print(''.join(chr(b^k) for b in [0xCF,0xC6,0xC3,0xC7,0xC3,0xC4,0xCB,0xDE,0xCF,0xCE]))"
# Output: eliminated
```

---

**Finding 3 — Hidden exec() Payload**

The state machine contains this:

```python
exec(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))
```

Decode it before running anything:

```bash
python -c "print(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))"
# Output: print('  GO!')
```

Harmless here — but in real malware, this is where the payload lives. Always print first.

---

**Finding 4 — Dead Functions and Fake Constants**

```python
_DEAD1 = 0xDEAD    # → 57005
_DEAD2 = 0xC0FFEE  # → 12648430
```

Two functions reference these constants but are never called anywhere. They exist to look important and waste analysis time. Delete them.

---

**Finding 5 — Always-True / Always-False Conditions**

```python
_OPT = lambda lI, Il: ((lI * lI) + (Il * Il)) >= 0   # sum of squares ≥ 0 — always True
_OPF = lambda lI:     (lI + 1) * (lI + 1) < 0        # a square < 0 — never True
```

Evaluate in Python to confirm:

```bash
python -c "print(((3*3)+(4*4)) >= 0)"   # True
python -c "print(((0+1)*(0+1)) < 0)"    # False
```

Every `if _OPT(...)` block always runs. Every `if _OPF(...)` block never runs. Strip all wrappers.

---

## Full Recovery Summary

```
Step 1: floss --only static    → confirmed PyInstaller + Python 3.11
Step 2: pyinstxtractor-ng      → extracted game_sim.pyc
Step 3: pylingual.io or dis    → got bytecode / source
Step 4: chr one-liners         → decoded string pool (flag, URL, credential, key)
Step 5: XOR one-liners         → decoded HiddenMsg, eliminated
Step 6: exec decode            → found print('  GO!')
Step 7: levels 1-4             → stripped dead code, opaque predicates, state machine
```

---

## From Strings to Full Understanding

Decoding the string pool gives you the data hidden in the program. It does not tell you when each string is used, what the classes do, or what the program actually accomplishes. This section covers how to get from "I found the strings" to "I know what this program does."

---

### What the strings alone can already tell you

Before reading a single line of logic, the string pool gives you a rough picture of the whole program:

| String | What it implies |
|--------|----------------|
| `Player1`, `de_warehouse`, `deathmatch` | Game simulation — player, map, game mode |
| `http://gameserver.internal/api/v2/auth` | Makes a network request to authenticate |
| `hunter2_internal_debug` | Has a hardcoded debug credential |
| `XXXX-1337-BEEF-DEAD-C0DE` | Uses a license key |
| `HiddenMsg`, `eliminated` | Game state messages — something ends in elimination |
| `print('  GO!')` | exec payload fires when something triggers |

You already know more than a user of this program is supposed to.

---

### Strip first, then read

The recovered source is still obfuscated — name-mangled, wrapped in state machines, full of opaque predicates. If you try to read it as-is, it will not make sense.

Apply Level 4's stripping order to the recovered file before trying to understand the logic. Work on one function at a time. Leave the main loop for last.

```
1. Convert number bases to decimal     (0b1 → 1, 0xFF → 255)
2. Strip opaque predicates             (always-true if wrappers → remove the wrapper)
3. Unflatten control flow              (while/state machine → plain code in order)
4. Replace string pool references      (_D(2) → "FLAG{str1ngs_4r3_3asy}")
5. Rename variables                    (trace what each holds, give it a real name)
6. Remove dead code                    (unused functions and constants → delete)
```

---

### Find the entry point first

Scroll to the very bottom of the file. The main execution will be there — either an `if __name__ == "__main__":` block or a plain function call with no indentation.

That is where the program starts. Everything else is setup or helper code called from there.

---

### Map classes and functions before reading them

Before reading any bodies, make a quick list. For each function and class, write down:

```
- Mangled name
- Parameters it takes
- What it returns (if anything)
- Is it ever called — or is it dead code?
```

You are building a map, not reading yet. This takes two minutes and saves a lot of re-reading.

In game_sim.py after stripping, the map becomes clear: two classes (a player holder and a game session holder), two dead functions that reference `_DEAD1` / `_DEAD2` and are never called anywhere, the two opaque predicate lambdas (`_OPT` / `_OPF`), and a main state machine at the bottom that is the actual program.

---

### Connect strings to code

After replacing pool references with real strings, search the file for each decoded string. Find where it is used and what happens around it.

```
Find "hunter2_internal_debug"  → see it passed to an auth function alongside the URL and license key
Find "eliminated"              → see it printed inside a condition that checks HP reaches zero
Find "FLAG{str1ngs_4r3_3asy}"  → see it stored in a variable but never used in any logic
```

That last point matters: a string that is stored but never used in any meaningful logic is either a debug leftover or planted to waste analysis time.

---

### What game_sim.py does — after all layers are stripped

Once all six layers are removed, game_sim.py comes down to a short readable sequence:

```
1. Decode nine constants: version, build ID, flag, credential, URL, key, player name, map, mode
2. Decode two XOR byte arrays: HiddenMsg and eliminated
3. Build a player object (name: Player1, HP: 100) and a game session object (map: de_warehouse, mode: deathmatch)
4. Send an auth request to gameserver.internal using the hardcoded credential and license key
5. Run a game loop: check HP, apply damage, print game state messages using the XOR-decoded strings
6. When HP reaches zero — run exec(print('  GO!'))
```

The state machine, opaque predicates, dead functions, and name mangling existed only to hide this six-step flow. After stripping, it is a short game loop with a hidden network call and an exec at the end.

---

## Nuitka and Ghidra

If the tool used was Nuitka, the strings scan would show no Python fingerprints at all. The Python was compiled down to C and then to a native binary. No `.pyc` files exist to extract. Everything runs as machine code.

That is where **Ghidra** comes in. Ghidra is a free reverse engineering tool that disassembles native EXEs into assembly and pseudo-C code. It is significantly harder than Python analysis and needs its own level.

A separate level will cover loading a binary into Ghidra, navigating the disassembly, and finding meaningful logic inside compiled code.

---

## You Learned

- Use `floss --only static` to identify the packer in one command — look for `_MEIPASS`
- Use `pyinstxtractor-ng target.exe` — one command, extracts everything
- For Python 3.11+: pylingual.io decompiles online, or use `dis` for bytecode
- The bytecode always has the chr arrays, XOR buffers, and exec payloads in `LOAD_CONST` lines
- Decode with one-liners or CyberChef — no need to write scripts
- Strings alone tell you a lot — version info, URLs, credentials, and game mode before reading any logic
- Strip all six layers before trying to read the logic — do not read the obfuscated version raw
- Map classes and functions first, read bodies second — build the map before the detail
- Connect each decoded string back to the code that uses it to understand what the program actually does
- Apply Levels 1–4 to what you recover — the same techniques work
- Nuitka-compiled code looks like a C binary — Ghidra is a separate topic

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 4](level-4.md) &nbsp;|&nbsp; Level 5 &nbsp;|&nbsp; [Level 6 →](level-6.md) &nbsp;|&nbsp; [Tools Reference](tools.md)

---

[References](references.md)
