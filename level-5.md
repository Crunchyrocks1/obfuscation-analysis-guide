> **Level 5 of 5 — Expert**
> You should have read Levels 1 through 4 first.

# Level 5 — Reversing a Python Executable

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 4](level-4.md) &nbsp;|&nbsp; Level 5

---

**You will learn:**
- How Python gets turned into an EXE and what that means for reversing
- How to identify which tool built the EXE (without the source file)
- How to extract and decompile a PyInstaller EXE step by step
- What to do when decompilation fails
- How to apply Levels 1–4 to what you recover

**Time:** About 30–40 minutes

---

## The Big Picture — How Python Becomes an EXE

A Python script cannot run on its own on a machine that does not have Python installed. Packaging tools solve this by bundling the Python interpreter, your script, and all required libraries into one executable file.

The result looks like a normal Windows EXE. Under the hood, it is a container. When you run it, the container unpacks itself into a temp folder and runs the Python code inside.

There are several tools that do this. Each one leaves different fingerprints. Knowing which tool was used tells you exactly how to get the code back out.

---

## Step 1 — Identify the Packaging Tool

Before you do anything else, run a strings scan on the EXE. A strings scan reads the binary and prints every readable sequence of characters it finds. This takes about 10 seconds and often reveals the tool immediately.

**On Windows — using Python as a strings scanner:**

```python
import re

with open('GameSim.exe', 'rb') as f:
    data = f.read()

hits = re.findall(rb'[ -~]{6,}', data)
for h in hits:
    print(h.decode('ascii', errors='ignore'))
```

**What PyInstaller looks like in a strings scan:**

Running that on `GameSim.exe` reveals these in the output:

```
PYINSTALLER_SUPPRESS_SPLASH_SCREEN
PYINSTALLER_RESET_ENVIRONMENT
_MEIPASS
_pyinstaller_pyz
PYZ archive entry not found in the TOC!
spyiboot01_bootstrap
sgame_sim
bpython311.dll
zPYZ.pyz
```

If you see `_MEIPASS`, `PYZ.pyz`, or `pyiboot` in the strings output — it is a PyInstaller EXE. Those strings come from PyInstaller's own bootloader code and they are always there.

---

## Packaging Tool Reference

Different tools leave different fingerprints. Here is what to look for:

| Tool | What you see in strings | How to extract |
|------|------------------------|----------------|
| **PyInstaller** | `_MEIPASS`, `PYZ.pyz`, `pyiboot`, `PYINSTALLER_` | pyinstxtractor-ng |
| **py2exe** | `library.zip`, `python3xx.dll` in same folder | unzip `library.zip` |
| **cx_Freeze** | `frozen_application_bits`, `library.zip` | unzip `library.zip` |
| **Nuitka** | No Python strings — looks like normal compiled C | Ghidra / IDA (much harder) |
| **Cython module** | `.pyd` file, partial native code | Depends on what was compiled |

> **If it is Nuitka:** Nuitka compiles Python all the way to C and then to a native binary. There are no `.pyc` files to extract. You need a disassembler like Ghidra. That is a different level of difficulty and is covered in the next section.

---

## Step 2 — Extract a PyInstaller EXE

Install the extractor tool:

```
pip install pyinstxtractor-ng
```

Run it on the EXE:

```python
import sys
sys.argv = ['pyinstxtractor', 'GameSim.exe']
from pyinstxtractor_ng import main
main()
```

Or if you have it on your PATH, run from the folder containing the EXE:

```
python -m pyinstxtractor_ng GameSim.exe
```

**What you should see:**

```
[+] Processing GameSim.exe
[+] Pyinstaller version: 2.1+
[+] Python version: 3.11
[+] Length of package: 7728467 bytes
[+] Found 64 files in CArchive
[+] Beginning extraction...please standby
[+] Possible entry point: pyiboot01_bootstrap.pyc
[+] Possible entry point: pyi_rth_inspect.pyc
[+] Possible entry point: game_sim.pyc
[+] Found 99 files in PYZ archive
[+] Successfully extracted pyinstaller archive: GameSim.exe
```

This creates a folder called `GameSim.exe_extracted`. Inside it you will find `game_sim.pyc` — the compiled Python bytecode of the original script.

---

## Step 3 — Decompile the .pyc File

A `.pyc` file is compiled Python bytecode. It is not human-readable but it can be decompiled back into Python source code — or at minimum disassembled into readable instructions.

**What tool to use depends on the Python version:**

```
Python 2.7         → uncompyle6
Python 3.0 – 3.8   → uncompyle6 or decompyle3
Python 3.9 – 3.10  → decompyle3
Python 3.11+       → decompyle3 does NOT support this yet
                     → use: Python's built-in dis module instead
```

---

