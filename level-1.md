> **Level 1 of 4 — Easy**
> No experience needed. Start here.

# Level 1 — Getting Started

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; Level 1 &nbsp;|&nbsp; [Level 2 →](level-2.md)

---

**You will learn:**
- What obfuscation is and why people use it
- What name mangling looks like
- How to rename junk variables to understand code

**Time:** About 10–15 minutes

---

## What Is Obfuscation?

Obfuscation is making code hard to read without changing what it does.

The computer still runs the code fine. Only the human reader gets confused.

Think of it like a disguise. The person underneath is the same — they just look different on the outside.

> **The most important idea in this whole guide:**
> Obfuscation is a disguise, not a lock.
> The machine always removes the disguise to run the code.
> That is your way in.

---

## Why Does It Exist?

People use obfuscation for a few reasons:

- Hiding malicious code so security tools miss it
- Protecting commercial software from being copied
- Making it harder for someone to reverse-engineer a program

Understanding it is a key skill in defensive security and malware analysis.

---

## Concept 1 — Name Mangling

### What It Is

Name mangling is renaming variables and functions to names that look meaningful but are not.

The most common trick uses three characters that look almost identical in most fonts:

```
Uppercase I  →  I
Lowercase l  →  l
The digit 1  →  1
```

Put them together: `IlI`, `lII`, `Il1`, `lIl`

You cannot tell them apart at a glance. That is the whole point.

The code runs exactly the same. The computer does not care what a variable is named — only that the name is used consistently. A human reader loses all context.

### What It Looks Like

Here is obfuscated code using name mangling:

```python
IlI = 10
lII = 20
Il1 = IlI + lII
lIl = Il1 * 2
print(lIl)
```

Can you tell what it does? Probably not quickly.

Here is the same code after renaming:

```python
first_num  = 10
second_num = 20
total      = first_num + second_num
result     = total * 2
print(result)
```

Same code. Completely readable now.

### How to Beat It — Step by Step

**Step 1 — Ignore the names. Read what each line does.**

Do not try to understand the names yet. Just describe each line in plain English.

```
Line 1: some variable gets the value 10
Line 2: some variable gets the value 20
Line 3: some variable = (line 1) + (line 2)
Line 4: some variable = (line 3) × 2
Line 5: print (line 4)
```

---

**Step 2 — Figure out what each variable holds.**

Go back to each line. Write down what value the left-side variable holds.

```
IlI → holds 10
lII → holds 20
Il1 → holds IlI + lII  → holds 10 + 20  → holds 30
lIl → holds Il1 * 2    → holds 30 * 2   → holds 60
```

---

**Step 3 — Choose a new name based on what it holds.**

```
IlI holds 10          → rename to: first_num
lII holds 20          → rename to: second_num
Il1 holds their sum   → rename to: total
lIl holds total × 2   → rename to: result
```

---

**Step 4 — Rewrite with the new names.**

```python
first_num  = 10
second_num = 20
total      = first_num + second_num   # 10 + 20 = 30
result     = total * 2                # 30 * 2  = 60
print(result)
```

---

**Step 5 — Verify the math.**

```
first_num  = 10
second_num = 20
total      = 10 + 20 = 30
result     = 30 × 2  = 60
Output: 60
```

Done. The code prints `60`.

---

### Reference Notes

```
IlI → first_num  → held 10
lII → second_num → held 20
Il1 → total      → held 30  (10 + 20)
lIl → result     → held 60  (30 × 2)
Output: 60
I, l, 1 all look similar in most fonts — that is the trick
Renaming never changes what the code does
```

---

## Practice Problems

Work these out yourself before checking. Write each step on paper or in a file.

**Problem 1 — Simple rename**

```python
lIl = 5
IlI = 3
Il1 = lIl * IlI
print(Il1)
```

Questions to answer:
- What does `lIl` hold?
- What does `IlI` hold?
- What does `Il1` hold?
- What does the code print?

---

**Problem 2 — Longer rename**

```python
IlI  = 100
lII  = 25
Il1  = IlI - lII
lIl  = Il1 * 2
IIl  = lIl + IlI
print(IIl)
```

Steps to follow:
1. What does each variable hold? (trace top to bottom)
2. Write a new name for each one
3. Rewrite the code with new names
4. What does it print?

---

## You Learned

- Obfuscation hides meaning from humans, not from computers
- Name mangling renames variables to look-alike junk using I, l, and 1
- To reverse it: ignore the names first, trace what each variable holds, then rename
- The code output never changes — only your ability to read it

---

**Navigation:** &nbsp; [Home](README.md) &nbsp;|&nbsp; Level 1 &nbsp;|&nbsp; [Level 2 →](level-2.md)
