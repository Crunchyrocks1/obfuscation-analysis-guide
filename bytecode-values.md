# Bytecode Value Meanings

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 7](level-7.md) &nbsp;|&nbsp; [Tools Reference](tools.md)

Most instructions use `N` as an internal slot index — the real value is always in the `()` after it, so you can ignore `N`.
A few instructions use `N` to mean something specific. This page covers all of them, with Python examples showing what code produces each value.

---

## Quick Rule of Thumb

| N is a real value | N is just a slot index — read the `()` instead |
|-------------------|------------------------------------------------|
| `MAKE_FUNCTION` | `LOAD_CONST` |
| `CALL` | `LOAD_GLOBAL` |
| `BINARY_OP` | `LOAD_FAST` |
| `COMPARE_OP` | `LOAD_NAME` |
| `BUILD_LIST` / `BUILD_TUPLE` | `LOAD_ATTR` / `LOAD_METHOD` |
| Any jump instruction | `STORE_NAME` / `STORE_FAST` / `STORE_ATTR` |

---

## MAKE_FUNCTION N

`N` is a bitmask — a set of flags added together. Each flag tells you something extra about the function being created.

| N | What it means |
|---|--------------|
| `0` | Plain function — no defaults, no type hints, no closure |
| `1` | Has positional defaults — `def f(x=1, y=2)` |
| `2` | Has keyword-only defaults — `def f(*, x=1)` |
| `4` | Has type annotations — `def f(x: int) -> str` |
| `8` | Is a closure — captures a variable from an outer scope |

Values combine by addition: `9` = `1 + 8` = has defaults AND is a closure. In obfuscated code you will almost always see `0` (plain) or `8` (closure/lambda chain).

**Python → bytecode examples:**

```python
# Produces MAKE_FUNCTION 0 — plain function, nothing special
def greet():
    print("hello")
```
```
  LOAD_CONST    0 (<code object greet>)
  MAKE_FUNCTION 0
  STORE_NAME    0 (greet)
```

---

```python
# Produces MAKE_FUNCTION 1 — has a default argument value
def greet(name="world"):
    print(name)
```
```
  LOAD_CONST    1 ("world")
  BUILD_TUPLE   1
  LOAD_CONST    2 (<code object greet>)
  MAKE_FUNCTION 1
  STORE_NAME    0 (greet)
```

---

```python
# Produces MAKE_FUNCTION 8 — closure: inner uses x from outer scope
def outer():
    x = 10
    def inner():
        return x       # x lives in outer, not inner
    return inner
```
```
  (inside outer's bytecode)
  LOAD_CLOSURE  0 (x)
  BUILD_TUPLE   1
  LOAD_CONST    1 (<code object inner>)
  MAKE_FUNCTION 8
  STORE_FAST    1 (inner)
```

---

## CALL N

`N` is the number of positional arguments passed to the function.

| N | What it means | Python equivalent |
|---|--------------|-------------------|
| `0` | No arguments | `f()` |
| `1` | One argument | `f(x)` |
| `2` | Two arguments | `f(x, y)` |
| `3` | Three arguments | `f(x, y, z)` |

> If `KW_NAMES` appears before `CALL`, some of those arguments are keyword arguments (e.g. `f(key=value)`).

**Python → bytecode examples:**

```python
start()           # CALL 0
```
```
  PUSH_NULL
  LOAD_GLOBAL   0 (start)
  PRECALL       0
  CALL          0
```

---

```python
_XD(data, 0xAA)   # CALL 2 — XOR decode call seen in game_sim
```
```
  PUSH_NULL
  LOAD_GLOBAL   0 (NULL + _XD)
  LOAD_NAME     1 (data)
  LOAD_CONST    2 (170)
  PRECALL       2
  CALL          2
```

---

## BINARY_OP N

`N` is a fixed code for which math or bitwise operation to perform on the two values on the stack.

| N | Operator | What it does |
|---|----------|-------------|
| `0` | `+` | Add |
| `1` | `&` | Bitwise AND |
| `2` | `//` | Floor divide (rounds down: `7 // 2` = `3`) |
| `5` | `*` | Multiply |
| `6` | `%` | Remainder, or string formatting (`"score: %d" % n`) |
| `9` | `>>` | Right bit shift |
| `10` | `-` | Subtract |
| `11` | `/` | True divide (gives a float: `7 / 2` = `3.5`) |
| `12` | `^` | XOR — the main obfuscation operator |
| `13` | `+=` | In-place add |

**Python → bytecode examples:**

