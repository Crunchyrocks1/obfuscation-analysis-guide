#!/usr/bin/env python3
"""
pyscan.py — Automated bytecode analysis for obfuscated Python
Reads a .pyc file and produces a structured report:
  strings, XOR data, functions, classes, dead code, alerts, and notes.

Usage:
    python pyscan.py <file.pyc>
    python pyscan.py <file.pyc> --out report.txt
    python pyscan.py <file.pyc> --quiet      (file only, no console output)
"""

import dis
import marshal
import sys
import os
import re
from pathlib import Path
from datetime import datetime
from collections import defaultdict


# ══════════════════════════════════════════════════════════════════════════════
#  File loading
# ══════════════════════════════════════════════════════════════════════════════

def load_pyc(path):
    """Load a .pyc file and return the top-level code object."""
    with open(path, 'rb') as f:
        f.read(16)  # skip: magic (4), bit field (4), timestamps (4), size (4)
        return marshal.loads(f.read())


# ══════════════════════════════════════════════════════════════════════════════
#  Code object traversal
# ══════════════════════════════════════════════════════════════════════════════

def all_code_objects(code, parent='<module>'):
    """Yield (name, code_object) for every code object recursively."""
    name = code.co_name if code.co_name != '?' else parent
    yield name, code
    for const in code.co_consts:
        if hasattr(const, 'co_code'):
            yield from all_code_objects(const, name)


def instrs(code):
    return list(dis.get_instructions(code))


def is_genexpr(code):
    return any(i.opname == 'RETURN_GENERATOR' for i in dis.get_instructions(code))


# ══════════════════════════════════════════════════════════════════════════════
#  Detectors
# ══════════════════════════════════════════════════════════════════════════════

def find_imports(module_code):
    """Return (module_name, stored_as) pairs from IMPORT_NAME + STORE_NAME."""
    results = []
    il = instrs(module_code)
    for i, ins in enumerate(il):
        if ins.opname == 'IMPORT_NAME':
            for j in range(i + 1, min(i + 6, len(il))):
                if il[j].opname == 'STORE_NAME':
                    results.append((ins.argval, il[j].argval))
                    break
    return results


def find_chr_strings(code):
    """
    Find chr-encoded strings by locating LOAD_CONST(tuple) just before GET_ITER.
    Returns list of dicts: decoded, tuple, offset, source_name.
    """
    results = []
    il = instrs(code)
    for i, ins in enumerate(il):
        if ins.opname == 'GET_ITER':
            for j in range(i - 1, max(-1, i - 7), -1):
                if il[j].opname == 'LOAD_CONST' and isinstance(il[j].argval, tuple):
                    tup = il[j].argval
                    if (len(tup) >= 1
                            and all(isinstance(x, int) and 0 <= x <= 127 for x in tup)):
                        decoded = ''.join(chr(x) for x in tup)
                        if decoded.isprintable() and len(decoded) >= 1:
                            results.append({
                                'decoded': decoded,
                                'tuple': tup,
                                'offset': il[j].offset,
                                'source': code.co_name,
                            })
                    break
    return results


def find_xor_data(module_code):
    """
    Find XOR-encoded byte arrays: tuples with values > 127 stored to a name.
    Also find likely XOR keys (integers 16-255 passed to 2-arg calls alongside
    a known byte array name).
    Returns (arrays, keys) where:
      arrays = list of {name, data, offset}
      keys   = list of int
    """
    arrays = []
    keys_found = set()

    # Find byte arrays stored at module level.
    # Stop backward scan at any previous STORE_NAME to avoid cross-assignment bleed.
    il = instrs(module_code)
    for i, ins in enumerate(il):
        if ins.opname in ('STORE_NAME', 'STORE_FAST'):
            for j in range(i - 1, max(-1, i - 10), -1):
                if il[j].opname in ('STORE_NAME', 'STORE_FAST') and j != i:
                    break  # hit another assignment — stop
                if il[j].opname == 'LOAD_CONST' and isinstance(il[j].argval, tuple):
                    tup = il[j].argval
                    if (len(tup) > 2
                            and all(isinstance(x, int) and 0 <= x <= 255 for x in tup)
                            and any(x > 127 for x in tup)):
                        arrays.append({
                            'name': ins.argval,
                            'data': tup,
                            'offset': il[j].offset,
                        })
                    break

    # Find XOR keys: integer constants 16–255 passed at a 2-arg CALL site
    # where one of the nearby loads is a known byte-array name.
    array_names = {a['name'] for a in arrays}
    for _, code in all_code_objects(module_code):
        code_il = instrs(code)
        for i, ins in enumerate(code_il):
            if ins.opname == 'CALL' and ins.argval == 2:
                window = code_il[max(0, i - 8): i]
                loaded_names = {w.argval for w in window
                                if w.opname in ('LOAD_GLOBAL', 'LOAD_NAME', 'LOAD_FAST')}
                loaded_names = {n.replace('NULL + ', '') for n in loaded_names}
                if loaded_names & array_names:
                    for w in reversed(window):
                        if (w.opname == 'LOAD_CONST'
                                and isinstance(w.argval, int)
                                and 16 <= w.argval <= 255):
                            keys_found.add(w.argval)

    return arrays, sorted(keys_found)


