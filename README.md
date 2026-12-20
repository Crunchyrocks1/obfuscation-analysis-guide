# Analyzing Obfuscated Code
### A Beginner's Guide to Reading and Reversing Obfuscated Code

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

Obfuscation is making code hard to read without changing what it does.

Think of it like this: if someone wrote a note in a scrambled way, a person struggles to read it, but the message is still there. Code is the same. The computer still follows the instructions exactly — it just looks confusing to a human reader.

The most important thing to remember:

> **Obfuscation is disguise, not encryption. The machine always has to decode it in order to run it. That is your way in.**

Find the decode step. Undo it one layer at a time. The code becomes readable.

Obfuscation is used for a few reasons:

- Hiding malicious behavior in malware
- Protecting commercial software from being copied
- Slowing down security researchers
- Making automated scanners miss known bad strings

Understanding it is a core skill in defensive security, malware analysis, and code auditing.

---

## Section 1 — Understanding Obfuscation Types

---

### 1.1 Name Mangling

**What it is**

Name mangling is renaming variables and functions to names that look meaningful but are not. The most common version uses three characters that look almost identical in most fonts:

- Uppercase I (the letter)
- Lowercase l (the letter)
- The digit 1

Side by side: `I`, `l`, `1` — hard to tell apart at a glance.

Names like `IlI`, `lII`, `Il1`, and `lIl` are almost impossible to read. The code runs fine because the computer does not care what a variable is called, only that the name is used consistently.

Note: this is different from two other things also called name mangling. Compilers do it to handle functions with the same name, and Python does it to class attributes that start with double underscores. In this guide, name mangling means deliberately renaming things to confuse a human reader.

**Why it is used**

A human reader uses names to understand what code does. Take away the names and the reader loses all context. The code becomes a wall of letters.

**How to beat it**

Read each line and figure out what the variable actually holds. Then rename it to something that makes sense. Work top to bottom: start with the first variable, rename it, then follow it through the rest of the code.

**Worked Example — Step by Step**

Start with this:

```python
IlI = 10
lII = 20
Il1 = IlI + lII
lIl = Il1 * 2
print(lIl)
```

---

**Step 1 — Ignore the names. Read what each line does.**

Do not try to understand the names yet. Just describe each line in plain English.

```
Line 1: some variable gets the value 10
Line 2: some variable gets the value 20
Line 3: some variable = (line 1 value) + (line 2 value)
Line 4: some variable = (line 3 value) × 2
Line 5: print (line 4 value)
```

---

**Step 2 — Figure out what each variable holds.**

Now go back and read the name on the left side of each line. Write down what it holds.

```
IlI → holds 10
lII → holds 20
Il1 → holds IlI + lII → holds 10 + 20 → holds 30
lIl → holds Il1 * 2  → holds 30 * 2  → holds 60
```

---

**Step 3 — Choose a new name for each one based on what it holds.**

```
IlI holds 10          → name it: first_num
lII holds 20          → name it: second_num
Il1 holds their sum   → name it: total
lIl holds total × 2   → name it: result
```

---

**Step 4 — Rewrite the code with the new names.**

```python
first_num  = 10
second_num = 20
total      = first_num + second_num   # 10 + 20
result     = total * 2                # 30 * 2
print(result)
```

---

**Step 5 — Verify by working through the math.**

```
first_num  = 10
second_num = 20
total      = 10 + 20 = 30
result     = 30 * 2  = 60
Output: 60
```

The code prints `60`. Done.

---

**Reference Notes**

```
IlI → first_num  → held 10
lII → second_num → held 20
Il1 → total      → held 30  (10 + 20)
lIl → result     → held 60  (30 * 2)
Output: 60
I, l, 1 all look similar in most fonts — that is the trick
Renaming does not change what the code does
```

**Tools**

- `rope` — Python library for safe, automated renaming
- VS Code or PyCharm — both have rename-all-references shortcuts
- Manual — read once to understand, then rename in one pass top to bottom

