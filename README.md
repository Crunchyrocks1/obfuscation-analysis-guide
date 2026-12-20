# Analyzing Obfuscated Code

A guide to reading and reversing obfuscated Python code.
Written for beginners. No experience needed to start.

> **Educational use only.** This guide is for learning and defensive security analysis.
> Always have written permission before analyzing code on systems you do not own.
> *Made with AI under human direction.*

---

## Pick Your Level

| Level | Difficulty | You Should Know Before | Topics Covered |
|-------|------------|------------------------|----------------|
| [Level 1](level-1.md) | Easy | Nothing — start here | What obfuscation is, name mangling |
| [Level 2](level-2.md) | Medium | Level 1 | Number encoding, string encoding |
| [Level 3](level-3.md) | Hard | Level 2 | Dead code, lambdas, dynamic execution |
| [Level 4](level-4.md) | Advanced | Level 3 | Structural obfuscation, reading full obfuscated files |
| [Level 5](level-5.md) | Expert | Level 4 | Reversing Python EXEs — PyInstaller extraction, bytecode decompilation, Ghidra intro |

---

## Not sure where to start?

If you have never looked at obfuscated code before, start at **Level 1**.

If you already know what `chr(72)` does and you understand XOR, try **Level 2**.

If you have reversed basic encoded strings and want to tackle code structure, try **Level 3**.

If you are comfortable with all of that and want to tackle professional-grade obfuscation, go to **Level 4**.

If you have done Level 4 and want to work with actual compiled EXE files, go to **Level 5**.

---

[→ Start at Level 1](level-1.md) &nbsp;&nbsp; [Tools & One-Liners](tools.md) &nbsp;&nbsp; [References](references.md)
