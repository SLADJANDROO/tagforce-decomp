"""Find every decompiled function (a "swap") in a Tag Force Recomp source tree.

A swap is a hand-written C++ function that replaces one generated game function. The project registers each one with
`SwapReg reg_X({"module.Name", MODULE, <offset>, ...})`, sometimes through a macro. This script reads the decomp/ folder
as text (no compiler needed) and works out, for every swap, its module and its offset inside that module.

Usage:  python scan_swaps.py <source tree> [out.json]
"""
import json
import os
import re
import sys

NUM = re.compile(r'^(0x[0-9a-fA-F]+|\d+)[uUlL]*$')


def strip_comments(text):
    text = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), text, flags=re.S)
    return re.sub(r'//[^\n]*', '', text)


def split_args(s):
    """Split a C argument list on top-level commas."""
    out, depth, cur, q = [], 0, [], None
    for ch in s:
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in '"\'':
            q = ch
        elif ch in '([{<':
            depth += 1
        elif ch in ')]}>':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if ''.join(cur).strip():
        out.append(''.join(cur).strip())
    return out


def balanced(text, start):
    """text[start] is '(' : return the inside and the index after the closing ')'."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
    return None, len(text)


class Evaluator:
    """Evaluates the small expressions used for offsets: 0x1234, off(0x08f0...), offsetOf(X), fn::Name, k + 4."""

    def __init__(self):
        self.consts = {}   # name -> expression text (per file scope is approximated globally per module folder)
        self.bases = {}    # name of a base constant -> value
        self.scoped = {}   # 'namespace::name' -> expression text (when the same name exists in two namespaces)

    def learn(self, text):
        spans = namespaces(text)

        def ns_at(pos):
            inner = [(a, n) for a, b, n in spans if a <= pos < b]
            return max(inner)[1] if inner else ''

        def add(name, expr, pos, keep_first=False):
            ns = ns_at(pos)
            if keep_first and name in self.consts:
                return
            self.consts[name] = expr
            self.scoped['%s::%s' % (ns, name) if ns else name] = expr

        for m in re.finditer(r'constexpr\s+(?:static\s+)?(?:uint32_t|int|unsigned|u32|std::uint32_t|auto)\s+(\w+)\s*=\s*([^;]+);', text):
            # "constexpr uint32_t A = 1, B = 2;" declares several names
            parts = split_args(m.group(1) + ' = ' + m.group(2))
            for part in parts:
                if '=' in part:
                    n, e = part.split('=', 1)
                    add(n.strip(), e.strip(), m.start())
        for m in re.finditer(r'(?:static\s+)?const\s+(?:uint32_t|int|unsigned)\s+(\w+)\s*=\s*([^;]+);', text):
            add(m.group(1), m.group(2).strip(), m.start(), keep_first=True)
        # offset helpers: constexpr uint32_t off(uint32_t address) { return address - kBootBase; }
        self.helpers = getattr(self, 'helpers', {})
        for m in re.finditer(r'constexpr\s+uint32_t\s+(\w+)\s*\(\s*uint32_t\s+(\w+)\s*\)\s*\{\s*return\s+\2\s*-\s*([\w:]+)\s*;\s*\}', text):
            self.helpers[m.group(1)] = m.group(3)

    def value(self, expr, depth=0):
        expr = expr.strip()
        if depth > 20:
            raise ValueError(expr)
        while expr.startswith('(') and expr.endswith(')'):
            inner, end = balanced(expr, 0)
            if end != len(expr):
                break
            expr = inner.strip()
        expr = re.sub(r'^\(\s*uint32_t\s*\)', '', expr).strip()
        m = NUM.match(expr)
        if m:
            return int(m.group(1), 0)
        m = re.match(r'^([\w:]+)\s*\((.*)\)$', expr, re.S)
        if m and m.group(1).split('::')[-1] in getattr(self, 'helpers', {}):
            base = self.helpers[m.group(1).split('::')[-1]]
            return self.value(m.group(2), depth + 1) - self.value(base, depth + 1)
        for op in ('+', '-'):
            parts = split_top(expr, op)
            if len(parts) > 1:
                v = self.value(parts[0], depth + 1)
                for p in parts[1:]:
                    v = v + self.value(p, depth + 1) if op == '+' else v - self.value(p, depth + 1)
                return v
        if '::' in expr:
            q = '::'.join(expr.split('::')[-2:])
            if q in self.scoped:
                return self.value(self.scoped[q], depth + 1)
        name = expr.split('::')[-1]
        if name in self.consts:
            return self.value(self.consts[name], depth + 1)
        raise ValueError(expr)


def namespaces(text):
    """(start, end, name) of every 'namespace X {' block, found by brace counting."""
    out = []
    for m in re.finditer(r'namespace\s+([\w:]+)\s*\{', text):
        depth, i = 0, m.end() - 1
        for i in range(m.end() - 1, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    break
        out.append((m.start(), i, m.group(1).split('::')[-1]))
    return out


def split_top(expr, op):
    out, depth, cur = [], 0, []
    for i, ch in enumerate(expr):
        if ch in '([':
            depth += 1
        elif ch in ')]':
            depth -= 1
        if ch == op and depth == 0 and i > 0:
            out.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append(''.join(cur))
    return out


def read_folder(folder):
    files = {}
    for root, _, names in os.walk(folder):
        for n in names:
            if n.endswith(('.cpp', '.h', '.inc', '.hpp')):
                p = os.path.join(root, n)
                with open(p, encoding='utf-8', errors='replace') as f:
                    files[p] = strip_comments(f.read())
    return files


def scan(tree):
    decomp = os.path.join(tree, 'decomp')
    common = read_folder(os.path.join(decomp, 'common'))
    swaps, problems = [], []
    for sub in sorted(os.listdir(decomp)):
        folder = os.path.join(decomp, sub)
        if not os.path.isdir(folder) or sub == 'common':
            continue
        files = read_folder(folder)
        ev = Evaluator()
        for t in list(common.values()) + list(files.values()):
            ev.learn(t)
        folder_module = None
        for t in files.values():
            m = re.search(r'#define\s+MODULE\s+"([^"]+)"', t)
            if m:
                folder_module = m.group(1)
                break
        for path, text in sorted(files.items()):
            module_macro = folder_module
            m = re.search(r'#define\s+MODULE\s+"([^"]+)"', text)
            if m:
                module_macro = m.group(1)
            m = re.search(r'constexpr\s+const\s+char\s*\*\s*MODULE\s*=\s*"([^"]+)"', text)
            if m:
                module_macro = m.group(1)
            joined = re.sub(r'\\\n', ' ', text)
            # Function-like macros are expanded the way the compiler does it, as deep as they nest (a macro whose body
            # calls another macro that holds the SwapReg). The #define lines are taken out of the text first.
            macros = {}
            for mm in re.finditer(r'^[ \t]*#[ \t]*define[ \t]+(\w+)\(([^)]*)\)([^\n]*)', joined, re.M):
                macros[mm.group(1)] = ([p.strip() for p in mm.group(2).split(',') if p.strip()], mm.group(3))
            for mm in re.finditer(r'^[ \t]*#[ \t]*undef[ \t]+(\w+)', joined, re.M):
                pass   # later redefinitions simply win; good enough for registration macros
            body = re.sub(r'^[ \t]*#[^\n]*', '', joined, flags=re.M)
            expanded = expand_macros(body, macros)
            # registrations, written out directly or produced by the macros
            for mm in re.finditer(r'SwapReg\s+\w+\s*\(\s*\{', expanded):
                args, _ = balanced(expanded, mm.end() - 2)
                if args is None:
                    continue
                a = split_args(args.strip()[1:-1])
                if len(a) < 3 or '##' in args or '#' in a[0]:
                    continue
                a[0] = re.sub(r'"\s*"', '', a[0])
                add(swaps, problems, ev, a, module_macro, path, tree)
    return swaps, problems


def macro_args(s):
    """Split macro call arguments the way the C preprocessor does: only parentheses (and strings) group commas."""
    out, depth, cur, q = [], 0, [], None
    for ch in s:
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in '"\'':
            q = ch
        elif ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    out.append(''.join(cur).strip())
    return out


def expand_macros(text, macros, depth=0):
    """Replace every call of a function-like macro by its body, with # (make text) and ## (glue) handled, repeatedly."""
    if not macros or depth > 8:
        return text
    pat = re.compile(r'(?<![\w#])(' + '|'.join(sorted(map(re.escape, macros), key=len, reverse=True)) + r')\s*\(')
    out, pos, changed = [], 0, False
    while True:
        mm = pat.search(text, pos)
        if not mm:
            break
        inside, end = balanced(text, mm.end() - 1)
        if inside is None:
            break
        params, body = macros[mm.group(1)]
        actual = dict(zip(params, macro_args(inside)))
        s = re.sub(r'(?<!#)#\s*(\w+)', lambda x: '"%s"' % actual[x.group(1)] if x.group(1) in actual else x.group(0), body)
        s = re.sub(r'\b(\w+)\b', lambda x: actual.get(x.group(1), x.group(1)), s)
        s = re.sub(r'\s*##\s*', '', s)
        out.append(text[pos:mm.start()])
        out.append(s)
        pos, changed = end, True
    out.append(text[pos:])
    text = ''.join(out)
    return expand_macros(text, macros, depth + 1) if changed else text


