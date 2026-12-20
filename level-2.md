> **Level 2 of 4 — Medium**
> You should have read Level 1 first.

# Level 2 — Encoding: Numbers and Strings

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 1](level-1.md) &nbsp;|&nbsp; Level 2 &nbsp;|&nbsp; [Level 3 →](level-3.md)

---

**You will learn:**
- How numbers get hidden using different bases and XOR
- How strings get hidden using `chr()`, Base64, and hex
- How to decode each one step by step

**Time:** About 15–20 minutes

---

## Concept 2 — Number Encoding

### What It Is

Number encoding hides plain integers by writing them in a different form. The number always evaluates to the same value — but you cannot see what it is at a glance.

Python lets you write any whole number four ways. All four of these equal `255`:

```python
255          # decimal  — base 10 (normal)
0b11111111   # binary   — base 2,  starts with 0b
0o377        # octal    — base 8,  starts with 0o
0xFF         # hex      — base 16, starts with 0x
```

XOR is also used. In Python, XOR is the `^` operator. The important rule:

```
a ^ a = 0       XOR with itself gives zero
a ^ 0 = a       XOR with zero does nothing
a ^ b ^ b = a   XOR twice with the same value cancels out
```

An obfuscator splits a number into pieces and XORs them together so the plain value never appears.

### Why It Is Used

Scanners and human reviewers look for specific numbers — port numbers, byte values, file header signatures. If the number is hidden inside junk math or alternate bases, those scanners miss it.

### How to Beat It

Paste the expression into a Python REPL and print it. That is all.

```python
print(0b1010 ^ 0o17 ^ 0xFF)
```

Python evaluates it and gives you the real number. Never try to do it in your head — XOR chains can go in any direction.

### Worked Example — Step by Step

Start with this:

```python
IlI = 0b1010 ^ 0x06
lII = 0o20  ^ 0x02
print(IlI + lII)
```

---

**Step 1 — Evaluate each expression in Python.**

```python
print(0b1010 ^ 0x06)   # paste this into Python REPL → get the answer
print(0o20  ^ 0x02)    # paste this into Python REPL → get the answer
```

Results:

```
0b1010 ^ 0x06 = 10 ^ 6 = 12
0o20   ^ 0x02 = 16 ^ 2 = 18
```

---

**Step 2 — Write the decoded values as comments, then rename.**

```python
IlI = 12   # was: 0b1010 ^ 0x06
lII = 18   # was: 0o20  ^ 0x02
```

Rename based on role:

```
IlI holds 12  → rename to: val_a
lII holds 18  → rename to: val_b
```

---

**Step 3 — Rewrite clean and verify.**

```python
val_a = 12
val_b = 18
print(val_a + val_b)
# Output: 30
```

---

### Reference Notes

```
0b   → binary prefix   (base 2)
0o   → octal prefix    (base 8)
0x   → hex prefix      (base 16)
^    → XOR operator
a ^ a = 0   (XOR with itself cancels)
a ^ 0 = a   (XOR with zero does nothing)
Shortcut: always evaluate in a Python REPL — never by hand
```

### Practice Problems

```python
# Problem A — what does mystery_a equal?
mystery_a = 0b1000 ^ 0x00

# Problem B — what does mystery_b equal?
mystery_b = 0xFF ^ 0b11110000

# Problem C — decode both and find the sum
val_x = 0b1100 ^ 0o14 ^ 0x00
val_y = 0o40  ^ 0x10
result = val_x + val_y
print(result)
# What does this print?
```

---

## Concept 3 — String Encoding

### What It Is

String encoding hides text by converting each character to something else. The program decodes it at runtime. The source file never shows the string in plain text.

The most important thing to understand: every keyboard character has a number assigned to it. This numbering system is called ASCII. A few examples:

```
Space = 32    A = 65    Z = 90
a     = 97    z = 122   0 = 48
```

In Python:
- `chr(72)` takes the number 72 and gives back the character `H`
- `ord('H')` takes the character `H` and gives back the number `72`

They are opposites of each other.