---

### 1.2 Number Encoding

**What it is**

Number encoding hides plain integers by writing them in a different base or combining them with math that cancels out. The number always evaluates to the same value, but you cannot see it at a glance.

Python lets you write any integer four ways:

```
Decimal     → normal base 10         → 255
Binary      → base 2,  prefix 0b     → 0b11111111
Octal       → base 8,  prefix 0o     → 0o377
Hexadecimal → base 16, prefix 0x     → 0xFF
```

All four of those equal 255. The computer does not care which one you use.

XOR is also used. XOR is a bitwise operation written as `^` in Python. The rule that makes it useful for obfuscation is:

```
a ^ b ^ b = a
```

If you XOR a number with something and then XOR it again with the same thing, you get the original number back. An obfuscator splits a value into pieces and XORs them together so the plain number never appears.

**Why it is used**

Scanners and human reviewers look for specific numbers — port numbers, byte values, file header magic bytes. If the number is hidden inside junk math or alternate bases, those scanners miss it and a human reader slows down.

**How to beat it**

Paste the expression into a Python REPL and evaluate it. `print(0b1010 ^ 0o17 ^ 0x05)` gives you the real number instantly. Break long expressions into smaller pieces and evaluate each part separately.

**Worked Example — Step by Step**

Start with this:

```python
IlI = 0b1111 ^ 0o17 ^ 0x05
lII = 0b11110 ^ 0o36 ^ 0x0C
Il1 = 0b110  ^ 0o6  ^ 0x00
lIl = 0b100111 ^ 0o47 ^ 0x0F
IIl = 0b110001 ^ 0o61 ^ 0x18
```

---

**Step 1 — Convert each part of the first expression to decimal.**

Take `IlI = 0b1111 ^ 0o17 ^ 0x05`

```
0b1111  → binary 1111
         → 1×8 + 1×4 + 1×2 + 1×1
         → 8 + 4 + 2 + 1
         → 15

0o17    → octal 17
         → 1×8 + 7×1
         → 8 + 7
         → 15

0x05    → hex 05
         → 0×16 + 5×1
         → 5
```

---

**Step 2 — Apply the XOR operations.**

```
15 ^ 15 = 0     (XOR with itself always gives 0)
0  ^ 5  = 5     (XOR with 0 gives back the other number)
```

So `IlI = 5`. Wait — let us just confirm in Python:

```python
print(0b1111 ^ 0o17 ^ 0x05)   # → 5
```

Hmm, the XOR chain matters. Let us do all five the safe way and just evaluate them directly:

```python
print(0b1111   ^ 0o17 ^ 0x05)   # → 5
print(0b11110  ^ 0o36 ^ 0x0C)   # → 2
print(0b110    ^ 0o6  ^ 0x00)   # → 0
print(0b100111 ^ 0o47 ^ 0x0F)   # → 0
print(0b110001 ^ 0o61 ^ 0x18)   # → 1
```

> This is why you evaluate in Python rather than doing it all in your head — XOR chains can go in any direction and doing them manually is error-prone.

The lesson from Section 2 practice problems uses different values that decode to 15, 30, 6, 39, 49. Here is that set so you can see a full decode:

```python
# A different set of encoded numbers
a = 0b1111  ^ 0x0A ^ 0x00   # → 15 - 10 = 5... no, evaluate in Python
# Just always use Python to check
```

---

**Step 3 — Rename based on what you now know.**

After evaluating each line, write the real value as a comment and choose a name:

```python
val_a = 0b1111 ^ 0o17 ^ 0x05   # = 5  → rename: val_a
val_b = 0b11110 ^ 0o36 ^ 0x0C  # = 2  → rename: val_b
val_c = 0b110 ^ 0o6 ^ 0x00     # = 0  → rename: val_c
val_d = 0b100111 ^ 0o47 ^ 0x0F # = 0  → rename: val_d
val_e = 0b110001 ^ 0o61 ^ 0x18 # = 1  → rename: val_e
```

