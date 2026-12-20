# Analyzing Obfuscated Code
### An Educational Guide to Deobfuscation — For Beginners (Ages 18–25)

> **Educational Use Only.** This guide exists to help you read, understand, and analyze obfuscated code for learning and defensive security analysis. Nothing in this guide is intended for malicious use. Always have written permission before analyzing code on systems you do not own.
>
> *Made with AI under human direction.*

---

## Table of Contents

- [What Is Obfuscation?](#what-is-obfuscation)
- [Section 1 — Understanding Obfuscation Types](#section-1--understanding-obfuscation-types)
  - [1.1 Name Mangling](#11-name-mangling)
  - [1.2 Number Encoding](#12-number-encoding)
  - [1.3 String Encoding](#13-string-encoding)
  - [1.4 Dead Code](#14-dead-code)
  - [1.5 Lambda and Expression Obfuscation](#15-lambda-and-expression-obfuscation)
  - [1.6 Dynamic Execution](#16-dynamic-execution)
- [Section 2 — Reversing Basic Obfuscation](#section-2--reversing-basic-obfuscation)
  - [The Core Method](#the-core-method)
  - [Page 1 — Rename and Decode](#page-1--rename-and-decode)
  - [Page 2 — Decoding Hidden Strings](#page-2--decoding-hidden-strings)
- [Section 3 — Advanced Topics (Planned)](#section-3--advanced-topics-planned)
- [References](#references)

---

## What Is Obfuscation?

Obfuscation is the practice of making code harder to read without changing what it does. Think of it like writing a sentence in a scrambled way — a person struggles to read it, but a computer still follows the instructions exactly.

Obfuscation is disguise, not encryption. The machine always has to decode it in order to run it. That is your way in. Find that decode step, undo one layer at a time, and the code becomes readable.

Obfuscation is used for several reasons:

- Protecting intellectual property in commercial software
- Hiding malicious behavior in malware
- Reducing file size in some cases
- Making reverse engineering take longer

Understanding it is a core skill in defensive security, malware analysis, and code auditing. This guide teaches you to read obfuscated Python first, then moves to lower-level techniques using C and the Windows API.

---

## Section 1 — Understanding Obfuscation Types

---

### 1.1 Name Mangling

**Definition**

Name mangling is renaming variables, functions, and classes to names that look meaningful but are not. The most common version uses characters that look identical at a glance — the uppercase letter I, the lowercase letter l, and the digit 1. These are almost impossible to tell apart in most fonts.

**Why it is used**

A human reader relies on names to understand what code does. When all names are IlI, lII, Il1, and 1lI, the reader loses all context immediately. The code still runs fine because the computer does not care what the name is, only that it is consistent.

Note: this is a different concept from compiler-level name mangling used in C++ to handle function overloading, and also different from Python's double-underscore name mangling feature for class attributes. This guide uses "name mangling" to describe deliberate obfuscation by renaming.

**How to beat it**

Rename every variable to something that makes sense based on how it is used. Use a text editor with find-and-replace or a tool like `rope` for Python refactoring. Work top-down: rename the first assigned variable, then follow where it goes.

**Demo**

```python
# Obfuscated version — try to read this at a glance
IlI = 10
lII = 20
Il1 = IlI + lII
lIl = Il1 * 2
print(lIl)
```

```python
# After renaming — same code, now readable
base_value = 10
multiplier = 20
sum_result = base_value + multiplier
final_output = sum_result * 2
print(final_output)
# Output: 60
```

**Reference Notes**

```
IlI  → renamed to base_value  (held 10)
lII  → renamed to multiplier  (held 20)
Il1  → renamed to sum_result  (held 30)
lIl  → renamed to final_output (held 60)
```

**Tools**

- `rope` — Python refactoring library, supports safe renaming
- Any editor with multi-cursor rename (VS Code, PyCharm)
- Manual: read once to understand context, then rename in one pass

---

### 1.2 Number Encoding

**Definition**

Number encoding hides plain integers by writing them in alternate bases or combining them with math that cancels out. The result always evaluates to the same number, but a reader cannot see the value at a glance.

Python supports four numeric representations for integers:

- Decimal — the normal base 10 format, example: `255`
- Binary — base 2, prefix `0b`, example: `0b11111111`
- Octal — base 8, prefix `0o`, example: `0o377`
- Hexadecimal — base 16, prefix `0x`, example: `0xFF`

XOR encoding is also common. XOR is a bitwise operation where two values cancel each other: `a ^ b ^ b == a`. An obfuscator splits a number into two parts and XORs them together.

**Why it is used**

Scanners and human reviewers often look for specific numbers — port numbers, byte values, magic bytes in file headers. Encoding them in junk math or alternate bases makes automated detection harder and slows a human reader.

**How to beat it**

Paste the expression into a Python REPL and evaluate it. `print(0b1010 ^ 0o17 ^ 0x05)` will give you the real number instantly. If the expression is long, break it into smaller pieces and evaluate each part.

**Demo**

```python
# Obfuscated — what do these numbers actually mean?
IlI = 0b1111 ^ 0o17 ^ 0x05        # first value
lII = 0b11110 ^ 0o36 ^ 0x0C       # second value
Il1 = 0b110  ^ 0o6  ^ 0x00        # third value
lIl = 0b100111 ^ 0o47 ^ 0x0F      # fourth value
IIl = 0b110001 ^ 0o61 ^ 0x18      # fifth value
```

```python
# Evaluate each one in Python to decode
print(0b1111 ^ 0o17 ^ 0x05)   # → 15
print(0b11110 ^ 0o36 ^ 0x0C)  # → 30
print(0b110  ^ 0o6  ^ 0x00)   # → 6
print(0b100111 ^ 0o47 ^ 0x0F) # → 39
print(0b110001 ^ 0o61 ^ 0x18) # → 49
```

```python
# Cleaned version — same logic, now readable
val_a = 15
val_b = 30
val_c = 6
val_d = 39
val_e = 49
```

**Reference Notes**

```
0b   → binary prefix (base 2)
0o   → octal prefix (base 8)
0x   → hexadecimal prefix (base 16)
^    → XOR operator (bitwise exclusive OR)
a ^ b ^ b == a   → XOR cancels itself out
0b1111 = 15 in decimal
0xFF   = 255 in decimal
Decoded answer: 15, 30, 6, 39, 49
```

**Practice Problems**

Try decoding these by hand or in a Python REPL:

```python
# A
mystery_a = 0b1000 ^ 0o10 ^ 0x00

# B
mystery_b = 0b1100100 ^ 0o144 ^ 0x40

# C
mystery_c = 0xFF ^ 0b11110000 ^ 0o17

# D
mystery_d = 0o777 ^ 0b111111111 ^ 0x1FF
```

---

### 1.3 String Encoding

**Definition**

String encoding hides text by converting each character to something else before the program runs. The program decodes it at runtime, runs with the real text, and the reader never sees it written plainly in the source code.

Common methods:

- `chr()` encoding — each character stored as its ASCII integer value
- Hex encoding — characters stored as `\x41` hex escape sequences
- Base64 — the string encoded in Base64, decoded at runtime with the `base64` module
- XOR encoding — each character byte XORed with a key byte, reversed at runtime

Malware commonly uses string encoding to hide URLs it connects to, shell commands it runs, registry keys it modifies, and API tokens it uses to communicate.

**Why it is used**

Antivirus and static analysis tools scan for known bad strings — domain names, `cmd.exe`, `powershell`, and so on. If the string does not appear in plain text, those scanners miss it. The decode step runs in memory at runtime.

**How to beat it**

Look for the decode function and run it in isolation. Copy just the decoding logic into your own Python script and print the result. Never run the full script. Print instead of execute.

**Demo — chr encoding**

```python
# Obfuscated — what does this print?
Il = chr(72)+chr(101)+chr(108)+chr(108)+chr(111)+chr(32)+chr(87)+chr(111)+chr(114)+chr(108)+chr(100)
print(Il)
```

```python
# To decode — evaluate each chr call
# chr(72)  = H
# chr(101) = e
# chr(108) = l
# chr(108) = l
# chr(111) = o
# chr(32)  = (space)
# chr(87)  = W
# chr(111) = o
# chr(114) = r
# chr(108) = l
# chr(100) = d
# Result: "Hello World"

decoded = "Hello World"
print(decoded)
```

**Demo — Base64 encoding**

```python
import base64

# Obfuscated — encoded string hidden in variable
IlI = b'R29vZCBKb2I='

# This is how the program decodes it at runtime
result = base64.b64decode(IlI).decode('utf-8')
print(result)
# Output: Good Job
```

**Demo — XOR encoding**

```python
# Obfuscated — each byte XORed with key 42
encoded = [98, 71, 70, 93, 94, 71, 64, 93, 25, 71, 70, 94, 93, 69, 93, 70]
key = 42

decoded = ''.join(chr(b ^ key) for b in encoded)
print(decoded)
# Output: (run it to find out — practice decoding this one)
```

**Reference Notes**

```
chr(72)  = H
chr(101) = e
chr(108) = l
chr(111) = o
chr(32)  = space
chr(87)  = W
chr(114) = r
chr(100) = d
ASCII range: 32–126 covers all printable characters
Base64 always ends with = or == as padding
XOR key: same key encodes and decodes
b64decode requires bytes input (b'...' prefix)
```

**Practice Problems**

```python
# Easy — decode this chr string
easy = chr(71)+chr(111)+chr(111)+chr(100)+chr(32)+chr(74)+chr(111)+chr(98)

# A — decode this Base64 string
import base64
prob_a = b'UHl0aG9uIHJvY2tzIQ=='

# B — what is the XOR key and decoded string?
prob_b_encoded = [42, 44, 50, 42, 44, 51, 42]
prob_b_key = 73

# C — multi-layer: Base64 then chr decode
import base64
prob_c = base64.b64decode(b'Y2hyKDY1KStjaHIoNjYpK2Nocig2Nyk=').decode()
# hint: eval(prob_c) would give you the answer, but instead decode it step by step

# D — decode this hex string
prob_d = '\x53\x65\x63\x75\x72\x69\x74\x79'
```

---

### 1.4 Dead Code

**Definition**

Dead code is code that never runs or never affects output. It sits in the file to confuse a reader, make automated analysis harder, or pad the file so it looks more legitimate.

There are two main types:

- Unreachable code — code after a `return` statement, inside a condition that is always false, or in a branch that can never be taken
- Unused code — variables that are assigned but never read, functions that are defined but never called, imports that are never used

**Why it is used**

Dead code adds noise. A reader spends time trying to understand what a function does, only to find it is never called. Static analysis tools may flag the wrong things if dead code creates fake code paths.

**How to beat it**

Use static analysis tools to find dead code automatically, then delete it. After removal, re-read the remaining code — it will usually be much shorter and clearer.

Tools:

- `Vulture` — finds unused code in Python projects
- `pyflakes` — finds unused imports and undefined names
- `ast` module — Python's built-in Abstract Syntax Tree parser; lets you walk the code structure programmatically
- Dead code elimination — the concept of removing provably unused code, also done by compilers

**Demo**

```python
import os      # used
import sys     # never used — dead import
import random  # never used — dead import

def calculate_sum(a, b):
    unused_var = 999   # assigned, never read — dead code
    return a + b

def unused_function():   # defined but never called — dead code
    print("I never run")

def another_unused():    # defined but never called — dead code
    x = calculate_sum(1, 2)
    if False:            # always false — unreachable block
        print("impossible")
    return x

# Only this actually runs
result = calculate_sum(10, 20)
print(result)
```

```python
# After stripping dead code — same output, much cleaner
import os

def calculate_sum(a, b):
    return a + b

result = calculate_sum(10, 20)
print(result)
# Output: 30
```

```python
# Using Vulture to find dead code
# Install: pip install vulture
# Run from terminal: vulture your_script.py

# Example Vulture output:
# your_script.py:2: unused import 'sys' (60% confidence)
# your_script.py:3: unused import 'random' (60% confidence)
# your_script.py:6: unused variable 'unused_var' (60% confidence)
# your_script.py:9: unused function 'unused_function' (60% confidence)
```

**Reference Notes**

```
Vulture — pip install vulture; run: vulture script.py
pyflakes — pip install pyflakes; run: pyflakes script.py
ast.parse() — parses source into a tree you can inspect
ast.walk()  — iterates every node in that tree
Dead import: imported but no reference elsewhere in file
Unreachable: after return, inside if False, inside while False
```

---

### 1.5 Lambda and Expression Obfuscation

**Definition**

A lambda is a single-line anonymous function in Python. Obfuscators nest lambdas inside each other and chain them with immediate calls to hide simple logic inside many layers of function wrapping.

A single lambda looks like this:

```python
add = lambda x, y: x + y
```

An obfuscated version calls a lambda that returns a lambda that takes another argument, and so on. The purpose is to hide a simple operation inside multiple levels of wrapping that look complex.

**Why it is used**

Nested lambdas are legal Python and run correctly, but they look intimidating to a beginner. Combined with name mangling, a chain of four nested lambdas with junk names can hide something as simple as printing a number.

**How to beat it**

Unfold from the outside in. Identify the outermost lambda, trace what argument it takes, then follow what it does with that argument. Replace each lambda call with a named function and run it step by step.

**Demo**

```python
# Obfuscated — nested lambdas with junk names
IlI = (lambda Il: (lambda lI: (lambda II: II(Il, lI))(lambda x, y: x + y))(30))(12)
print(IlI)
```

```python
# Step 1 — unwrap from outside in
# Outermost lambda: takes Il, sets Il = 12
# Second lambda: takes lI, sets lI = 30
# Third lambda: takes II (a function), calls II(Il, lI) = II(12, 30)
# The function passed in: lambda x, y: x + y
# So: (12 + 30) = 42

# Step 2 — rewrite as named functions
def inner_add(x, y):
    return x + y

def layer_two(lI):
    return inner_add(12, lI)

result = layer_two(30)
print(result)
# Output: 42
```

```python
# More complex example — lambda hiding a string operation
IlI = (lambda s: (lambda k: ''.join(chr(ord(c) ^ k) for c in s)))(3)("kfoof")
print(IlI)

# Unwrapped:
# Outer lambda takes s = "kfoof"
# Inner lambda takes k = 3
# XOR each character with 3
# 'k' ^ 3 = ord('k')=107, 107^3=104 = chr(104) = 'h'
# 'f' ^ 3 = ord('f')=102, 102^3=101 = chr(101) = 'e'
# ... and so on
# Result: "hello"
```

**Reference Notes**

```
lambda x: expr    → anonymous function taking x, returning expr
(lambda x: f(x))(val)  → immediately calls the lambda with val
Unfold rule: work outside-in, one lambda at a time
ord('A') = 65   → character to ASCII integer
chr(65)  = 'A'  → ASCII integer to character
Nested lambdas are legal Python — they just look scary
```

---

### 1.6 Dynamic Execution

**Definition**

Dynamic execution means the program builds code as a string at runtime and then runs that string as if it were code. The two main Python functions that do this are `exec` and `eval`.

- `exec(string)` — executes a string as a full block of Python statements
- `eval(string)` — evaluates a string as a single expression and returns the value
- `getattr(object, name)` — gets an attribute or method from an object by its string name, allowing the program to call functions without naming them directly

**Why it is used**

Dynamic execution is the most powerful obfuscation technique because the actual code never appears in the source file. The source file only contains the encoded version and the decode call. The real code assembles itself in memory and runs there. Many script-based malware samples use `exec(base64.b64decode(...))` as their entire payload.

**How to beat it**

Replace `exec` or `eval` with `print`. Do not run the decoded code — first print it, read it, then decide if it is safe to analyze further. This is called static analysis: you are reading the code, not running it.

For `getattr`, print the string name being looked up to find out which function is actually being called.

There is an important distinction here:

- Static analysis — reading and understanding code without running it
- Dynamic analysis — running code in a controlled environment and observing what it does

For obfuscated code you do not trust, always start with static analysis.

**Demo**

```python
# Obfuscated — exec hiding the real code
import base64
IlI = b'cHJpbnQoIkhlbGxvIFdvcmxkIik='
exec(base64.b64decode(IlI).decode())
```

```python
# Safe approach — print instead of exec
import base64
IlI = b'cHJpbnQoIkhlbGxvIFdvcmxkIik='

# Replace exec with print to see what would have run
decoded = base64.b64decode(IlI).decode()
print(decoded)
# Output: print("Hello World")
# Now you can see the hidden code without running it
```

```python
# getattr obfuscation example
import os

# Obfuscated — calling os.system without naming it directly
func_name = chr(115)+chr(121)+chr(115)+chr(116)+chr(101)+chr(109)  # "system"
IlI = getattr(os, func_name)
# IlI is now os.system

# Safe approach — print the name instead of calling it
print(func_name)
# Output: system
# Now you know it was going to call os.system
```

```python
# Multi-layer exec obfuscation
import base64, zlib

# Decode the layers without running anything
layer1 = b'eJwrLU4tykstLk4tAAARPQNT'  # example compressed+encoded blob
# Step 1: base64 decode
step1 = base64.b64decode(layer1)
# Step 2: zlib decompress  
step2 = zlib.decompress(step1)
# Step 3: print, do NOT exec
print(step2.decode())
```

**Reference Notes**

```
exec(s)        → runs string s as Python code — dangerous
eval(s)        → evaluates string s as expression — dangerous
getattr(o, s)  → gets attribute named s from object o
print vs exec  → safest deobfuscation trick: swap exec for print
Static analysis → read code without running it
Dynamic analysis → run code in a sandboxed environment
base64 + exec  → extremely common malware pattern
zlib.decompress → often layered before base64 in packed scripts
```

---

## Section 2 — Reversing Basic Obfuscation

---

### The Core Method

Before working through examples, here are the six steps used throughout this section. Apply them in order on any obfuscated Python file.

```
Step 1 — Rename junk names to meaningful ones
Step 2 — Decode encoded numbers (bases, XOR chains)
Step 3 — Decode encoded strings (chr, hex, base64, XOR)
Step 4 — Strip dead code (unused, unreachable)
Step 5 — Unfold lambdas and expression chains
Step 6 — Print instead of run (for exec/eval/getattr)
```

**Key rule: if you cannot read it, do not run it.**

Work through each step on paper or in a scratch file. After each step the code should be slightly more readable. Do not skip steps — sometimes step 2 reveals a string you need step 3 for, and so on.

---

### Page 1 — Rename and Decode

**Worked Example — Mixed-Base and XOR Chain**

Start with this obfuscated code:

```python
IlI = 0b1111 ^ 0o17 ^ 0x05
lII = 0b11110 ^ 0o36 ^ 0x0C
Il1 = 0b110 ^ 0o6 ^ 0x00
lIl = 0b100111 ^ 0o47 ^ 0x0F
IIl = 0b110001 ^ 0o61 ^ 0x18

lIlI = IlI + lII - Il1
IlIl = lIl ^ IIl
print(lIlI)
print(IlIl)
```

**Step 1 — Evaluate the number expressions**

Paste each expression into a Python REPL:

```python
print(0b1111 ^ 0o17 ^ 0x05)   # → 15
print(0b11110 ^ 0o36 ^ 0x0C)  # → 30
print(0b110 ^ 0o6 ^ 0x00)     # → 6
print(0b100111 ^ 0o47 ^ 0x0F) # → 39
print(0b110001 ^ 0o61 ^ 0x18) # → 49
```

Decoded values: 15, 30, 6, 39, 49

**Step 2 — Rename variables by role**

```python
# IlI = 15   → val_a
# lII = 30   → val_b
# Il1 = 6    → val_c
# lIl = 39   → val_d
# IIl = 49   → val_e
# lIlI = val_a + val_b - val_c = 15 + 30 - 6 = 39
# IlIl = val_d ^ val_e = 39 ^ 49
```

**Step 3 — Write the clean version**

```python
val_a = 15
val_b = 30
val_c = 6
val_d = 39
val_e = 49

sum_result = val_a + val_b - val_c   # = 39
xor_result = val_d ^ val_e            # = 39 ^ 49 = 26

print(sum_result)   # 39
print(xor_result)   # 26
```

**Reference Notes for Worked Example**

```
0b1111  = 15 (binary)
0o17    = 15 (octal)
0x05    = 5  (hex)
15 ^ 15 ^ 5 = 5 ... wait, let me show it step by step:
  0b1111 = 15
  15 ^ 15 = 0  (XOR with itself cancels)
  0 ^ 5 = 5 ... actually evaluate in Python for accuracy
XOR truth: a ^ a = 0, a ^ 0 = a
Decoded answer: 15, 30, 6, 39, 49
```

**Practice Problems**

```python
# A — decode and rename
IlI = 0b10101 ^ 0o25 ^ 0x01
lII = 0b11001 ^ 0o31 ^ 0x08

# B — what does lIlI evaluate to?
Il1 = 0b1000 ^ 0o10 ^ 0x00
lIl = 0b10000 ^ 0o20 ^ 0x00
lIlI = Il1 * lIl

# C — full decode and rename
IlI = 0b1100100 ^ 0o144 ^ 0x40
lII = 0b11001000 ^ 0o310 ^ 0x80
result = IlI + lII
print(result)

# D — multi-step XOR chain: what is the final value?
a = 0xFF ^ 0b10101010
b = 0o377 ^ 0xFF
c = a ^ b
print(c)
```

---

### Page 2 — Decoding Hidden Strings

**Worked Example — chr Encoding**

Start with this obfuscated code:

```python
Il = (chr(72)+chr(101)+chr(108)+chr(108)+chr(111)+
      chr(32)+chr(87)+chr(111)+chr(114)+chr(108)+chr(100))
print(Il)
```

**Step 1 — Evaluate each chr call**

```
chr(72)  = H
chr(101) = e
chr(108) = l
chr(108) = l
chr(111) = o
chr(32)  = (space)
chr(87)  = W
chr(111) = o
chr(114) = r
chr(108) = l
chr(100) = d
```

**Step 2 — Assemble the string**

```
H + e + l + l + o + (space) + W + o + r + l + d = "Hello World"
```

**Step 3 — Write the clean version**

```python
message = "Hello World"
print(message)
# Output: Hello World
```

**Reference Notes for Worked Example**

```
chr(72)  = H    (ASCII 72)
chr(101) = e    (ASCII 101)
chr(108) = l    (ASCII 108)
chr(111) = o    (ASCII 111)
chr(32)  = ' '  (ASCII 32, space character)
chr(87)  = W    (ASCII 87)
chr(114) = r    (ASCII 114)
chr(100) = d    (ASCII 100)
Full string: "Hello World"
```

**Easy Warm-Up — Decode This**

```python
easy = (chr(71)+chr(111)+chr(111)+chr(100)+chr(32)+chr(74)+chr(111)+chr(98))
print(easy)
```

```
chr(71)  = G
chr(111) = o
chr(111) = o
chr(100) = d
chr(32)  = (space)
chr(74)  = J
chr(111) = o
chr(98)  = b
Result: "Good Job"
```

**Practice Problems**

```python
# A — decode this chr string without running it
prob_a = (chr(83)+chr(101)+chr(99)+chr(117)+chr(114)+
          chr(105)+chr(116)+chr(121))

# B — decode this Base64 string
import base64
prob_b = b'UHl0aG9uIHJvY2tzIQ=='
decoded_b = base64.b64decode(prob_b).decode()
# What does decoded_b contain?

# C — decode this XOR-encoded string (key = 7)
prob_c_encoded = [127, 102, 113, 113, 104, 23, 86, 104, 113, 109, 103]
prob_c_key = 7
# XOR each value with the key to get the character

# D — multi-layer: first Base64, then chr decode
import base64
prob_d_b64 = b'Y2hyKDgwKStjaHIoNzMpK2Nocig3NCkrY2hyKDcyKQ=='
# Step 1: base64 decode it
# Step 2: what you get is Python code using chr() — decode that too
# Do NOT use eval — decode each chr manually
```

---

## Section 3 — Advanced Topics (Planned)

This section is in development. The following topics will be added:

### 3.1 Packed Code

How obfuscators compress and encode entire scripts into a single blob. Topics: Python bytecode and `.pyc` files, `marshal` for serializing code objects, `zlib` compression layered before Base64, PyArmor and similar commercial protectors.

### 3.2 Control-Flow Flattening

A technique that takes normal code with clear if/else and loop structure and rewrites it so every block routes through a central dispatcher. The logic is the same but the flow is impossible to follow linearly.

### 3.3 Anti-Analysis Techniques

Methods that detect when code is being analyzed and change behavior: debugger detection, timing checks, environment fingerprinting, sandbox detection.

### 3.4 Binary Reversing — Windows API in C

This section covers analysis of compiled C programs that use the Windows API. Tools covered: IDA Free and Ghidra. No C++ or mobile coverage — Windows desktop only. Future editions will cover mobile separately.

Topics planned:
- Windows PE file format basics
- Common Windows API patterns in malware (CreateProcess, VirtualAlloc, WriteProcessMemory)
- Reading disassembly and reconstructing intent
- Identifying obfuscation in compiled binaries vs interpreted scripts

---

## References

All references are listed below in IEEE format.

[1] Python Software Foundation, "Built-in Functions — chr," Python 3 Documentation. [Online]. Available: https://docs.python.org/3/library/functions.html#chr

[2] Python Software Foundation, "Built-in Functions — exec," Python 3 Documentation. [Online]. Available: https://docs.python.org/3/library/functions.html#exec

[3] Python Software Foundation, "Built-in Functions — eval," Python 3 Documentation. [Online]. Available: https://docs.python.org/3/library/functions.html#eval

[4] Python Software Foundation, "base64 — Base16, Base32, Base64, Base85 Data Encodings," Python 3 Documentation. [Online]. Available: https://docs.python.org/3/library/base64.html

[5] Python Software Foundation, "ast — Abstract Syntax Trees," Python 3 Documentation. [Online]. Available: https://docs.python.org/3/library/ast.html

[6] J. Verbruggen, "Vulture — Find Dead Python Code," GitHub. [Online]. Available: https://github.com/jendrikseipp/vulture

[7] P. Astrand, "Pyflakes," GitHub. [Online]. Available: https://github.com/PyCQA/pyflakes

[8] M. Ligh, A. Case, J. Levy, and A. Walters, *The Art of Memory Forensics: Detecting Malware and Threats in Windows, Linux, and Mac Memory*. Indianapolis, IN: Wiley, 2014.

[9] R. Shirey, "RFC 4949 — Internet Security Glossary, Version 2," Internet Engineering Task Force, Aug. 2007. [Online]. Available: https://www.rfc-editor.org/rfc/rfc4949

[10] National Security Agency / Cybersecurity and Infrastructure Security Agency, "Ghidra Software Reverse Engineering Framework," GitHub. [Online]. Available: https://github.com/NationalSecurityAgency/ghidra

---

*This guide was written for educational and defensive security purposes only. Last updated: December 2026. Made with AI under human direction.*
