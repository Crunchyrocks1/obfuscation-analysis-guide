# Bytecode Value Meanings

A reference for opcodes where the number `N` is a **real value** — not just a slot index.

Most instructions use `N` as an internal lookup index (the actual value is always in the `()` after it). But a few instructions use `N` to mean something specific. This page covers all of them.

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; [← Level 7](level-7.md) &nbsp;|&nbsp; [Tools Reference](tools.md)

---

## MAKE_FUNCTION N — function flags (bitmask)

`MAKE_FUNCTION 0` is the most common — a plain function with no extras. But `N` can be any combination of these flags added together:

| N | Flag | What it means |
|---|------|--------------|
| 0 | (none) | Plain function. No defaults, no annotations, no closure |
| 1 | `0x01` | Has **positional defaults** — e.g. `def f(x=1, y=2)` |
| 2 | `0x02` | Has **keyword-only defaults** — e.g. `def f(*, x=1)` |
| 4 | `0x04` | Has **annotations** — e.g. `def f(x: int) -> str` |
| 8 | `0x08` | Is a **closure** — uses variables from an outer function |

Values combine by addition because they are bit flags:

| N | Meaning |
|---|---------|
| 3 | 1+2 — has positional defaults AND keyword-only defaults |
| 5 | 1+4 — has positional defaults AND annotations |
| 9 | 1+8 — has positional defaults AND is a closure |
| 12 | 4+8 — has annotations AND is a closure |

**In obfuscated code you will almost always see `0` or `8`.** `8` means the function captures a variable from the scope around it — common in lambda chains.

---

## CALL N — number of arguments

`N` is the number of positional arguments being passed to the function.

| N | What was pushed before the call |
|---|--------------------------------|
| 0 | No arguments (the iterator was set up separately by GET_ITER) |
| 1 | One argument — e.g. `f(x)` |
| 2 | Two arguments — e.g. `f(x, y)` |
| 3 | Three arguments — e.g. `f(x, y, z)` |

If you see `KW_NAMES` before the call, some of those arguments are keyword arguments.

---

## BINARY_OP N — which operator

`N` is a fixed code for the math or bitwise operation being performed.

| N | Operator | Example |
|---|----------|---------|
| 0 | `+` | `a + b` |
| 1 | `&` | `a & b` (bitwise AND) |
| 2 | `//` | `a // b` (floor divide, rounds down) |
| 5 | `*` | `a * b` |
| 6 | `%` | `a % b` (remainder, also `"hello %s" % name`) |
| 9 | `>>` | `a >> b` (right bit shift) |
| 10 | `-` | `a - b` |
| 11 | `/` | `a / b` (true divide, gives float) |
| 12 | `^` | `a ^ b` (XOR — the main obfuscation operator) |
| 13 | `+=` | `a += b` (in-place add) |

---

## COMPARE_OP N — which comparison

`N` is a fixed code for the comparison being made.

| N | Operator | Example |
|---|----------|---------|
| 0 | `<` | `a < b` |
| 2 | `==` | `a == b` |
| 4 | `>` | `a > b` |
| 5 | `>=` | `a >= b` |

---

## BUILD_LIST N / BUILD_TUPLE N — how many items

`N` is the number of items to pop off the stack and put into the list or tuple.

| N | What it builds |
|---|---------------|
| 0 | Empty list `[]` or empty tuple `()` |
| 1 | One item: `[x]` |
| 3 | Three items: `[x, y, z]` |
| 9 | Nine items — e.g. the `_SP` list with 9 string pool entries |

---

## Jump instructions — N is a byte offset

For all jump instructions (`JUMP_FORWARD`, `POP_JUMP_FORWARD_IF_FALSE`, `FOR_ITER`, etc.), `N` is the **byte offset to jump to** in the bytecode stream — the same numbers shown in the left column of the dis output.

You do not need to calculate these. To follow a jump, find the instruction whose offset matches `N`.

**Example:**
```
 32 POP_JUMP_FORWARD_IF_FALSE   58
 34 LOAD_FAST   0 (hp)
 ...
 58 LOAD_CONST  1 (None)        ← this is where the jump lands
```

If the condition is false, skip everything between offset 32 and offset 58. That is a standard `if` block.

---

## FOR_ITER N — where to go when the loop ends

`N` is the offset just past the end of the loop body. When the iterator runs out of items, Python jumps to `N` and continues from there.

```
 10 GET_ITER
 12 FOR_ITER   30              ← when done, jump to offset 30
 14 STORE_FAST  0 (item)
 ...  (loop body)
 28 JUMP_BACKWARD  12          ← go back to FOR_ITER
 30 LOAD_CONST  ...            ← FOR_ITER lands here when exhausted
```

---

## Quick rule of thumb

| Is N a real value or a slot index? | How to tell |
|------------------------------------|------------|
| Real value | `MAKE_FUNCTION`, `CALL`, `BINARY_OP`, `COMPARE_OP`, `BUILD_LIST`, `BUILD_TUPLE`, any jump instruction |
| Slot index (ignore it, read the `()`) | `LOAD_CONST`, `LOAD_GLOBAL`, `LOAD_FAST`, `LOAD_NAME`, `LOAD_ATTR`, `LOAD_METHOD`, `STORE_NAME`, `STORE_FAST`, `STORE_ATTR` |