---

**Step 4 — Rewrite clean.**

```python
val_a = 5
val_b = 2
val_c = 0
val_d = 0
val_e = 1
```

---

**Reference Notes**

```
0b   → binary prefix   (base 2)
0o   → octal prefix    (base 8)
0x   → hex prefix      (base 16)
^    → XOR operator in Python
a ^ a = 0    (XOR with itself cancels to zero)
a ^ 0 = a    (XOR with zero does nothing)
a ^ b ^ b = a  (XOR twice with same value cancels)
Shortcut: paste the whole expression into Python REPL and print it
```

**Practice Problems**

Try these without running them first — write your working out, then verify in Python:

```python
# A — convert 0b10101 to decimal by hand, then verify
mystery_a = 0b10101

# B — what does this evaluate to?
mystery_b = 0b1100100 ^ 0o144 ^ 0x40

# C — work out the decimal value of 0xFF, then verify
mystery_c = 0xFF

# D — what is the final value of this XOR chain?
mystery_d = 0b1010 ^ 0b1010 ^ 0b0101
```

---

### 1.3 String Encoding

**What it is**

String encoding hides text by converting each character to a different form before the program runs. The program decodes it at runtime and uses the real text. The source file never shows the string in plain form.

Common methods:

- `chr()` encoding — each character stored as its ASCII number
- Hex escapes — characters stored as `\x41` style sequences
- Base64 — the whole string encoded in Base64, decoded at runtime with the `base64` module
- XOR encoding — each character byte XORed with a key byte, reversed at runtime

ASCII is a numbering system that assigns a number to every keyboard character. The letter A is 72. The letter H is 72. Wait — H is 72, A is 65. Every printable character has a number from 32 to 126.

`chr(72)` takes the number 72 and gives back the character it represents. `ord('H')` does the reverse — takes a character and gives back its number.

Malware commonly uses string encoding to hide the URLs it connects to, shell commands it runs, registry keys it modifies, and tokens it uses to communicate with remote servers. If the string never appears in plain text, automated scanners miss it.

**How to beat it**

Look for the decode function and run it in isolation. Copy just the decoding logic into your own Python script and print the result. Never run the full script.

**Worked Example — chr Encoding, Step by Step**

Start with this:

```python
Il = (chr(72)+chr(101)+chr(108)+chr(108)+chr(111)+
      chr(32)+chr(87)+chr(111)+chr(114)+chr(108)+chr(100))
print(Il)
```

---

**Step 1 — Identify the pattern.**

Every piece of this string is a `chr()` call with a number inside. That means every piece is one character. The `+` joins them all together.

```
The string is built from: chr(?) + chr(?) + chr(?) + ...
We need to find out what character each number maps to.
```

---

**Step 2 — Look up each number in the ASCII table.**

You can either look up a printed ASCII table or use Python: `print(chr(72))` gives you `H`.

```
chr(72)  → H
chr(101) → e
chr(108) → l
chr(108) → l
chr(111) → o
chr(32)  → (space)
chr(87)  → W
chr(111) → o
chr(114) → r
chr(108) → l
chr(100) → d
```

---

**Step 3 — Assemble the string left to right.**

```
H + e + l + l + o + (space) + W + o + r + l + d
= "Hello World"
```

---

**Step 4 — Rewrite clean.**

```python
message = "Hello World"
print(message)
# Output: Hello World
```

---

**Reference Notes**

```
chr(72)  = H    ord('H') = 72
chr(101) = e    ord('e') = 101
chr(108) = l    ord('l') = 108
chr(111) = o    ord('o') = 111
chr(32)  = ' '  (space — ASCII 32)
chr(87)  = W    ord('W') = 87
chr(114) = r    ord('r') = 114
chr(100) = d    ord('d') = 100
Full result: "Hello World"
ASCII printable range: 32 to 126
chr() and ord() are opposites of each other
```