def find_store_names(module_code):
    """
    Map every STORE_NAME in the module-level code to its kind and value.
    Returns list of {name, kind, value, offset}.
    kind values: import | constant | string | function | lambda | class | call_result | unknown
    """
    results = []
    il = instrs(module_code)
    for i, ins in enumerate(il):
        if ins.opname == 'STORE_NAME':
            kind = 'unknown'
            value = None
            for j in range(i - 1, max(-1, i - 8), -1):
                prev = il[j]
                if prev.opname == 'LOAD_CONST':
                    if hasattr(prev.argval, 'co_code'):
                        kind = 'lambda' if prev.argval.co_name == '<lambda>' else 'function'
                    elif isinstance(prev.argval, (int, float)):
                        kind = 'constant'
                        value = prev.argval
                    elif isinstance(prev.argval, str):
                        kind = 'string'
                        value = prev.argval
                    break
                elif prev.opname == 'IMPORT_NAME':
                    kind = 'import'
                    value = prev.argval
                    break
                elif prev.opname in ('CALL', 'PRECALL'):
                    kind = 'call_result'
                    break
                elif prev.opname == 'LOAD_BUILD_CLASS':
                    kind = 'class'
                    break
            results.append({
                'name': ins.argval,
                'kind': kind,
                'value': value,
                'offset': ins.offset,
            })
    return results


def find_exec_calls(module_code):
    """
    Find exec() / eval() calls and decode the payload if it is a chr array.
    Returns list of {func, payload_decoded, payload_raw, source}.
    """
    results = []
    for name, code in all_code_objects(module_code):
        code_il = instrs(code)
        for i, ins in enumerate(code_il):
            if ins.opname == 'LOAD_GLOBAL' and ins.argval in ('exec', 'eval',
                                                               'NULL + exec', 'NULL + eval'):
                func = 'exec' if 'exec' in ins.argval else 'eval'
                for j in range(i + 1, min(i + 25, len(code_il))):
                    if code_il[j].opname == 'LOAD_CONST' and isinstance(code_il[j].argval, tuple):
                        tup = code_il[j].argval
                        if all(isinstance(x, int) and 0 <= x <= 127 for x in tup):
                            decoded = ''.join(chr(x) for x in tup)
                            if decoded.isprintable():
                                results.append({
                                    'func': func,
                                    'payload': decoded,
                                    'raw': tup,
                                    'source': name,
                                })
                        break
    return results


def find_functions_and_lambdas(module_code):
    """
    Return every code object that is not a genexpr, with metadata.
    """
    results = []
    for name, code in all_code_objects(module_code):
        if name == '<module>':
            continue
        if is_genexpr(code):
            continue
        results.append({
            'name': name,
            'is_lambda': name == '<lambda>',
            'args': list(code.co_varnames[:code.co_argcount]),
            'locals': list(code.co_varnames[code.co_argcount:]),
            'num_instructions': len(instrs(code)),
        })
    return results


def find_classes(module_code):
    """Return class names by locating LOAD_BUILD_CLASS + STORE_NAME pairs."""
    results = []
    il = instrs(module_code)
    for i, ins in enumerate(il):
        if ins.opname == 'LOAD_BUILD_CLASS':
            for j in range(i + 1, min(i + 10, len(il))):
                if il[j].opname == 'STORE_NAME':
                    results.append(il[j].argval)
                    break
    return results