```python
result = a + b    # BINARY_OP 0
```
```
  LOAD_FAST    0 (a)
  LOAD_FAST    1 (b)
  BINARY_OP    0 (+)
  STORE_FAST   2 (result)
```

---

```python
decoded = byte ^ 0xAA    # BINARY_OP 12 — XOR, appears constantly in obfuscated code
```
```
  LOAD_FAST    0 (byte)
  LOAD_CONST   1 (170)
  BINARY_OP   12 (^)
  STORE_FAST   1 (decoded)
```

---

```python
hp -= damage    # BINARY_OP 13 — in-place subtract (shown as += with negative, or as -=)
```
```
  LOAD_FAST    0 (hp)
  LOAD_FAST    1 (damage)
  BINARY_OP   13 (+=)
  STORE_FAST   0 (hp)
```

---

## COMPARE_OP N

`N` is a fixed code for which comparison to make. The result is True or False, and is usually consumed immediately by a jump instruction.

| N | Operator | What it means |
|---|----------|--------------|
| `0` | `<` | Less than |
| `2` | `==` | Equal to |
| `4` | `>` | Greater than |
| `5` | `>=` | Greater than or equal |

**Python → bytecode examples:**

```python
if hp < 0:        # COMPARE_OP 0
    game_over()
```
```
  LOAD_FAST                0 (hp)
  LOAD_CONST               1 (0)
  COMPARE_OP               0 (<)
  POP_JUMP_FORWARD_IF_FALSE  (skip to after game_over call)
  ...
```

---

```python
if state == 3:    # COMPARE_OP 2 — state machine check, common in game_sim
    fire()
```
```
  LOAD_FAST    0 (state)
  LOAD_CONST   1 (3)
  COMPARE_OP   2 (==)
  POP_JUMP_FORWARD_IF_FALSE  ...
```

---

## BUILD_LIST N / BUILD_TUPLE N

`N` is the number of items to take off the stack and pack into the list or tuple.

| N | What it builds |
|---|---------------|
| `0` | Empty: `[]` or `()` |
| `1` | Single item: `[x]` or `(x,)` |
| `3` | Three items: `[a, b, c]` |
| `9` | Nine items — e.g. `_SP = [s0, s1, s2, s3, s4, s5, s6, s7, s8]` in game_sim |

**Python → bytecode examples:**

```python
items = []        # BUILD_LIST 0
```
```
  BUILD_LIST   0
  STORE_NAME   0 (items)
```

---

```python
point = (x, y, z)   # BUILD_TUPLE 3
```
```
  LOAD_FAST    0 (x)
  LOAD_FAST    1 (y)
  LOAD_FAST    2 (z)
  BUILD_TUPLE  3
  STORE_FAST   3 (point)
```

---

## Jump Instructions — N is a byte offset

For all jump instructions, `N` is the **byte offset to land on** — the same numbers in the left column of the dis output. You do not calculate these; just find the line whose offset matches `N`.

**Common jump instructions:**

| Instruction | When it jumps |
|-------------|--------------|
| `POP_JUMP_FORWARD_IF_FALSE N` | Jumps if the last comparison was False — start of an `if` block |
| `POP_JUMP_FORWARD_IF_TRUE N` | Jumps if True |
| `JUMP_FORWARD N` | Always jumps forward — end of the `if` branch in an `if/else` |
| `JUMP_BACKWARD N` | Always jumps back — bottom of a `while` loop |
| `FOR_ITER N` | Jumps to `N` when the iterator runs out — end of a `for` loop |

**Python → bytecode example — if/else:**

```python
if hp > 0:
    print("alive")
else:
    print("dead")
```
```
  LOAD_FAST                 0 (hp)
  LOAD_CONST                1 (0)
  COMPARE_OP                4 (>)
  POP_JUMP_FORWARD_IF_FALSE 30     ← if hp is NOT > 0, jump to offset 30
  ...  (alive branch)
  JUMP_FORWARD              40     ← skip the else branch, jump to offset 40
  30 LOAD_GLOBAL  (print)
  ...  (dead branch)
  40 ...                           ← code continues here
```

---

**Python → bytecode example — for loop:**

```python
for item in items:
    process(item)
```
```
  LOAD_NAME   0 (items)
  GET_ITER
  FOR_ITER    28              ← when items runs out, jump to offset 28
  STORE_FAST  0 (item)
  ...  (loop body)
  JUMP_BACKWARD               ← go back to FOR_ITER
  28 ...                      ← loop is done, code continues here
```