def add(swaps, problems, ev, a, module_macro, path, tree):
    name = a[0].strip().strip('"')
    mod = a[1].strip()
    mod = module_macro if mod == 'MODULE' else mod.strip('"')
    try:
        offset = ev.value(a[2])
    except ValueError as e:
        problems.append({'file': os.path.relpath(path, tree), 'name': name, 'offset_expr': a[2]})
        return
    swaps.append({'name': name, 'module': mod, 'offset': offset, 'file': os.path.relpath(path, tree).replace('\\', '/')})


if __name__ == '__main__':
    swaps, problems = scan(sys.argv[1])
    seen = {}
    for s in swaps:
        seen[(s['module'], s['offset'])] = s
    swaps = sorted(seen.values(), key=lambda s: (s['module'], s['offset']))
    by = {}
    for s in swaps:
        by[s['module']] = by.get(s['module'], 0) + 1
    for k, v in sorted(by.items()):
        print('%-28s %d' % (k, v), file=sys.stderr)
    print('total %d swaps, %d could not be read' % (len(swaps), len(problems)), file=sys.stderr)
    for p in problems[:20]:
        print('  ?', p, file=sys.stderr)
    out = {'swaps': swaps, 'unreadable': problems}
    if len(sys.argv) > 2:
        with open(sys.argv[2], 'w') as f:
            json.dump(out, f, indent=1)