def find_class_attributes(module_code):
    """
    For each class, find STORE_ATTR instructions in its __init__ block.
    The bytecode pattern for self.attr = value is:
        ... (compute value) ...
        LOAD_FAST 0 (self)   <- the object — skip this when reading backwards
        STORE_ATTR (attr)
    Returns dict: qualname -> list of (attr_name, value_description)
    """
    attrs = defaultdict(list)
    for name, code in all_code_objects(module_code):
        if name != '__init__':
            continue
        code_il = instrs(code)
        self_arg = code.co_varnames[0] if code.co_varnames else 'self'
        for i, ins in enumerate(code_il):
            if ins.opname == 'STORE_ATTR':
                attr = ins.argval
                desc = '?'
                for j in range(i - 1, max(-1, i - 12), -1):
                    prev = code_il[j]
                    # Skip the LOAD_FAST self that sits directly before STORE_ATTR
                    if prev.opname == 'LOAD_FAST' and prev.argval == self_arg:
                        continue
                    if prev.opname == 'LOAD_CONST':
                        desc = repr(prev.argval)
                        break
                    elif prev.opname in ('CALL', 'PRECALL'):
                        # Look back for the function name
                        for k in range(j - 1, max(-1, j - 8), -1):
                            if code_il[k].opname in ('LOAD_GLOBAL', 'LOAD_NAME'):
                                fn = code_il[k].argval.replace('NULL + ', '')
                                desc = f'{fn}(...)'
                                break
                        if desc == '?':
                            desc = 'call result'
                        break
                    elif prev.opname in ('LOAD_GLOBAL', 'LOAD_NAME'):
                        desc = prev.argval.replace('NULL + ', '')
                        break
                    elif prev.opname == 'SWAP':
                        continue  # 3.11 augmented assignment plumbing — skip
                owner = getattr(code, 'co_qualname', name)
                attrs[owner].append((attr, desc))
    return dict(attrs)


def find_dead_code(module_code, store_names):
    """
    Flag names that are stored (defined) but never loaded anywhere.
    Returns list of names.
    """
    used = set()
    for _, code in all_code_objects(module_code):
        for ins in dis.get_instructions(code):
            if ins.opname in ('LOAD_GLOBAL', 'LOAD_NAME', 'LOAD_FAST', 'LOAD_DEREF'):
                raw = ins.argval or ''
                used.add(raw)
                used.add(raw.replace('NULL + ', ''))

    dead = []
    for entry in store_names:
        if entry['kind'] in ('function', 'lambda', 'constant'):
            if entry['name'] not in used:
                dead.append(entry['name'])
    return dead


def count_genexprs(module_code):
    return sum(1 for _, c in all_code_objects(module_code) if is_genexpr(c))


# ══════════════════════════════════════════════════════════════════════════════
#  String classifier
# ══════════════════════════════════════════════════════════════════════════════

