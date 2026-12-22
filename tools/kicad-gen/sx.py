"""Minimal lossless-ish KiCad s-expression reader/writer (keeps quoting)."""
import re

class Q(str):
    """A quoted string token."""

TOK = re.compile(r'"((?:[^"\\]|\\.)*)"|(\()|(\))|([^\s()"]+)')

ESC = re.compile(r'\\(.)', re.S)

def loads(s):
    stack = [[]]
    for m in TOK.finditer(s):
        q, o, c, a = m.groups()
        if o:
            stack.append([])
        elif c:
            x = stack.pop()
            stack[-1].append(x)
        elif q is not None:
            stack[-1].append(Q(ESC.sub(lambda e: {'n': '\n', 't': '\t', 'r': '\r'}.get(e[1], e[1]), q)))
        else:
            stack[-1].append(a)
    return stack[0]

def _atom(x):
    if isinstance(x, Q):
        return '"' + x.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\t', '\\t').replace('\r', '\\r') + '"'
    return str(x)

def dumps(node, indent=0):
    if not isinstance(node, list):
        return _atom(node)
    simple = all(not isinstance(c, list) for c in node)
    if simple:
        return '(' + ' '.join(_atom(c) for c in node) + ')'
    pad = '\t' * (indent + 1)
    head = []
    rest = []
    for c in node:
        if isinstance(c, list) or rest:
            rest.append(c)
        else:
            head.append(c)
    out = '(' + ' '.join(_atom(c) for c in head)
    for c in rest:
        out += '\n' + pad + dumps(c, indent + 1)
    return out + '\n' + '\t' * indent + ')'

def kids(node, tag):
    return [c for c in node if isinstance(c, list) and c and c[0] == tag]

def kid(node, tag):
    k = kids(node, tag)
    return k[0] if k else None

def walk(node, tag):
    if isinstance(node, list):
        if node and node[0] == tag:
            yield node
        for c in node:
            yield from walk(c, tag)
