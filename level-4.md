> **Level 4 of 4 — Advanced**
> You should have read Levels 1, 2, and 3 first.

# Level 4 — Structural Obfuscation

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 3](level-3.md) &nbsp;|&nbsp; Level 4

---

**You will learn:**
- What structural obfuscation is and why it is different from encoding
- String pooling — how all strings get moved to one hidden list
- Control flow flattening — how functions get rewritten as state machines
- Opaque predicates — how real code gets wrapped in fake-looking conditions
- How to strip all these layers from a fully obfuscated file

**Time:** About 25–30 minutes

---

## What Is Different About This Level

Levels 2 and 3 covered encoding — hiding data inside chr numbers, base64, XOR. That kind of obfuscation has a clear tell: there is something to decode.

Structural obfuscation is different.

Nothing is encoded. The code uses normal Python syntax and runs valid logic. But the structure has been rearranged so badly that a human reader cannot follow what it does.

The three techniques in this level are:

```
String Pooling       — all strings moved to one list, referenced by number
Control Flow Flattening — functions rewritten as while loops with a state variable
Opaque Predicates    — real code wrapped in conditions that are always true
```

None of these hide data. They hide meaning. The machine reads it fine. You cannot.

> You are not looking for something to decode.
> You are looking for the structural pattern, stripping the wrapper, and reading what is underneath.

---

## Concept 7 — String Pooling

### What It Is

String pooling moves every string in the whole file into a single list at the top. Each string in that list is chr-encoded so it does not appear in plain text. Then a small lookup function is created that takes a number and returns the string at that index. Every string usage in the code is replaced with a call to that function.

Before pooling:

```python
print("Hello")
name = "World"
```

After pooling:

```python
# strings live here, encoded with chr
_pool = [
    ''.join(chr(_z) for _z in [72, 101, 108, 108, 111]),
    ''.join(chr(_z) for _z in [87, 111, 114, 108, 100]),
]
def _D(i): return _pool[i]

# code now uses index numbers
print(_D(0))
name = _D(1)
```

The strings are nowhere near where they are used. Text search tools find nothing.

### How to Recognize It

Three things appear together near the top of the file:

1. A list where every element is `''.join(chr(_z) for _z in [...])`
2. A short function (1–2 lines) that returns `pool[i]`
3. String usages throughout the code replaced with calls like `_D(0)`, `_D(1)`, etc.

### How to Beat It — Step by Step

**Step 1 — Find the pool list.**

Look for the large list at the top. Every element follows the same pattern.

```python
_IlIlII = [
    ''.join(chr(_z) for _z in [72, 101, 108, 108, 111]),    # index 0
    ''.join(chr(_z) for _z in [87, 111, 114, 108, 100]),    # index 1
    ''.join(chr(_z) for _z in [71, 111, 111, 100, 32, 74, 111, 98]),  # index 2
]
```

---

**Step 2 — Decode each element and note its index.**

Evaluate each one in Python:

```python
print(''.join(chr(_z) for _z in [72, 101, 108, 108, 111]))  # → Hello
print(''.join(chr(_z) for _z in [87, 111, 114, 108, 100]))  # → World
print(''.join(chr(_z) for _z in [71, 111, 111, 100, 32, 74, 111, 98]))  # → Good Job
```

Write out the mapping:

```
index 0 → "Hello"
index 1 → "World"
index 2 → "Good Job"
```

---

**Step 3 — Note the lookup function name.**

```python
def _lIIlII(i):
    return _IlIlII[i]
```

The function name is `_lIIlII`.

---

**Step 4 — Replace every call in the code with the real string.**

```
_lIIlII(0)  →  "Hello"
_lIIlII(1)  →  "World"
_lIIlII(2)  →  "Good Job"
```

---

**Step 5 — Delete the pool list and the lookup function.**

```python
# Before
print(_lIIlII(0))
name = _lIIlII(1)

# After
print("Hello")
name = "World"
```

---

### Reference Notes

```
''.join(chr(_z) for _z in [...])  → chr-encoded string
pool[i]                           → lookup by index number
_D(N)   → replace with decoded string at index N
Pool is always near the top, right after imports
Lookup function: usually 1-line body — return pool[i]
Order: decode pool first → map indexes → replace calls → delete pool + function
```

---

## Concept 8 — Control Flow Flattening

### What It Is

Control flow flattening takes a normal function and rewrites it as a state machine inside a `while True:` loop. Each statement in the original function becomes a numbered block. A state variable (starting at 0) tracks which block runs next. When done, the state goes to -1 and the loop breaks.