### Path A — Python 3.8 or older (decompyle3 / uncompyle6)

```
pip install decompyle3
decompyle3 game_sim.pyc > game_sim_recovered.py
```

This gives you Python source code back. It will not be perfect — comments and docstrings are gone — but the logic is there.

---

### Path B — Python 3.11 or newer (dis module)

If the decompiler fails, use Python's built-in `dis` module. This gives you a bytecode disassembly instead of source code. It is lower-level but still reveals all constants, string pools, and logic.

```python
import dis, marshal

with open('game_sim.pyc', 'rb') as f:
    f.read(16)                # skip the .pyc header (magic bytes)
    code = marshal.loads(f.read())

dis.dis(code)
```

**What the output looks like** (excerpt from GameSim):

```
  9      26 LOAD_CONST               2 ('')
         28 LOAD_METHOD              6 (join)
         50 LOAD_CONST               3 (<code object <genexpr> ...>)
         52 MAKE_FUNCTION            0
         54 LOAD_CONST               4 (71, 97, 109, 101, 83, 105, 109, ...)
         ...

 11     146 LOAD_CONST               2 ('')
        148 LOAD_METHOD              6 (join)
        170 LOAD_CONST               7 (<code object <genexpr> ...>)
        172 MAKE_FUNCTION            0
        174 LOAD_CONST               8 (70, 76, 65, 71, 123, 115, 116, 114, ...)
```

You can see the chr arrays directly in the `LOAD_CONST` lines. Even without decompilation, the data is right there.

---

## Step 4 — Read What You Recovered

Now you have either decompiled Python source or bytecode disassembly. Apply the skills from Levels 1–4.

The example below uses `GameSim.exe`. Here is what an analyst would find and how they would work through it.

---

### Finding 1 — String Pool (Level 4 skills)

The bytecode disassembly shows a list of chr arrays being built. Extract each tuple and decode it:

```python
# Line 11 in bytecode: LOAD_CONST (70, 76, 65, 71, 123, 115, 116, 114, 49, 110, 103, 115, 95, 52, 114, 51, 95, 51, 97, 115, 121, 125)
pool_entry_2 = ''.join(chr(x) for x in [70,76,65,71,123,115,116,114,49,110,103,115,95,52,114,51,95,51,97,115,121,125])
print(pool_entry_2)
```

Output:

```
FLAG{str1ngs_4r3_3asy}
```

Decode all nine entries:

```python
pools = [
    [71,97,109,101,83,105,109,32,118,49,46,51,46,51,55],
    [66,85,73,76,68,45,50,48,50,52,45,65,76,80,72,65,45,88],
    [70,76,65,71,123,115,116,114,49,110,103,115,95,52,114,51,95,51,97,115,121,125],
    [104,117,110,116,101,114,50,95,105,110,116,101,114,110,97,108,95,100,101,98,117,103],
    [104,116,116,112,58,47,47,103,97,109,101,115,101,114,118,101,114,46,105,110,116,101,114,110,97,108,47,97,112,105,47,118,50,47,97,117,116,104],
    [88,88,88,88,45,49,51,51,55,45,66,69,69,70,45,68,69,65,68,45,67,48,68,69],
    [80,108,97,121,101,114,49],
    [100,101,95,119,97,114,101,104,111,117,115,101],
    [100,101,97,116,104,109,97,116,99,104],
]

for i, p in enumerate(pools):
    print(f'  index {i}: {"".join(chr(x) for x in p)}')
```

Output:

```
  index 0: GameSim v1.3.37
  index 1: BUILD-2024-ALPHA-X
  index 2: FLAG{str1ngs_4r3_3asy}
  index 3: hunter2_internal_debug
  index 4: http://gameserver.internal/api/v2/auth
  index 5: XXXX-1337-BEEF-DEAD-C0DE
  index 6: Player1
  index 7: de_warehouse
  index 8: deathmatch
```

In one pool you found: a hidden flag, a credential labeled `internal_debug`, a URL the program connects to, and a license key. All hidden inside chr arrays.

---

### Finding 2 — XOR-Encoded Strings (Level 2 skills)

The source also contains two byte arrays:

```python
_HM  = bytes([0xE2,0xC3,0xCE,0xCE,0xCF,0xC4,0xE7,0xD9,0xCD])
_ELM = bytes([0xCF,0xC6,0xC3,0xC7,0xC3,0xC4,0xCB,0xDE,0xCF,0xCE])
```

These are XOR-encoded with key `0xAA`. Decode them:

```python
key = 0xAA

hidden_msg = ''.join(chr(b ^ key) for b in [0xE2,0xC3,0xCE,0xCE,0xCF,0xC4,0xE7,0xD9,0xCD])
eliminated = ''.join(chr(b ^ key) for b in [0xCF,0xC6,0xC3,0xC7,0xC3,0xC4,0xCB,0xDE,0xCF,0xCE])

print(hidden_msg)   # → HiddenMsg
print(eliminated)   # → eliminated
```

