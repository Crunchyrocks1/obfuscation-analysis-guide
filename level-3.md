> **Level 3 of 4 — Hard**
> You should have read Levels 1 and 2 first.

# Level 3 — Logic Obfuscation

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 2](level-2.md) &nbsp;|&nbsp; Level 3 &nbsp;|&nbsp; [Level 4 →](level-4.md)

---

**You will learn:**
- How dead code is used to hide what matters
- How nested lambdas disguise simple logic
- How `exec` and `eval` hide entire programs inside strings
- A 6-step method for reversing any basic obfuscated file

**Time:** About 20–25 minutes

---

## Concept 4 — Dead Code

### What It Is

Dead code is code that never runs or never affects the output. It is there to confuse the reader and slow down analysis tools.

Two types:

- **Unreachable code** — code that can never be reached, like after a `return` or inside `if False:`
- **Unused code** — variables that are set but never read, functions defined but never called, imports that are never used

### Why It Is Used

A reader wastes time trying to understand a function that is never called. Analysis tools may flag the wrong things. The real code hides inside the noise.

### How to Beat It

Look for what is actually called and used. Delete everything that is not.

Tools that help:
- `Vulture` — finds unused functions and variables: `pip install vulture`, then `vulture yourfile.py`
- `pyflakes` — finds unused imports: `pip install pyflakes`, then `pyflakes yourfile.py`

### Worked Example — Step by Step

Start with this:

```python
import os       # used below
import sys      # never used
import random   # never used

def calculate(a, b):
    junk = 999      # set here, never read again
    return a + b

def unused_func():       # defined, never called
    print("I never run")

result = calculate(10, 20)
print(result)
```

---

**Step 1 — List every import, function, and variable.**

```
Imports:   os, sys, random
Functions: calculate, unused_func
Variables: junk (inside calculate)
```

---

**Step 2 — Find which ones are actually used.**

Scan the code below the definitions. What gets called or referenced?

```
os         → not referenced below    ✗ dead import
sys        → not referenced below    ✗ dead import
random     → not referenced below    ✗ dead import
calculate  → called on the last line ✓ used
unused_func → never called           ✗ dead function
junk       → set but never read      ✗ dead variable
```

---

**Step 3 — Remove everything dead.**

```python
def calculate(a, b):
    return a + b

result = calculate(10, 20)
print(result)
# Output: 30
```

Same output. Much shorter.

---

### Reference Notes

```
Dead import    → imported but never referenced
Dead variable  → assigned but never read
Dead function  → defined but never called
Unreachable    → code after return, inside if False, inside while False
Vulture:  pip install vulture  |  run: vulture script.py
pyflakes: pip install pyflakes |  run: pyflakes script.py
```

---

## Concept 5 — Lambda Obfuscation

### What It Is

A lambda is a one-line anonymous function. The basic form:

```python
add = lambda x, y: x + y
# same as:
def add(x, y):
    return x + y
```

Obfuscators nest lambdas inside each other and call them immediately. Each layer wraps the one inside it. The result looks like complex code but hides something simple.

### Why It Is Used

Nested lambdas are legal Python and run correctly. Combined with junk names, a chain of three nested lambdas can hide something as simple as `12 + 30`.

### How to Beat It

Unfold from the outside in. Find the outermost lambda. What argument does it take? What does it do with that argument? Replace each lambda with a named function and work through it one step at a time.

### Worked Example — Step by Step

Start with this:

```python
IlI = (lambda Il: (lambda lI: (lambda II: II(Il, lI))(lambda x, y: x + y))(30))(12)
print(IlI)
```

---

**Step 1 — Find the outermost lambda and what it is called with.**

The whole expression ends with `(12)`. That means the outermost lambda is called with `12`.

```
(lambda Il: ...)(12)
```

So `Il = 12` for everything inside.

---

**Step 2 — Remove that layer. Look at what is left.**

Replace `Il` with `12` and look at the inside:

```
(lambda lI: (lambda II: II(12, lI))(lambda x, y: x + y))(30)
```

This ends with `(30)`. The next lambda takes `lI = 30`.

---

**Step 3 — Remove that layer.**

Replace `lI` with `30`:

```
(lambda II: II(12, 30))(lambda x, y: x + y)
```

This calls the last lambda with `lambda x, y: x + y` as the argument. So `II = lambda x, y: x + y`.

---

**Step 4 — Finish the call.**

`II(12, 30)` → `(lambda x, y: x + y)(12, 30)` → `12 + 30` → `42`

---

**Step 5 — Rewrite as named functions.**

```python
def add(x, y):
    return x + y

result = add(12, 30)
print(result)
# Output: 42
```

---

### Reference Notes

```
lambda x: expr         → anonymous function, returns expr
(lambda x: f(x))(val)  → calls the lambda immediately with val
Unfold rule: work from outside inward, one lambda at a time
Value after closing ) → the argument being passed in
```

---

## Concept 6 — Dynamic Execution

### What It Is

Dynamic execution means the program builds code as a string and runs it. The key functions:

- `exec(string)` — runs a string as Python code
- `eval(string)` — evaluates a string as an expression
- `getattr(object, name)` — gets a method from an object by its string name