### Common Methods

**chr() encoding** — each character stored as its ASCII number

```python
# Obfuscated
hidden = chr(72) + chr(101) + chr(108) + chr(108) + chr(111)
```

**Hex escape** — characters written as `\x41` style sequences

```python
hidden = '\x48\x65\x6c\x6c\x6f'
```

**Base64** — the whole string encoded into a different alphabet, decoded at runtime

```python
import base64
hidden = base64.b64decode(b'SGVsbG8=').decode()
```

### Why It Is Used

Malware hides strings it does not want scanned — URLs it connects to, shell commands it runs, registry keys it modifies. If the string never appears in plain text, scanners miss it.

---

### Worked Example 1 — chr() Encoding, Step by Step

Start with this:

```python
Il = chr(72)+chr(101)+chr(108)+chr(108)+chr(111)
print(Il)
```

---

**Step 1 — Count the chr calls and note it is one character each.**

There are 5 chr calls joined with `+`. The result is a 5-character string.

---

**Step 2 — Look up each number one at a time, left to right.**

Use `print(chr(72))` in Python for any you are unsure of.

```
Position 1: chr(72)  → H
Position 2: chr(101) → e
Position 3: chr(108) → l
Position 4: chr(108) → l
Position 5: chr(111) → o
```

---

**Step 3 — Read the characters left to right.**

```
H  e  l  l  o
```

---

**Step 4 — Rewrite clean.**

```python
message = "Hello"
print(message)
# Output: Hello
```

---

### Worked Example 2 — Base64, Step by Step

Start with this:

```python
import base64
IlI = b'R29vZCBKb2I='
result = base64.b64decode(IlI).decode('utf-8')
print(result)
```

---

**Step 1 — Spot the Base64 pattern.**

`b'R29vZCBKb2I='` — the `=` at the end is a classic Base64 sign. The `b` prefix means it is bytes.

---

**Step 2 — Decode it in Python.**

```python
import base64
print(base64.b64decode(b'R29vZCBKb2I=').decode('utf-8'))
```

---

**Step 3 — Read the output.**

```
Good Job
```

---

**Step 4 — Rewrite clean.**

```python
message = "Good Job"
print(message)
```

---

### Reference Notes

```
chr(N)         → character with ASCII value N
ord('X')       → ASCII value of character X
chr(32)  = ' ' → space (easy to forget this one)
chr(65)  = 'A'
chr(97)  = 'a'
b'...'         → bytes literal (needed by base64)
base64.b64decode() → decode Base64 bytes back to bytes
.decode('utf-8')   → convert bytes to a readable string
= at end       → classic Base64 padding sign
Hex escape: \x48 means character with hex value 48 (= decimal 72 = 'H')
```

### Practice Problems

```python
# Problem A — decode this chr string
# Write each position on its own line, then assemble
prob_a = chr(71)+chr(111)+chr(111)+chr(100)+chr(32)+chr(74)+chr(111)+chr(98)

# Problem B — decode this Base64 string
import base64
prob_b = b'UHl0aG9uIQ=='
# Step 1: run base64.b64decode(prob_b).decode('utf-8')
# Step 2: write what it says

# Problem C — decode this hex escape string
# Hint: \x57 means hex 57 → decimal 87 → chr(87)
prob_c = '\x57\x6f\x72\x6c\x64'

# Problem D — longer chr string
# Write each position, then assemble the full word
prob_d = chr(83)+chr(101)+chr(99)+chr(117)+chr(114)+chr(105)+chr(116)+chr(121)
```

---

## You Learned

- Numbers can be hidden in binary, octal, hex, or XOR chains — always evaluate in Python
- Strings can be hidden using chr numbers, hex escapes, or Base64
- For chr: look up each number one at a time, assemble left to right
- For Base64: spot the `=` padding, run `base64.b64decode(...).decode()`
- Never try to decode XOR chains in your head — paste them into Python

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 1](level-1.md) &nbsp;|&nbsp; Level 2 &nbsp;|&nbsp; [Level 3 →](level-3.md)