The XOR key `0xAA` appears near the usage site in the source as `_XD(_HM, 0xAA)`. The key is passed in plainly — another common obfuscator habit.

---

### Finding 3 — Hidden exec() (Level 3 skills)

Inside the state machine, there is an exec call:

```python
exec(''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41]))
```

Decode the chr array before running anything:

```python
hidden_exec = ''.join(chr(x) for x in [112,114,105,110,116,40,39,32,32,71,79,33,39,41])
print(hidden_exec)   # → print('  GO!')
```

Harmless here. But in real malware, the exec payload is what matters most. Always print it first.

---

### Finding 4 — Fake Dead Functions (Level 3 skills)

The file contains two functions that are defined but never called:

```python
def _lIlIlIlI(lIlI):
    _lll = lIlI ^ (lIlI >> 0x03)
    _llI = _lll & 0xFF
    return _llI ^ _DEAD1       # _DEAD1 = 0xDEAD

def _IlIlIlIl(lI1l, Il1l):
    if _OPF(0):                 # _OPF always returns False
        return lI1l ^ Il1l ^ _DEAD2   # _DEAD2 = 0xC0FFEE
    return None
```

Both have junk-sounding names and reference `_DEAD1` and `_DEAD2` — constants named to look important. Neither is ever called. Delete them.

---

### Finding 5 — Opaque Predicates (Level 4 skills)

```python
_OPT = lambda lI, Il: ((lI * lI) + (Il * Il)) >= 0   # always True
_OPF = lambda lI:     (lI + 1) * (lI + 1) < 0        # always False
```

`_OPT` — the sum of two squares is always >= 0. Always True.

`_OPF` — a squared value is always >= 0, never < 0. Always False.

These are used throughout the code. Everywhere you see `if _OPT(...)`, the block always runs. Everywhere you see `if _OPF(...)`, the block never runs.

---

## Full Recovery Summary

After applying all five levels of analysis to `GameSim.exe`:

```
Recovered via strings scan:    PyInstaller version, Python 3.11, script name
Recovered via extraction:      game_sim.pyc
Recovered via dis.dis():       chr array constants, all pool entries visible
Recovered via chr decode:      9 strings including flag, URL, credential, license key
Recovered via XOR decode:      "HiddenMsg", "eliminated" (key 0xAA)
Recovered via exec decode:     print('  GO!')
Stripped:                      2 dead functions, all opaque predicates
Readable function:             state machine → 5-state game loop
```

---

## What Comes Next — Nuitka and Ghidra

If the tool used was Nuitka instead of PyInstaller, you would not get a `.pyc` file. The Python was compiled all the way down to C, then to a native binary. There are no chr arrays visible in the bytecode. Everything runs as machine code.

That is where Ghidra comes in. Ghidra is a free reverse engineering tool made by the NSA. It disassembles native binaries — Windows EXEs, Linux ELFs, anything compiled. You load the EXE, Ghidra disassembles it to assembly, and you read it from there.

This is a significantly harder skill and needs its own level. It is planned for the next section and will cover:

- Loading an EXE into Ghidra
- Reading assembly and C pseudo-code
- Finding string references and function calls
- Identifying obfuscation in compiled code

---

## Tools Reference

```
pyinstxtractor-ng   pip install pyinstxtractor-ng
                    Extracts PyInstaller EXEs to .pyc files

decompyle3          pip install decompyle3
                    Decompiles .pyc back to Python (up to ~3.10)

uncompyle6          pip install uncompyle6
                    Decompiles .pyc back to Python (up to ~3.8)

dis (built-in)      import dis, marshal
                    Disassembles .pyc to bytecode — works on all Python versions

strings (Linux/WSL) strings GameSim.exe
                    Prints all readable text from a binary

Ghidra              https://github.com/NationalSecurityAgency/ghidra
                    Disassembler and decompiler for native binaries — free
```

---

## You Learned

- PyInstaller bundles Python + script + interpreter into one EXE — extractable
- Run a strings scan first: `_MEIPASS`, `PYZ.pyz` = PyInstaller; Nuitka = none of these
- Use pyinstxtractor-ng to extract the .pyc files
- If the decompiler fails, use `dis.dis()` — it always works and shows all constants
- The chr arrays, XOR buffers, exec payloads, and string pools all survive in the bytecode
- Apply Levels 1–4 to what you recover — the same techniques work
- Nuitka-compiled code needs Ghidra — a separate level

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 4](level-4.md) &nbsp;|&nbsp; Level 5

---

[References](references.md)