def classify(s):
    """Return list of alert tags for an interesting string."""
    tags = []
    if re.search(r'https?://', s, re.I):
        tags.append('URL')
    if re.search(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', s):
        tags.append('IP_ADDRESS')
    if re.search(r'(FLAG|CTF|flag|ctf)\{.*?\}', s):
        tags.append('FLAG')
    if re.search(r'\b[A-Z0-9]{4,}-[A-Z0-9]{4,}(-[A-Z0-9]{4,})+\b', s):
        tags.append('LICENSE_KEY')
    if re.search(r'(password|passwd|secret|token|api.?key|credential|debug|internal)', s, re.I):
        tags.append('CREDENTIAL_HINT')
    if re.search(r'(exec|eval|system|cmd|shell|subprocess|__import__)', s, re.I):
        tags.append('EXEC_HINT')
    return tags


# ══════════════════════════════════════════════════════════════════════════════
#  Report builder
# ══════════════════════════════════════════════════════════════════════════════

SEP  = '=' * 72
SEP2 = '-' * 72

def build_report(pyc_path):
    code = load_pyc(pyc_path)

    out = []
    def w(s=''):
        out.append(str(s))

    # ── Run all detectors ────────────────────────────────────────────────────
    imports      = find_imports(code)
    store_names  = find_store_names(code)
    constants    = [e for e in store_names if e['kind'] == 'constant']
    fn_entries   = [e for e in store_names if e['kind'] in ('function', 'lambda')]
    exec_calls   = find_exec_calls(code)
    functions    = find_functions_and_lambdas(code)
    classes      = find_classes(code)
    class_attrs  = find_class_attributes(code)
    dead         = find_dead_code(code, store_names)
    xor_arrays, xor_keys = find_xor_data(code)
    num_genexprs = count_genexprs(code)

    # Collect all chr strings from all code objects, deduplicated
    seen_strings = set()
    all_strings  = []
    for _, c in all_code_objects(code):
        for s in find_chr_strings(c):
            if s['decoded'] not in seen_strings:
                seen_strings.add(s['decoded'])
                all_strings.append(s)

    # Try XOR decode for each array
    xor_decoded = {}
    for arr in xor_arrays:
        for key in xor_keys:
            try:
                decoded = ''.join(chr(b ^ key) for b in arr['data'])
                if decoded.isprintable() and len(decoded) > 1:
                    xor_decoded[arr['name']] = (key, decoded)
                    break
            except Exception:
                pass

    # Collect alerts
    alerts = []
    for s in all_strings:
        for tag in classify(s['decoded']):
            alerts.append((tag, s['decoded']))
    for name, (key, decoded) in xor_decoded.items():
        for tag in classify(decoded):
            alerts.append((f'XOR_{tag}', decoded))
    for ec in exec_calls:
        alerts.append(('EXEC_PAYLOAD', ec['payload']))

    # ── Header ───────────────────────────────────────────────────────────────
    w(SEP)
    w('  BYTECODE ANALYSIS REPORT')
    w(SEP)
    w(f'  File      : {os.path.abspath(pyc_path)}')
    w(f'  Generated : {datetime.now().strftime("%Y-%m-%d  %H:%M:%S")}')
    w(SEP)

    # ── Imports ──────────────────────────────────────────────────────────────
    w()
    w('  [ IMPORTS ]')
    w(SEP2)
    if imports:
        for mod, alias in imports:
            w(f'  import {mod:<20}  stored as  {alias}')
    else:
        w('  (none found)')

    # ── Constants ────────────────────────────────────────────────────────────
    w()
    w('  [ CONSTANTS ]')
    w(SEP2)
    if constants:
        for c in constants:
            note = ''
            if isinstance(c['value'], int):
                if c['value'] == 57005:
                    note = '  <- 0xDEAD  dead-code marker'
                elif c['value'] == 12648430:
                    note = '  <- 0xC0FFEE  dead-code marker'
                else:
                    note = f'  (0x{c["value"]:X})'
            w(f'  {c["name"]:<24}= {c["value"]}{note}')
    else:
        w('  (none found)')

    # ── Decoded strings ──────────────────────────────────────────────────────
    w()
    w(f'  [ DECODED STRINGS ]  ({len(all_strings)} found, {num_genexprs} chr-loop blocks)')
    w(SEP2)
    if all_strings:
        for s in all_strings:
            tags = classify(s['decoded'])
            tag_str = '  <-  ' + '  '.join(f'[{t}]' for t in tags) if tags else ''
            w(f'  "{s["decoded"]}"{tag_str}')
    else:
        w('  (none found)')

    # ── XOR-encoded data ─────────────────────────────────────────────────────
    w()
    w(f'  [ XOR-ENCODED DATA ]  ({len(xor_arrays)} byte arrays, keys: {[hex(k) for k in xor_keys]})')
    w(SEP2)
    if xor_arrays:
        for arr in xor_arrays:
            preview = str(arr['data'][:6])[:-1] + ', ...'
            w(f'  {arr["name"]:<24}{len(arr["data"])} bytes   {preview}')
            if arr['name'] in xor_decoded:
                key, decoded = xor_decoded[arr['name']]
                tags = classify(decoded)
                tag_str = '  <-  ' + '  '.join(f'[{t}]' for t in tags) if tags else ''
                w(f'    decoded (key=0x{key:02X}): "{decoded}"{tag_str}')
            else:
                w(f'    (could not auto-decode — try keys manually)')
    else:
        w('  (none found)')

    # ── exec() / eval() ──────────────────────────────────────────────────────
    w()
    w(f'  [ EXEC / EVAL CALLS ]  ({len(exec_calls)} found)')
    w(SEP2)
    if exec_calls:
        for ec in exec_calls:
            w(f'  {ec["func"]}()  in  {ec["source"]}')
            w(f'    payload: "{ec["payload"]}"')
    else:
        w('  (none found)')

    # ── Functions ────────────────────────────────────────────────────────────
    real_fns   = [f for f in functions if not f['is_lambda']]
    lambdas    = [f for f in functions if f['is_lambda']]
    dead_names = set(dead)

    w()
    w(f'  [ FUNCTIONS ]  ({len(real_fns)} defs, {len(lambdas)} lambdas)')
    w(SEP2)
    for f in real_fns:
        args = ', '.join(f['args']) if f['args'] else ''
        flag = '  [DEAD?]' if f['name'] in dead_names else ''
        w(f'  def {f["name"]}({args}){flag}')
    if lambdas:
        w()
        # Match lambdas to their STORE_NAME
        lambda_stores = [e for e in fn_entries if e['kind'] == 'lambda']
        for idx, lm in enumerate(lambdas):
            stored_as = lambda_stores[idx]['name'] if idx < len(lambda_stores) else '(unnamed)'
            args = ', '.join(lm['args']) if lm['args'] else ''
            flag = '  [DEAD?]' if stored_as in dead_names else ''
            w(f'  lambda  stored as {stored_as}({args}){flag}')

    # ── Classes ──────────────────────────────────────────────────────────────
    w()
    w(f'  [ CLASSES ]  ({len(classes)} found)')
    w(SEP2)
    if classes:
        for cls in classes:
            w(f'  class {cls}')
            # Find matching __init__ attrs
            for qualname, attr_list in class_attrs.items():
                if cls in qualname:
                    for attr, desc in attr_list:
                        w(f'    .{attr:<8}  {desc}')
    else:
        w('  (none found)')

    # ── Dead code ────────────────────────────────────────────────────────────
    w()
    w(f'  [ DEAD CODE SUSPECTS ]  ({len(dead)} found)')
    w(SEP2)
    if dead:
        for name in dead:
            kind = next((e['kind'] for e in store_names if e['name'] == name), '?')
            w(f'  {name:<30}  ({kind}) — defined, no call site found')
    else:
        w('  (none found)')

    # ── Alerts ───────────────────────────────────────────────────────────────
    w()
    w(f'  [ ALERTS ]  ({len(alerts)} found)')
    w(SEP2)
    if alerts:
        seen_alerts = set()
        for tag, value in alerts:
            key = (tag, value)
            if key not in seen_alerts:
                seen_alerts.add(key)
                w(f'  [{tag}]  {value}')
    else:
        w('  Nothing flagged.')

    # ── Auto notes ───────────────────────────────────────────────────────────
    w()
    w('  [ AUTO NOTES ]')
    w(SEP2)

    notes = []

    if num_genexprs > 5:
        notes.append(f'{num_genexprs} chr-loop genexpr blocks found — the file uses '
                     f'chr() string encoding throughout. All {len(all_strings)} strings above '
                     f'were encoded this way.')

    if xor_arrays:
        notes.append(f'{len(xor_arrays)} XOR-encoded byte array(s) found. '
                     f'Key(s) detected: {[hex(k) for k in xor_keys]}. '
                     f'Each array is decoded by XOR-ing every byte with the key.')

    dead_markers = [c for c in constants if isinstance(c["value"], int)
                    and c["value"] in (57005, 12648430)]
    if dead_markers:
        names = ', '.join(c['name'] for c in dead_markers)
        notes.append(f'Dead-code marker constants detected ({names}). '
                     f'Functions that use these values are likely junk code designed '
                     f'to slow down analysis. Ignore them after confirming they are never called.')

    if dead:
        notes.append(f'{len(dead)} name(s) are defined but never called anywhere in the file — '
                     f'likely decoy/junk code: {", ".join(dead[:8])}{"..." if len(dead) > 8 else ""}')

    if exec_calls:
        payloads = [ec["payload"] for ec in exec_calls]
        notes.append(f'exec()/eval() detected — always inspect the payload before running. '
                     f'Decoded: {payloads}')

    url_alerts = [v for t, v in alerts if t == 'URL']
    if url_alerts:
        notes.append(f'URL(s) found in strings — may indicate network callbacks, '
                     f'C2 communication, or license validation: {url_alerts}')

    flag_alerts = [v for t, v in alerts if t == 'FLAG']
    if flag_alerts:
        notes.append(f'CTF-style flag pattern detected: {flag_alerts}')

    cred_alerts = [v for t, v in alerts if 'CREDENTIAL' in t]
    if cred_alerts:
        notes.append(f'Credential/key-like strings detected — treat as sensitive: {cred_alerts}')

    opaque = [f['name'] for f in functions
              if any(x in f['name'].upper() for x in ('OPT', 'OPF'))
              and not f['is_lambda']]
    if opaque:
        notes.append(f'Possible opaque predicates (always-true/always-false functions used to '
                     f'hide dead branches): {opaque}. Verify by checking if their return value '
                     f'is ever False/True in practice.')

    if class_attrs:
        notes.append(f'Class attribute names ({list(class_attrs.keys())}) use obfuscated '
                     f'single-character names. Cross-reference with STORE_ATTR in __init__ '
                     f'to build a rename map.')

    if not notes:
        notes.append('No automatic observations. File may be lightly obfuscated '
                     'or the patterns used are non-standard.')

    for i, note in enumerate(notes, 1):
        # Word-wrap at ~68 chars
        words = note.split()
        line = f'  {i}. '
        for word in words:
            if len(line) + len(word) + 1 > 70:
                w(line)
                line = '     ' + word + ' '
            else:
                line += word + ' '
        if line.strip():
            w(line.rstrip())
        w()

    # ── Footer ───────────────────────────────────────────────────────────────
    w(SEP)
    w(f'  END OF REPORT')
    w(f'  {len(all_strings)} strings decoded   '
      f'{len(alerts)} alerts   '
      f'{len(dead)} dead-code suspects   '
      f'{len(functions)} functions')
    w(SEP)

    return '\n'.join(out)


# ══════════════════════════════════════════════════════════════════════════════
#  Structured analysis (separates detection from formatting)
# ══════════════════════════════════════════════════════════════════════════════

def analyze(pyc_path):
    """Run all detectors and return a results dict."""
    code = load_pyc(pyc_path)

    imports     = find_imports(code)
    store_names = find_store_names(code)
    constants   = [e for e in store_names if e['kind'] == 'constant']
    fn_entries  = [e for e in store_names if e['kind'] in ('function', 'lambda')]
    exec_calls  = find_exec_calls(code)
    functions   = find_functions_and_lambdas(code)
    classes     = find_classes(code)
    class_attrs = find_class_attributes(code)
    dead        = find_dead_code(code, store_names)
    xor_arrays, xor_keys = find_xor_data(code)
    num_genexprs = count_genexprs(code)

    seen, all_strings = set(), []
    for _, c in all_code_objects(code):
        for s in find_chr_strings(c):
            if s['decoded'] not in seen:
                seen.add(s['decoded'])
                all_strings.append(s)

    xor_decoded = {}
    for arr in xor_arrays:
        for key in xor_keys:
            try:
                dec = ''.join(chr(b ^ key) for b in arr['data'])
                if dec.isprintable() and len(dec) > 1:
                    xor_decoded[arr['name']] = (key, dec)
                    break
            except Exception:
                pass

    alerts = []
    for s in all_strings:
        for tag in classify(s['decoded']):
            alerts.append((tag, s['decoded']))
    for name, (key, dec) in xor_decoded.items():
        for tag in classify(dec):
            alerts.append((f'XOR_{tag}', dec))
    for ec in exec_calls:
        alerts.append(('EXEC_PAYLOAD', ec['payload']))

    return {
        'path':        pyc_path,
        'imports':     imports,
        'store_names': store_names,
        'constants':   constants,
        'fn_entries':  fn_entries,
        'exec_calls':  exec_calls,
        'functions':   functions,
        'classes':     classes,
        'class_attrs': class_attrs,
        'dead':        dead,
        'xor_arrays':  xor_arrays,
        'xor_keys':    xor_keys,
        'xor_decoded': xor_decoded,
        'strings':     all_strings,
        'alerts':      alerts,
        'num_genexprs': num_genexprs,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  Section formatters
# ══════════════════════════════════════════════════════════════════════════════

def fmt_strings(r):
    out = [SEP, f'  DECODED STRINGS  ({len(r["strings"])} found)', SEP2]
    for s in r['strings']:
        tags = classify(s['decoded'])
        tag_str = '  <-  ' + '  '.join(f'[{t}]' for t in tags) if tags else ''
        out.append(f'  "{s["decoded"]}"{tag_str}')
    if r['xor_arrays']:
        out += ['', '  XOR-encoded strings:']
        for arr in r['xor_arrays']:
            if arr['name'] in r['xor_decoded']:
                key, dec = r['xor_decoded'][arr['name']]
                out.append(f'  "{dec}"  (XOR key 0x{key:02X}, stored as {arr["name"]})')
            else:
                out.append(f'  {arr["name"]}  ({len(arr["data"])} bytes, could not auto-decode)')
    return '\n'.join(out)


def fmt_alerts(r):
    out = [SEP, f'  ALERTS  ({len(r["alerts"])} found)', SEP2]
    seen = set()
    for tag, val in r['alerts']:
        k = (tag, val)
        if k not in seen:
            seen.add(k)
            out.append(f'  [{tag}]  {val}')
    if not r['alerts']:
        out.append('  Nothing flagged.')
    return '\n'.join(out)


def fmt_functions(r):
    real = [f for f in r['functions'] if not f['is_lambda']]
    lams = [f for f in r['functions'] if f['is_lambda']]
    dead = set(r['dead'])
    out  = [SEP, f'  FUNCTIONS  ({len(real)} defs, {len(lams)} lambdas)', SEP2]
    for f in real:
        args = ', '.join(f['args'])
        flag = '  [DEAD?]' if f['name'] in dead else ''
        out.append(f'  def {f["name"]}({args}){flag}')
    if lams:
        out.append('')
        for idx, lm in enumerate(lams):
            stored = r['fn_entries'][idx]['name'] if idx < len(r['fn_entries']) else '(unnamed)'
            args   = ', '.join(lm['args'])
            flag   = '  [DEAD?]' if stored in dead else ''
            out.append(f'  lambda  {stored}({args}){flag}')
    return '\n'.join(out)


def fmt_classes(r):
    out = [SEP, f'  CLASSES  ({len(r["classes"])} found)', SEP2]
    for cls in r['classes']:
        out.append(f'  class {cls}')
        for qn, attrs in r['class_attrs'].items():
            if cls in qn:
                for attr, desc in attrs:
                    out.append(f'    .{attr:<8}  {desc}')
    return '\n'.join(out)


def fmt_dead(r):
    out = [SEP, f'  DEAD CODE SUSPECTS  ({len(r["dead"])} found)', SEP2]
    for name in r['dead']:
        kind = next((e['kind'] for e in r['store_names'] if e['name'] == name), '?')
        out.append(f'  {name:<30}  ({kind}) -- defined, no call site found')
    if not r['dead']:
        out.append('  None found.')
    return '\n'.join(out)


def fmt_summary(r):
    alert_tags = list(dict.fromkeys(t for t, _ in r['alerts']))
    out = [
        SEP,
        f'  SUMMARY  --  {Path(r["path"]).name}',
        SEP2,
        f'  Strings decoded   : {len(r["strings"])} chr-encoded + {len(r["xor_decoded"])} XOR',
        f'  Alerts            : {len(r["alerts"])}  {alert_tags}',
        f'  Functions / lambda: {len([f for f in r["functions"] if not f["is_lambda"]])} / {len([f for f in r["functions"] if f["is_lambda"]])}',
        f'  Classes           : {len(r["classes"])}',
        f'  Dead code suspects: {len(r["dead"])}',
        f'  exec() calls      : {len(r["exec_calls"])}',
        f'  Imports           : {len(r["imports"])}',
        SEP,
    ]
    return '\n'.join(out)


# ══════════════════════════════════════════════════════════════════════════════
#  Interactive UI
# ══════════════════════════════════════════════════════════════════════════════

BANNER = r"""
  ________  ___    ___ ________  ________  ________  ________
 |\   __  \|\  \  /  /|\   ____\|\   ____\|\   __  \|\   ___  \
 \ \  \|\  \ \  \/  / | \  \___|\ \  \___|\ \  \|\  \ \  \\ \  \
  \ \   ____\ \    / / \ \_____  \ \  \    \ \   __  \ \  \\ \  \
   \ \  \___|/     \/   \|____|\  \ \  \____\ \  \ \  \ \  \\ \  \
    \ \__\  /  /\   \     ____\_\  \ \_______\ \__\ \__\ \__\\ \__\
     \|__| /__/ /\ __\   |\_________\|_______|\|__|\|__|\|__| \|__|
           |__|/ \|__|   \|_________|
"""

WELCOME = """\
  Obfuscated Python Bytecode Analyzer
  For use with the guide at github.com/Crunchyrocks1/obfuscation-analysis-guide
  Level 9 tool -- automated string extraction, dead code detection, and more.

  WHAT THIS TOOL DOES
  -------------------
  Give it a .pyc file and it will automatically find:
    - Every encoded string (chr arrays, XOR data)
    - Imports, constants, functions, classes and their attributes
    - Dead / junk code that is defined but never called
    - exec() / eval() calls with the payload decoded
    - URLs, credentials, license keys, CTF flags

  HOW TO GET A .pyc FILE
  ----------------------
  1. Run pyinstxtractor-ng on the EXE  (see Level 5 of the guide)
  2. Open the  <name>_extracted  folder that it creates
  3. Find the .pyc file with your script name  (e.g. game_sim.pyc)
  4. Paste the full path below

  EXAMPLE
  -------
  C:\\Users\\you\\Desktop\\rvrse\\GameSim.exe_extracted\\game_sim.pyc
"""

MENU = """\

  What would you like to do?

  [1]  View full report
  [2]  Strings only
  [3]  Alerts only
  [4]  Functions and lambdas
  [5]  Classes and attributes
  [6]  Dead code suspects
  [7]  Save report to file
  [8]  Analyze a different file
  [Q]  Quit
"""


def clrscr():
    os.system('cls' if os.name == 'nt' else 'clear')


def pause():
    input('\n  Press Enter to continue...')


def show_paged(text):
    """Print text, pausing every N lines so it doesn't scroll off screen."""
    lines = text.splitlines()
    page  = 45
    for i, line in enumerate(lines):
        print(line)
        if (i + 1) % page == 0 and i + 1 < len(lines):
            inp = input('  -- more -- (Enter to continue, Q to stop) ').strip().lower()
            if inp == 'q':
                break


def ask_path():
    clrscr()
    print(BANNER)
    print(WELCOME)
    print(SEP)
    while True:
        raw = input('\n  Enter path to .pyc file (or Q to quit):\n  > ').strip()
        if raw.lower() == 'q':
            return None
        path = raw.strip('"').strip("'")
        if not path:
            continue
        if not os.path.exists(path):
            print(f'\n  File not found: {path}')
            print('  Check the path and try again.')
            continue
        if not path.lower().endswith('.pyc'):
            print('\n  Warning: file does not end in .pyc -- trying anyway.')
        return path


def run_interactive(pyc_path):
    """Analyze the file and show the interactive menu."""
    clrscr()
    print(f'\n  Analyzing: {Path(pyc_path).name}')
    print('  Please wait...\n')

    try:
        results = analyze(pyc_path)
    except Exception as e:
        print(f'\n  Error: {e}')
        print('  The file may be corrupt, the wrong version, or not a .pyc file.')
        pause()
        return

    clrscr()
    print(fmt_summary(results))

    # Show alerts immediately if any found
    if results['alerts']:
        print()
        print(fmt_alerts(results))
        print()

    while True:
        print(MENU)
        choice = input('  > ').strip().lower()

        if choice == '1':
            clrscr()
            show_paged(build_report(results['path']))
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '2':
            clrscr()
            show_paged(fmt_strings(results))
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '3':
            clrscr()
            print(fmt_alerts(results))
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '4':
            clrscr()
            print(fmt_functions(results))
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '5':
            clrscr()
            print(fmt_classes(results))
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '6':
            clrscr()
            print(fmt_dead(results))
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '7':
            stem     = Path(pyc_path).stem
            default  = str(Path(pyc_path).parent / f'{stem}_report.txt')
            print(f'\n  Save to [{default}]  (Enter to confirm, or type a new path):')
            custom = input('  > ').strip().strip('"').strip("'")
            out_path = custom if custom else default
            try:
                report = build_report(pyc_path)
                with open(out_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                print(f'\n  Saved -> {out_path}')
            except Exception as e:
                print(f'\n  Could not save: {e}')
            pause()
            clrscr()
            print(fmt_summary(results))

        elif choice == '8':
            return 'new'

        elif choice in ('q', 'quit', 'exit'):
            return 'quit'

        else:
            print('  Unrecognised option.')


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════

def main():
    args = sys.argv[1:]

    # Non-interactive mode: path supplied on command line
    if args and args[0] not in ('-h', '--help'):
        pyc_path = args[0]
        if not os.path.exists(pyc_path):
            print(f'Error: file not found: {pyc_path}')
            sys.exit(1)
        quiet    = '--quiet' in args
        out_path = (args[args.index('--out') + 1] if '--out' in args
                    else str(Path(pyc_path).parent / f'{Path(pyc_path).stem}_report.txt'))
        print(f'Analyzing {pyc_path} ...')
        report = build_report(pyc_path)
        if not quiet:
            print(report)
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f'\nReport saved -> {out_path}')
        return

    # Interactive mode
    while True:
        path = ask_path()
        if path is None:
            clrscr()
            print('\n  Goodbye.\n')
            break
        result = run_interactive(path)
        if result == 'quit':
            clrscr()
            print('\n  Goodbye.\n')
            break
        # 'new' loops back to ask_path


if __name__ == '__main__':
    main()