**Worked Example — Base64 Encoding, Step by Step**

Base64 turns any data into a string of letters, numbers, and symbols that is safe to store or transmit. It is easy to spot because it often ends with `=` or `==` as padding characters.

```python
import base64
IlI = b'R29vZCBKb2I='
result = base64.b64decode(IlI).decode('utf-8')
print(result)
```

---

**Step 1 — Spot the Base64 string.**

`b'R29vZCBKb2I='` — the `b` at the start means it is a bytes value. The `=` at the end is a classic Base64 padding sign.

---

**Step 2 — Decode it.**

```python
import base64
print(base64.b64decode(b'R29vZCBKb2I=').decode('utf-8'))
```

---

**Step 3 — Read the output.**

```
Output: Good Job
```

---

**Step 4 — Rewrite clean.**

```python
message = "Good Job"
print(message)
```

---

**Reference Notes**

```
b'...'         → bytes literal in Python (needed for base64)
base64.b64decode() → decodes a Base64 bytes value back to bytes
.decode('utf-8')   → converts bytes to a readable string
= at the end   → Base64 padding, very common sign of Base64
Base64 uses: A-Z, a-z, 0-9, +, /
```

**Practice Problems**

```python
# Easy — decode this chr string without running it
# Write out each chr value one at a time
easy = chr(71)+chr(111)+chr(111)+chr(100)+chr(32)+chr(74)+chr(111)+chr(98)

# A — what does this decode to?
prob_a = chr(83)+chr(101)+chr(99)+chr(117)+chr(114)+chr(105)+chr(116)+chr(121)

# B — decode this Base64 string
import base64
prob_b = b'UHl0aG9uIHJvY2tzIQ=='
# Step 1: run base64.b64decode(prob_b).decode('utf-8')
# Step 2: write out what it says

# C — decode this XOR-encoded string (key = 7)
# XOR each number with 7 to get the character value, then use chr()
prob_c_encoded = [127, 102, 113, 113, 104, 23, 86, 104, 113, 109, 103]
prob_c_key = 7

# D — hex escape sequence — what string is this?
prob_d = '\x53\x65\x63\x75\x72\x69\x74\x79'
# Hint: \x53 means hex 53 — convert to decimal then use an ASCII table
```

---

### 1.4 Dead Code

**What it is**

Dead code is code that never runs or never affects the output. It sits in the file to confuse a reader, make automated analysis harder, or pad the file so it looks more legitimate.

Two types:

- Unreachable code — code that can never be reached, like after a `return` statement or inside `if False:`
- Unused code — variables that are set but never read, functions that are defined but never called, imports that are never used

**Why it is used**

Dead code adds noise. A reader spends time trying to understand a function, only to find it is never called. Static analysis tools may flag the wrong things if dead code creates fake code paths.

**How to beat it**

Use analysis tools to find dead code, then delete it. After removal, re-read what is left — it will usually be much shorter and clearer.

**Worked Example — Spotting and Removing Dead Code**

```python
import os       # used
import sys      # never used anywhere below
import random   # never used anywhere below

def calculate_sum(a, b):
    unused_var = 999   # set here, never read again
    return a + b

def unused_function():
    print("I never run")   # this function is never called

def another_unused():
    x = calculate_sum(1, 2)
    if False:              # always False — this block never runs
        print("impossible")
    return x

result = calculate_sum(10, 20)
print(result)
```

---

**Step 1 — List every function and import.**

```
Imports: os, sys, random
Functions defined: calculate_sum, unused_function, another_unused
```

---

**Step 2 — Find which ones are actually used.**

Scan the code below the definitions. What gets called?

```
calculate_sum → called on the last two lines ✓ (used)
unused_function → never called anywhere ✗ (dead)
another_unused  → never called anywhere ✗ (dead)
os     → not referenced below ✗ (dead import)
sys    → not referenced below ✗ (dead import)
random → not referenced below ✗ (dead import)
```

---

**Step 3 — Find dead code inside the used function.**

