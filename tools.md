# Tools Quick Reference

**Navigation:** &nbsp; [Home](README.md)

Every command you need, one per line. No explanations — just the commands.
Full context is in the level files.

---

## Install Everything at Once

```
pip install pyinstxtractor-ng decompyle3 uncompyle6 flare-floss vulture pyflakes
```

---

## Packer Identification

```bash
# Scan for strings + PyInstaller fingerprints (look for _MEIPASS, PYZ.pyz)
floss target.exe --only static

# GUI alternative — drag and drop, identifies packer instantly
# Download: https://github.com/horsicq/Detect-It-Easy/releases
```

---

## PyInstaller — Extract

```bash
# Extract .pyc files from a PyInstaller EXE
pyinstxtractor-ng target.exe

# Output folder: target.exe_extracted/
# Your script will be: target.exe_extracted/yourscript.pyc
```

---

## Decompile .pyc → Python Source

```bash
# Python 3.8 or older
uncompyle6 script.pyc > recovered.py

# Python 3.9 – 3.10
decompyle3 script.pyc > recovered.py

# Python 3.11+ (decompyle3 fails)
# Option 1: web tool — upload .pyc at https://pylingual.io
# Option 2: bytecode disassembly (see below)
```

---

## Disassemble .pyc → Bytecode (always works, any version)

```python
python -c "
import dis, marshal
with open('script.pyc', 'rb') as f:
    f.read(16)
    dis.dis(marshal.loads(f.read()))
"
```

---

## Decode — One-Liners

```bash
# chr() array decode
python -c "print(''.join(chr(x) for x in [72,101,108,108,111]))"

# Base64 decode
python -c "import base64; print(base64.b64decode(b'SGVsbG8=').decode())"

# XOR decode (replace key and byte list)
python -c "k=0xAA; print(''.join(chr(b^k) for b in [0xE2,0xC3,0xCE]))"

# Evaluate a number expression
python -c "print(0b1010 ^ 0o17 ^ 0xFF)"

# Hex escape string — Python handles this automatically
python -c "print('\x48\x65\x6c\x6c\x6f')"
```

---

## Web Tools (no install needed)

**CyberChef** — https://gchq.github.io/CyberChef/

Search for a recipe in the left panel, drag it into the middle, paste your input on the right.

---

### From Charcode — Delimiter setting

The **Delimiter** tells CyberChef how the numbers in your input are separated.

| What your input looks like | Delimiter to pick |
|----------------------------|-------------------|
| `71,97,109,101` | Comma |
| `71 97 109 101` | Space |
| `71;97;109;101` | Semi-colon |
| Not sure | Auto |

Python chr arrays use commas — pick **Comma**.
If you are not sure, pick **Auto** and CyberChef will figure it out.

---

### From Charcode — Base setting

The **Base** tells CyberChef what number system the values are written in.

| What you see in the code | Base | Example |
|--------------------------|------|---------|
| Plain numbers, no prefix | 10 (decimal) | `71, 97, 109` |
| `0x` prefix, or letters a–f mixed in | 16 (hex) | `0x47, 0x61` or `47, 61, 6d` |
| `0b` prefix | 2 (binary) | `0b1000111` |
| `0o` prefix | 8 (octal) | `0o107` |

**How to tell which base your numbers are in:**

- If the numbers are plain integers under 128 with no letters → **Base 10**. This is by far the most common case. All the chr arrays in this guide are Base 10.
- If you see letters like `a b c d e f` mixed in with the numbers, or the source code had `0x` before them → **Base 16**.
- If the source code had `0b` or `0o` prefixes → Base 2 or 8. Strip the prefix first, then paste.

**Quick check:** paste the number list into the input box. If the output is readable text, the base is correct. If it is garbage, try Base 16.

---

### Other recipes

```
Base64 decode → "From Base64" recipe — no settings needed, just paste
XOR decode    → "XOR" recipe — set Key to your key value (e.g. AA), Key format: Hex
Hex decode    → "From Hex" recipe — Delimiter: Auto
```

**Chaining:** click the **+** button under any recipe to add another one below it.
Recipes run top to bottom — output of one feeds into the next.

Example chain: input is Base64, the decoded result is then XOR'd:
```
From Base64 → XOR (key AA, Hex)
```

---

**Pylingual** — https://pylingual.io

Upload a `.pyc` file → get Python source back. Works on Python 3.11+ where decompyle3 fails. Always choose **Patch Python** tab.

---

## Find Dead Code in a Python File

```bash
# Find unused functions, variables, imports
vulture script.py

# Find unused imports and undefined names
pyflakes script.py
```

---

## py2exe / cx_Freeze — Extract

```bash
# Both pack .pyc files into a zip — just unzip it
# py2exe: look for library.zip in the same folder as the EXE
# cx_Freeze: look for frozen_application_bits.zip

python -c "
import zipfile
with zipfile.ZipFile('library.zip') as z:
    z.extractall('extracted/')
"
# Then decompile the .pyc files inside
```

---

## Full Pipeline — PyInstaller EXE to Readable Python

```bash
# 1. Confirm it is PyInstaller
floss target.exe --only static 2>nul | findstr /i "MEIPASS PYINSTALLER PYZ sgame pyiboot"

# 2. Extract
pyinstxtractor-ng target.exe

# 3a. Decompile (Python <= 3.10)
decompyle3 target.exe_extracted/script.pyc > recovered.py

# 3b. Disassemble (Python 3.11+)
python -c "import dis,marshal; f=open('target.exe_extracted/script.pyc','rb'); f.read(16); dis.dis(marshal.loads(f.read()))"

# 4. Decode strings from the bytecode constants
python -c "print(''.join(chr(x) for x in [<paste the tuple here>]))"

# 5. Apply levels 1–4 to the recovered source
```

---

## Tools Summary

| Tool | Install | What it does |
|------|---------|--------------|
| `pyinstxtractor-ng` | `pip install pyinstxtractor-ng` | Extracts PyInstaller EXEs |
| `decompyle3` | `pip install decompyle3` | Decompiles .pyc (up to Python 3.10) |
| `uncompyle6` | `pip install uncompyle6` | Decompiles .pyc (up to Python 3.8) |
| `floss` | `pip install flare-floss` | Finds strings in binaries |
| `vulture` | `pip install vulture` | Finds dead Python code |
| `pyflakes` | `pip install pyflakes` | Finds unused imports |
| Detect It Easy | Download from GitHub | GUI packer identifier |
| CyberChef | Web (no install) | Decode chr/base64/XOR/hex |
| Pylingual | Web (no install) | Decompile Python 3.11+ .pyc |

---

**Navigation:** &nbsp; [Home](README.md)