The actual code never appears in the source file. Only an encoded blob and a decode call appear. The real code assembles itself in memory at runtime.

This is the most common technique in script-based malware.

### The Golden Rule

> **Replace `exec` and `eval` with `print`.**
> Never run the decoded code first.
> Print it, read it, understand it, then decide.

This is called static analysis — reading code without running it.

### Worked Example — Step by Step

Start with this:

```python
import base64
IlI = b'cHJpbnQoIkhlbGxvIFdvcmxkIik='
exec(base64.b64decode(IlI).decode())
```

---

**Step 1 — Identify what is being passed to exec.**

The argument is `base64.b64decode(IlI).decode()` — a decode operation. Its result gets passed to `exec`.

---

**Step 2 — Replace exec with print. Decode separately.**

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

You can now see the hidden code. It is just a print statement. Harmless here. But you checked first — that is the right habit.

---

**Step 4 — Rewrite clean.**

```python
print("Hello World")
```

---

**Worked Example — getattr**

```python
import os
func_name = chr(115)+chr(121)+chr(115)+chr(116)+chr(101)+chr(109)
IlI = getattr(os, func_name)
IlI("whoami")
```

**Step 1 — Decode the chr string first (using Level 2 skills).**

```
chr(115) = s
chr(121) = y
chr(115) = s
chr(116) = t
chr(101) = e
chr(109) = m
```

`func_name = "system"`

**Step 2 — Understand what getattr does here.**

`getattr(os, "system")` is exactly the same as `os.system`. The code hid the function name in a chr string so the word `system` never appears directly.

**Step 3 — Read what it would call.**

`IlI("whoami")` → `os.system("whoami")` — runs a shell command.

Do not run this. Now you know what it does.

---

### Reference Notes

```
exec(s)        → runs string s as Python code — dangerous
eval(s)        → evaluates string s as an expression
getattr(o, s)  → gets attribute named s from object o
print vs exec  → safest deobfuscation trick: swap exec for print
Static analysis  → read code without running it
Dynamic analysis → run in a controlled environment and observe
base64 + exec  → extremely common malware pattern
```

---

## Putting It Together — The 6-Step Method

When you open an obfuscated Python file, work through these steps in order:

```
Step 1 — Rename junk names to meaningful ones
Step 2 — Decode encoded numbers (bases, XOR chains)
Step 3 — Decode encoded strings (chr, hex, base64, XOR)
Step 4 — Strip dead code (unused, unreachable)
Step 5 — Unfold lambdas and expression chains
Step 6 — Print instead of run (for exec / eval / getattr)
```

> **Key rule: if you cannot read it, do not run it.**

Work through each step in a scratch file. After each step the code should be slightly more readable. Do not skip steps — sometimes step 2 reveals something you need step 3 for.

---

### Full Worked Example — All Steps Combined

Start with this obfuscated code:

```python
import base64

IlI  = 0b1010 ^ 0x06
lII  = chr(72)+chr(101)+chr(108)+chr(108)+chr(111)
Il1  = 999
IIl  = b'V29ybGQ='

def _unused():
    x = 0
    return x

result = base64.b64decode(IIl).decode()
exec("print(" + repr(lII + result) + ")")
```

---

**Step 1 — Rename junk names.**

Read what each variable holds:

```
IlI  → holds a number (decode first)
lII  → holds a chr string (decode first)
Il1  → holds 999, never used below → dead
IIl  → holds a base64 bytes value (decode first)
_unused → defined, never called → dead
```

Skip renaming until we decode — rename and decode at the same time.

---

**Step 2 — Decode the number.**

```python
print(0b1010 ^ 0x06)   # → 12
```

`IlI → 12 → rename to: num_val`

---

**Step 3 — Decode the strings.**

```
chr(72)  = H
chr(101) = e
chr(108) = l
chr(108) = l
chr(111) = o
```

`lII → "Hello" → rename to: greeting`

```python
import base64
print(base64.b64decode(b'V29ybGQ=').decode())   # → World
```

`IIl → "World" → rename to: target`

---

**Step 4 — Strip dead code.**

```
Il1 = 999       → never read → delete
def _unused():  → never called → delete
```

---

**Step 5 — No lambdas here. Skip.**

---

**Step 6 — Replace exec with print.**

The exec line builds a string and runs it. Replace exec with print first:

```python
print("print(" + repr("Hello" + "World") + ")")
# Output: print('HelloWorld')
```

Now we know the exec would have run `print('HelloWorld')`. Rewrite directly:

```python
print("HelloWorld")
```

---

**Final clean version:**

```python
greeting = "Hello"
target   = "World"
print(greeting + target)
# Output: HelloWorld
```

---

## You Learned

- Dead code is noise — spot what is never called or never read, then delete it
- Nested lambdas unfold from outside inward, one layer at a time
- `exec` and `eval` are red flags — always replace with `print` first, never run blind
- The 6-step method: rename → decode numbers → decode strings → strip dead → unfold lambdas → print not run

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 2](level-2.md) &nbsp;|&nbsp; Level 3 &nbsp;|&nbsp; [Level 4 →](level-4.md)