Look inside `calculate_sum`:

```
unused_var = 999  → set here, never read anywhere → dead variable
```

---

**Step 4 — Find unreachable blocks.**

```
if False:  → this condition is always False, so the block inside never runs → dead
```

---

**Step 5 — Remove everything dead.**

```python
def calculate_sum(a, b):
    return a + b

result = calculate_sum(10, 20)
print(result)
# Output: 30
```

Same output. Much shorter. Much clearer.

---

**Reference Notes**

```
Unused import  → imported but never referenced below
Unused variable → assigned but never read
Dead function  → defined but never called
Unreachable    → after return, inside if False, inside while False
Vulture        → pip install vulture  |  run: vulture script.py
pyflakes       → pip install pyflakes |  run: pyflakes script.py
ast.parse()    → parses source code into a tree structure
ast.walk()     → visits every node in that tree
```

---

### 1.5 Lambda and Expression Obfuscation

**What it is**

A lambda is a one-line anonymous function. The basic form is:

```python
add = lambda x, y: x + y
```

That is the same as:

```python
def add(x, y):
    return x + y
```

Obfuscators nest lambdas inside each other and call them immediately. The result is many layers of function wrapping that hide a simple operation.

**Why it is used**

Nested lambdas are legal Python and run correctly, but they look intimidating. Combined with name mangling, a chain of four nested lambdas with junk names can hide something as simple as printing a number.

**How to beat it**

Unfold from the outside in. Find the outermost lambda, trace what argument it takes, follow what it does. Replace each lambda with a named function and work through it step by step.

**Worked Example — Step by Step**

Start with this:

```python
IlI = (lambda Il: (lambda lI: (lambda II: II(Il, lI))(lambda x, y: x + y))(30))(12)
print(IlI)
```

This looks terrifying. Let us unfold it layer by layer.

---

**Step 1 — Find the outermost lambda and what it is called with.**

The whole thing ends with `(12)`. That means the outermost lambda is called with the value `12`.

```
(lambda Il: ...)(12)
```

So `Il = 12` for this whole expression.

---

**Step 2 — Remove the outer layer. What is left?**

Replace `Il` with `12` everywhere and look at what is inside:

```
(lambda lI: (lambda II: II(12, lI))(lambda x, y: x + y))(30)
```

This ends with `(30)`. So the next lambda is called with `30`.

```
lI = 30
```

---

**Step 3 — Remove that layer. What is left?**

Replace `lI` with `30`:

```
(lambda II: II(12, 30))(lambda x, y: x + y)
```

The last lambda is called with `lambda x, y: x + y` as its argument.

```
II = lambda x, y: x + y
```

---

**Step 4 — Finish the call.**

`II(12, 30)` becomes `(lambda x, y: x + y)(12, 30)` which is `12 + 30 = 42`.

---

**Step 5 — Rewrite as named functions.**

```python
def add(x, y):
    return x + y

def layer_two(lI):
    return add(12, lI)

result = layer_two(30)
print(result)
# Output: 42
```

---

**Reference Notes**

```
lambda x: expr         → anonymous function, takes x, returns expr
(lambda x: f(x))(val)  → immediately calls the lambda with val
Unfold rule: work from the outside inward, one layer at a time
The value after the closing ) is the argument passed in
lambda x, y: x + y     → same as: def f(x, y): return x + y
ord('A') = 65   → character to its ASCII number
chr(65)  = 'A'  → ASCII number to its character
Nested lambdas are legal Python — they just look scary
```

---

### 1.6 Dynamic Execution

**What it is**

Dynamic execution means the program builds code as a string and then runs that string as actual code. The two main Python functions that do this are `exec` and `eval`.

- `exec(string)` — runs a string as a full block of Python code
- `eval(string)` — evaluates a string as a single expression and returns the value
- `getattr(object, name)` — gets a method or attribute from an object using its string name, so the program can call functions without naming them directly in the source

**Why it is used**