Before flattening — 4 lines:

```python
def greet(name):
    message = "Hello " + name
    result = message.upper()
    return result
```

After flattening — 15+ lines:

```python
def greet(name):
    _sv = 0
    _rv = None
    while True:
        if _sv == 0:
            message = "Hello " + name
            _sv = 1
        elif _sv == 1:
            result = message.upper()
            _sv = 2
        elif _sv == 2:
            _rv = result
            _sv = -1
        if _sv < 0:
            break
    return _rv
```

Both do exactly the same thing. Reading the second version requires you to mentally simulate the loop and state variable just to follow a simple sequence.

### How to Recognize It

Look for all five of these inside a function:

```
1. while True:  as the first statement in the function body
2. A variable set to 0 before the loop  (the state variable)
3. A variable set to None before the loop  (the return value holder)
4. if/elif chain where every condition is: state_var == some_number
5. if state_var < 0: break  at the bottom of the loop body
```

If you see all five — it is control flow flattening.

### How to Beat It — Step by Step

**Step 1 — Identify the state variable and return variable.**

Look at the two lines before `while True:`:

```python
def greet(name):
    _sv = 0      ← state variable, starts at 0
    _rv = None   ← return value holder
    while True:
```

---

**Step 2 — List every case in order from 0 upward.**

Inside the while loop, find each `if _sv == N:` or `elif _sv == N:`:

```
Case 0: message = "Hello " + name   then _sv = 1
Case 1: result = message.upper()    then _sv = 2
Case 2: _rv = result                then _sv = -1  (return value set)
```

---

**Step 3 — Strip the state machinery from each case.**

For each case, keep the real statements. Remove the lines that assign to the state variable.

```
Case 0: message = "Hello " + name    ← keep
        _sv = 1                      ← remove (state machinery)

Case 1: result = message.upper()     ← keep
        _sv = 2                      ← remove

Case 2: _rv = result                 ← this is the return — keep as: return result
        _sv = -1                     ← remove
```

---

**Step 4 — Write the cases out in order, top to bottom.**

```python
def greet(name):
    message = "Hello " + name
    result = message.upper()
    return result
```

Done. 15 lines became 4.

---

**Step 5 — Verify.**

Does your clean version do the same thing as the original cases in order?

```
Case 0 did: message = "Hello " + name         ✓
Case 1 did: result = message.upper()          ✓
Case 2 returned: result                       ✓
Clean version does the same thing             ✓
```

---

### Reference Notes

```
_sv = 0           → state variable, tracks which block runs next
_rv = None        → return value holder
while True:       → loop runs until state goes negative
_sv = N+1         → move to the next block
_sv = -1          → signal to exit the loop
if _sv < 0: break → exit condition
return _rv        → after the loop, return what was stored
Cases are numbered from 0 — read them in order
```

---

## Concept 9 — Opaque Predicates

### What It Is

An opaque predicate is an `if` condition that is always true (or always false) but looks like it might not be. Real code is wrapped inside the `if` block. The `else` branch does nothing.

Common examples from real obfuscators:

```python
if 2**8 == 256:              # always True  (2 to the 8th power is 256)
if (0xFF & 0xFF) == 255:     # always True  (AND of anything with itself equals itself)
if (1 ^ 0) != 0:             # always True  (1 XOR 0 is 1, which is not 0)
if 3 * 7 > 20:               # always True  (21 is always greater than 20)
```

Before opaque predicates:

```python
x = 10
print(x)
```

After wrapping:

```python
if 2**8 == 256:
    x = 10
else:
    pass
if (0xFF & 0xFF) == 255:
    print(x)
else:
    pass
```

### Why It Is Used

A reader wastes time asking: when does the else branch run? The answer is: never. But you have to realize that first. It slows down analysis and clutters the code with fake decision points.

### How to Recognize It

Look for `if` conditions made entirely of integer math with no variable names. Red flags:

```
Conditions using only numbers, ** * ^ & | with no variables at all
else: pass  underneath almost every if block
Lots of if blocks each containing only one or two statements
```

### How to Beat It — Step by Step

**Step 1 — Find an if block with a numeric-only condition.**

```python
if (0xFF & 0xFF) == 255:
    result = x + y
else:
    pass
```

---

**Step 2 — Evaluate the condition in Python.**

```python
print((0xFF & 0xFF) == 255)   # → True
```

Always True.

---

**Step 3 — Strip the wrapper. Keep only the body.**

The else is `pass` — it does nothing. The if body always runs. So:

```python
# Before
if (0xFF & 0xFF) == 255:
    result = x + y
else:
    pass

# After
result = x + y
```

---

**Step 4 — Repeat for every opaque predicate in the file.**

For each `if` with a numeric-only condition:
- Evaluate in Python
- Always True → keep the body, delete the wrapper and else
- Always False → delete the whole block (it is dead code)

---

### Reference Notes

```
Opaque predicate = condition that never changes at runtime
Always True  → real code is in the if body
Always False → code inside is dead, delete the whole block
else: pass   → never runs for always-True predicates
Test: paste the condition into Python REPL and print it
2**8 == 256         → always True
(0xFF & 0xFF) == 255 → always True
(1 ^ 0) != 0        → always True
3 * 7 > 20          → always True (21 > 20)
No variables in the condition = strong sign it is opaque
```

---

## Reading a Fully Obfuscated File

A real obfuscator stacks all these techniques together. The code at the start of this guide runs 9 passes:

```
Pass 1 — strip docstrings
Pass 2 — rename all names to I/l/1 junk
Pass 3 — inject fake dead functions
Pass 4 — build string pool with chr() encoding
Pass 5 — flatten all functions into while/state machines
Pass 6 — wrap statements in opaque predicates
Pass 7 — tangle integers with nested +/-/*/XOR
Pass 8 — wrap some values inside (lambda: val)()
Pass 9 — convert all plain integers to hex/bin/oct
```

After all 9 passes, a 4-line function looks like this:

```python
def _IlIlIlI(_lIl, _llI):
    _IlIl = 0b0
    _lIlI = None
    while True:
        if _IlIl == 0b0:
            if (0xFF & 0xFF) == 0xFF:
                _lllI = _lIlIlII(0b0) + _lIl
                _IlIl = 0b1
            else:
                pass
        elif _IlIl == 0b1:
            if 0x3 * 0x7 > 0x14:
                _IlIlI = _lllI.upper()
                _IlIl = 0b10
            else:
                pass
        elif _IlIl == 0b10:
            _lIlI = _IlIlI
            _IlIl = -(0b1)
        if _IlIl < 0b0:
            break
    return _lIlI
```

That was originally:

```python
def greet(name):
    message = "Hello " + name
    result = message.upper()
    return result
```

### The Stripping Order

Do not try to read the whole thing at once. Strip one layer at a time, in this order:

---

**Layer 1 — Convert all number bases to decimal.**

Before anything else, convert every `0b`, `0o`, `0xFF` literal to plain decimal. Use Python:

```python
print(0b10)    # → 2
print(0xFF)    # → 255
print(0o377)   # → 255
```

This makes all subsequent steps easier to read.

---

**Layer 2 — Strip opaque predicates.**

Find every `if [numeric condition]:` where the else is `pass`. Evaluate it. If always True, keep the body and delete the wrapper.

---

**Layer 3 — Unflatten control flow.**

For every function that starts with `while True:` and a state variable, apply the steps from Concept 8:
- List the cases in order
- Strip state assignments
- Write the cases as a normal function body

---

**Layer 4 — Rebuild the string pool.**

Decode every element in the pool list. Map each index to its decoded string. Replace every `_D(N)` call with the actual string.

---

**Layer 5 — Rename variables.**

You should now have readable code with junk variable names. Apply Level 1 renaming: trace what each variable holds, give it a meaningful name.

---

**Layer 6 — Remove dead code.**

Scan for unused functions and variables. Delete them.

---

After these six layers, the original logic should be visible.

---

## Summary

```
Structural obfuscation hides meaning, not data.
Nothing needs to be decoded — the structure is just rearranged.
Strip layers in order: number bases → predicates → flow → strings → names → dead code.
Never run the full file. Always strip and read first.
One layer at a time. Do not try to read everything at once.
```

---

## You Learned

- Structural obfuscation rearranges code — no encoding to "break", just wrappers to strip
- String pooling: find the pool, decode each entry, map indexes, replace calls
- Control flow flattening: find the state variable, list cases in order, copy real statements, ignore state machinery
- Opaque predicates: evaluate the condition in Python — always True means strip the wrapper
- Fully obfuscated files: strip in layers, number bases first, predicates second, flow third

---

## What Is Next

The next planned section covers compiled code and binary reversing using real tools. That is a different world from Python scripts — but the same core idea applies: find the decode step and undo it one layer at a time.

[Level 5 — Reversing Python Executables](level-5.md) — PyInstaller, pyinstxtractor, Ghidra intro

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 3](level-3.md) &nbsp;|&nbsp; Level 4

---

[References](references.md)