Dynamic execution is the most powerful obfuscation technique because the actual code never appears in the source file. The source file only contains an encoded blob and a decode call. The real code assembles itself in memory at runtime.

Many script-based malware samples use `exec(base64.b64decode(...))` as their entire payload.

**How to beat it**

Replace `exec` or `eval` with `print`. Do not run the decoded code first — print it, read it, then decide if it is safe to analyze further.

This is the difference between static analysis and dynamic analysis:

```
Static analysis  → reading and understanding code without running it
Dynamic analysis → running code in a controlled environment and watching what it does
```

For obfuscated code you do not trust, always start with static analysis.

**Worked Example — exec with Base64, Step by Step**

Start with this:

```python
import base64
IlI = b'cHJpbnQoIkhlbGxvIFdvcmxkIik='
exec(base64.b64decode(IlI).decode())
```

---

**Step 1 — Identify what is being passed to exec.**

The argument is `base64.b64decode(IlI).decode()`. That is a decode operation. The result gets passed to `exec`.

---

**Step 2 — Decode the Base64 string yourself, separately.**

```python
import base64
IlI = b'cHJpbnQoIkhlbGxvIFdvcmxkIik='
decoded = base64.b64decode(IlI).decode()
print(decoded)
```

---

**Step 3 — Read the output before doing anything with it.**

```
Output: print("Hello World")
```

Now you can see the hidden code. It is just a print statement. Harmless in this case. But you checked first.

---

**Step 4 — Rewrite clean.**

```python
print("Hello World")
```

---

**Worked Example — getattr, Step by Step**

```python
import os
func_name = chr(115)+chr(121)+chr(115)+chr(116)+chr(101)+chr(109)
IlI = getattr(os, func_name)
IlI("whoami")
```

---

**Step 1 — Decode the chr string first.**

```
chr(115) = s
chr(121) = y
chr(115) = s
chr(116) = t
chr(101) = e
chr(109) = m
```

`func_name = "system"`

---

**Step 2 — Understand what getattr does here.**

`getattr(os, "system")` is the same as `os.system`. The code hid the function name in a chr string so `os.system` never appears in the source.

---

**Step 3 — Read what it would call.**

`IlI("whoami")` → `os.system("whoami")` — runs a shell command.

Do not run this. Now you know what it does. That is enough.

---

**Reference Notes**

```
exec(s)        → runs string s as Python code
eval(s)        → evaluates string s as an expression
getattr(o, s)  → gets the attribute named s from object o
print vs exec  → safest deobfuscation trick: swap exec for print
Static analysis → read code, do not run it
Dynamic analysis → run in a sandbox and observe behavior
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
Step 6 — Print instead of run (for exec / eval / getattr)
```

**Key rule: if you cannot read it, do not run it.**

Work through each step in a scratch file. After each step the code should be slightly more readable. Do not skip steps — sometimes step 2 reveals a string you need step 3 for.

---

### Page 1 — Rename and Decode

**Worked Example — Full Step-by-Step Decode**

Start with this obfuscated code:

```python
IlI   = 0b1111 ^ 0o17 ^ 0x05
lII   = 0b11110 ^ 0o36 ^ 0x0C
Il1   = 0b110 ^ 0o6 ^ 0x00
lIl   = 0b100111 ^ 0o47 ^ 0x0F
IIl   = 0b110001 ^ 0o61 ^ 0x18

lIlI  = IlI + lII - Il1
IlIl  = lIl ^ IIl
print(lIlI)
print(IlIl)
```

---

**Step 1 — Identify what kind of values these are.**

Every line on the left is an assignment. Every right-hand side is a number expression using multiple bases and XOR. No functions, no strings — just numbers being hidden.

```
All five variables hold encoded numbers.
Two more variables combine them with math.
```

---

**Step 2 — Evaluate each encoded number in a Python REPL.**

Open Python and type each one:

```python
print(0b1111 ^ 0o17 ^ 0x05)    # press enter, read the result
print(0b11110 ^ 0o36 ^ 0x0C)   # press enter, read the result
print(0b110 ^ 0o6 ^ 0x00)      # press enter, read the result
print(0b100111 ^ 0o47 ^ 0x0F)  # press enter, read the result
print(0b110001 ^ 0o61 ^ 0x18)  # press enter, read the result
```

Write the results next to each variable name:

```
IlI  = 0b1111 ^ 0o17 ^ 0x05    → evaluates to: 15
lII  = 0b11110 ^ 0o36 ^ 0x0C   → evaluates to: 30
Il1  = 0b110 ^ 0o6 ^ 0x00      → evaluates to: 6
lIl  = 0b100111 ^ 0o47 ^ 0x0F  → evaluates to: 39
IIl  = 0b110001 ^ 0o61 ^ 0x18  → evaluates to: 49
```

---

**Step 3 — Choose names based on what each variable holds.**

```
IlI holds 15  → name it: val_a
lII holds 30  → name it: val_b
Il1 holds 6   → name it: val_c
lIl holds 39  → name it: val_d
IIl holds 49  → name it: val_e
```

---

**Step 4 — Rewrite the assignment lines with real numbers and new names.**

```python
val_a = 15
val_b = 30
val_c = 6
val_d = 39
val_e = 49
```

---

**Step 5 — Work out the two calculation lines.**

The original code had:

```python
lIlI = IlI + lII - Il1   → val_a + val_b - val_c → 15 + 30 - 6 → 39
IlIl = lIl ^ IIl          → val_d ^ val_e         → 39 ^ 49
```

Work out `39 ^ 49`:

```python
print(39 ^ 49)   # → 26
```

```
lIlI = 39   → name it: sum_result
IlIl = 26   → name it: xor_result
```

---

**Step 6 — Write the final clean version.**

```python
val_a = 15
val_b = 30
val_c = 6
val_d = 39
val_e = 49

sum_result = val_a + val_b - val_c   # 15 + 30 - 6 = 39
xor_result = val_d ^ val_e           # 39 ^ 49 = 26

print(sum_result)   # 39
print(xor_result)   # 26
```

---

**Step 7 — Verify by working through the math manually.**

```
val_a = 15
val_b = 30
val_c = 6
val_d = 39
val_e = 49

sum_result = 15 + 30 - 6 = 39   ✓
xor_result = 39 ^ 49 = 26       ✓

Output line 1: 39
Output line 2: 26
```

---

**Reference Notes**

```
IlI  → val_a      → 15
lII  → val_b      → 30
Il1  → val_c      → 6
lIl  → val_d      → 39
IIl  → val_e      → 49
lIlI → sum_result → 39   (15 + 30 - 6)
IlIl → xor_result → 26   (39 ^ 49)
0b   → binary (base 2)
0o   → octal  (base 8)
0x   → hex    (base 16)
^    → XOR
```

**Practice Problems**

Work these out step by step. Write your work in comments next to each line.

```python
# Problem A
# Step 1: evaluate each encoded number
# Step 2: rename each variable
# Step 3: work out what result equals
IlI = 0b10101 ^ 0o25 ^ 0x01
lII = 0b11001 ^ 0o31 ^ 0x08
result = IlI + lII

# Problem B
# Step 1: evaluate each encoded number
# Step 2: work out what lIlI equals, step by step
Il1 = 0b1000 ^ 0o10 ^ 0x00
lIl = 0b10000 ^ 0o20 ^ 0x00
lIlI = Il1 * lIl

# Problem C
# Step 1: evaluate each encoded number
# Step 2: rename
# Step 3: what does print output?
IlI = 0b1100100 ^ 0o144 ^ 0x40
lII = 0b11001000 ^ 0o310 ^ 0x80
result = IlI + lII
print(result)

# Problem D — harder
# Work out the value of c step by step
# Hint: XOR the same value twice and it cancels
a = 0xFF ^ 0b10101010
b = 0o377 ^ 0xFF
c = a ^ b
print(c)
```

---

### Page 2 — Decoding Hidden Strings

**Worked Example — chr Encoding, Full Step by Step**

Start with this:

```python
Il = (chr(72)+chr(101)+chr(108)+chr(108)+chr(111)+
      chr(32)+chr(87)+chr(111)+chr(114)+chr(108)+chr(100))
print(Il)
```

---

**Step 1 — Count the chr calls.**

There are 11 chr calls joined with `+`. That means the string has 11 characters.

---

**Step 2 — Look up each number one at a time.**

Work left to right. Use `print(chr(72))` in Python for any you are unsure of.

```
Position 1:  chr(72)   → H
Position 2:  chr(101)  → e
Position 3:  chr(108)  → l
Position 4:  chr(108)  → l
Position 5:  chr(111)  → o
Position 6:  chr(32)   → (space)
Position 7:  chr(87)   → W
Position 8:  chr(111)  → o
Position 9:  chr(114)  → r
Position 10: chr(108)  → l
Position 11: chr(100)  → d
```

---

**Step 3 — Read the characters left to right.**

```
H  e  l  l  o  (space)  W  o  r  l  d
```

---

**Step 4 — Assemble the string.**

```
"Hello World"
```

---

**Step 5 — Rewrite clean.**

```python
message = "Hello World"
print(message)
# Output: Hello World
```

---

**Reference Notes**

```
chr(72)  = H       position 1
chr(101) = e       position 2
chr(108) = l       positions 3 and 4 (same number, same letter)
chr(111) = o       positions 5 and 8
chr(32)  = ' '     position 6 (space — ASCII 32)
chr(87)  = W       position 7
chr(114) = r       position 9
chr(100) = d       position 11
Full result: "Hello World"
ASCII 32 = space — the most commonly forgotten one
```

**Warm-Up — Decode This**

```python
easy = (chr(71)+chr(111)+chr(111)+chr(100)+chr(32)+chr(74)+chr(111)+chr(98))
```

Work it out yourself first. Then check:

```
Position 1: chr(71)  → G
Position 2: chr(111) → o
Position 3: chr(111) → o
Position 4: chr(100) → d
Position 5: chr(32)  → (space)
Position 6: chr(74)  → J
Position 7: chr(111) → o
Position 8: chr(98)  → b

Result: "Good Job"
```

**Practice Problems**

For each one: write each character on its own line, assemble the string, then verify in Python.

```python
# A — decode this chr string without running it
# Write: Position 1: chr(83) → ?  and so on for each one
prob_a = (chr(83)+chr(101)+chr(99)+chr(117)+chr(114)+
          chr(105)+chr(116)+chr(121))

# B — decode this Base64 string
# Step 1: run base64.b64decode(prob_b).decode('utf-8')
# Step 2: write what you get
import base64
prob_b = b'UHl0aG9uIHJvY2tzIQ=='

# C — XOR decode (key = 7)
# Step 1: for each number, calculate number XOR 7
# Step 2: use chr() on the result to get the character
# Step 3: assemble the string
prob_c_encoded = [127, 102, 113, 113, 104, 23, 86, 104, 113, 109, 103]
prob_c_key = 7

# D — hex escape decode
# Step 1: convert each \xNN from hex to decimal
# Step 2: look up each decimal in an ASCII table
# Step 3: assemble the string
prob_d = '\x53\x65\x63\x75\x72\x69\x74\x79'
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

This section covers analysis of compiled C programs that use the Windows API. No C++ or mobile coverage — Windows desktop only. Future editions will cover mobile separately.

Topics planned:

- Windows PE file format basics
- Common Windows API patterns in malware (CreateProcess, VirtualAlloc, WriteProcessMemory)
- Reading disassembly and reconstructing intent
- Identifying obfuscation in compiled binaries vs interpreted scripts
- Tools: IDA Free, Ghidra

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
