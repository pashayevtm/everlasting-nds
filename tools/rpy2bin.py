#!/usr/bin/env python3
"""Компилятор подмножества Ren'Py -> байткод ESN1 для движка NDS.
Использование: rpy2bin.py out.bin in1.rpy [in2.rpy ...]
Поддержано: define/Character (отображаемые имена), default/$ x = n / True / False / += -=, label, jump, call/return,
строковые переменные ($ x = "текст", [x] в репликах и вариантах), scene, show (все атрибуты образа), hide, play/stop music, menu, if/elif/else с and/or/not, сравнениями и булевыми переменными.
Варианты меню с условием ("текст" if cond:) скрываются во время игры. Остальное (python-блоки, screen, transform, with, звуки...) пропускается; сводка выводится в конце."""
import re, sys, struct
OP = dict(END=0, SAY=1, BG=2, SHOW=3, HIDE=4, MUSIC=5, JUMP=6, MENU=7, SET=8, ADD=9, JF=10, CALL=11, RET=12, SETS=13)
CMP = {'==': 0, '!=': 1, '>': 2, '<': 3, '>=': 4, '<=': 5}
INV = {'==': '!=', '!=': '==', '>': '<=', '<': '>=', '>=': '<', '<=': '>'}
FLIP = {'==': '==', '!=': '!=', '>': '<', '<': '>', '>=': '<=', '<=': '>='}
NONE = 0xFFFF
STR = r'"((?:[^"\\]|\\.)*)"'
stats = {}
names = {}          # id персонажа -> отображаемое имя (None = без имени)
def note(k): stats[k] = stats.get(k, 0) + 1

def unq(s):
    s = re.sub(r'\{[^}]*\}', '', s)
    return s.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')

def load(paths):
    L = []
    for p in paths:
        for n, raw in enumerate(open(p, encoding='utf-8-sig'), 1):
            raw = raw.rstrip('\n').replace('\t', '    ')
            t = raw.strip()
            if not t or t.startswith('#'): continue
            L.append((len(raw) - len(raw.lstrip()), t, f'{p}:{n}'))
    return L

def scan_defines(L):
    for _, t, _ in L:
        m = re.match(r'(?:define|\$)\s+(\w+)\s*=\s*Character\(\s*(?:u?"((?:[^"\\]|\\.)*)"|u?\'([^\']*)\'|None)', t)
        if m: names[m.group(1)] = None if (m.group(2) is None and m.group(3) is None) else unq(m.group(2) or m.group(3))

# ---------- разбор выражений условий ----------
TOK = re.compile(r'\s*(\(|\)|==|!=|>=|<=|>|<|-?\d+|[A-Za-z_][\w.]*)')
class Bad(Exception): pass
def tokenize(s):
    pos, out = 0, []
    s = s.strip()
    while pos < len(s):
        m = TOK.match(s, pos)
        if not m: raise Bad(s)
        out.append(m.group(1)); pos = m.end()
        while pos < len(s) and s[pos].isspace(): pos += 1
    return out
def parse_expr(s):
    toks = tokenize(s); i = [0]
    def peek(): return toks[i[0]] if i[0] < len(toks) else None
    def eat(): i[0] += 1; return toks[i[0] - 1]
    def p_or():
        a = p_and()
        while peek() == 'or': eat(); a = ('or', a, p_and())
        return a
    def p_and():
        a = p_not()
        while peek() == 'and': eat(); a = ('and', a, p_not())
        return a
    def p_not():
        if peek() == 'not': eat(); return ('not', p_not())
        return p_atom()
    def operand(t):
        if t == 'True': return ('int', 1)
        if t == 'False': return ('int', 0)
        if re.fullmatch(r'-?\d+', t): return ('int', int(t))
        if re.fullmatch(r'[A-Za-z_][\w.]*', t) and t not in ('and', 'or', 'not'): return ('var', t)
        raise Bad(t)
    def p_atom():
        t = peek()
        if t is None: raise Bad('eof')
        if t == '(':
            eat(); e = p_or()
            if eat() != ')': raise Bad(')')
            return e
        l = operand(eat())
        if peek() in CMP:
            op = eat(); r = operand(eat() if peek() else 'x!')
            return ('cmp', l, op, r)
        return ('cmp', l, '!=', ('int', 0))        # просто переменная / число = истинность
    e = p_or()
    if i[0] != len(toks): raise Bad('tail')
    return e
def neg(n):
    k = n[0]
    if k == 'not': return n[1]
    if k == 'and': return ('or', neg(n[1]), neg(n[2]))
    if k == 'or': return ('and', neg(n[1]), neg(n[2]))
    if k == 'cmp': return ('cmp', n[1], INV[n[2]], n[3])
    return ('const', not n[1])
def norm(n):
    """cmp приводим к виду var <op> (int|var); два числа сворачиваем в const."""
    k = n[0]
    if k in ('and', 'or'): return (k, norm(n[1]), norm(n[2]))
    if k == 'not': return norm(neg(n[1]))
    if k == 'cmp':
        _, l, op, r = n
        if l[0] == 'int' and r[0] == 'int':
            return ('const', eval(f'{l[1]}{op}{r[1]}'))
        if l[0] == 'int': l, op, r = r, FLIP[op], l
        return ('cmp', l, op, r)
    return n

# ---------- разбор блоков ----------
def block(L, i, ind):
    if i < len(L) and L[i][0] > ind: return parse(L, i, L[i][0])
    return [], i
def parse(L, i, ind):
    nodes = []
    while i < len(L) and L[i][0] >= ind:
        if L[i][0] > ind: note('bad_indent'); i += 1; continue
        _, t, loc = L[i]; i += 1
        m = re.match(r'label\s+(\w+)\s*(\(.*\))?\s*:$', t)
        if m:
            body, i = block(L, i, ind); nodes.append(('label', m.group(1))); nodes += body; continue
        if re.match(r'menu\s*\w*\s*:$', t):
            body, i = block(L, i, ind)
            nodes.append(('menu', [n[1:] for n in body if n[0] == 'choice'])); continue
        m = re.match(r'if\s+(.+):$', t)
        if m:
            arms = []; els = None
            body, i = block(L, i, ind); arms.append((m.group(1), body))
            while i < len(L) and L[i][0] == ind:
                m2 = re.match(r'elif\s+(.+):$', L[i][1])
                if m2: i += 1; body, i = block(L, i, ind); arms.append((m2.group(1), body)); continue
                if re.match(r'else\s*:$', L[i][1]): i += 1; els, i = block(L, i, ind)
                break
            nodes.append(('if', arms, els)); continue
        m = re.match(STR + r'(\s+if\s+.+)?\s*:$', t)
        if m:
            cond = m.group(2).strip()[2:].strip() if m.group(2) else None
            body, i = block(L, i, ind); nodes.append(('choice', unq(m.group(1)), body, cond)); continue
        m = re.match(r'(?:\$|default|define)\s*(\w+)\s*=\s*u?' + STR + r'\s*$', t)
        if m:
            nodes.append(('sdefault' if t.startswith(('default', 'define')) else 'sset', m.group(1), unq(m.group(2)))); continue
        m = re.match(r'(?:\$|default|define)\s*(\w+)\s*=\s*(-?\d+|True|False)\s*$', t)
        if m:
            v = {'True': 1, 'False': 0}.get(m.group(2)) if m.group(2) in ('True', 'False') else int(m.group(2))
            nodes.append(('default' if t.startswith(('default', 'define')) else 'set', m.group(1), v)); continue
        m = re.match(r'\$\s*(\w+)\s*(\+=|-=)\s*(\d+)\s*$', t)
        if m: nodes.append(('add', m.group(1), int(m.group(3)) * (1 if m.group(2) == '+=' else -1))); continue
        m = re.match(r'\$\s*(\w+)\s*=\s*\1\s*([+-])\s*(\d+)\s*$', t)
        if m: nodes.append(('add', m.group(1), int(m.group(3)) * (1 if m.group(2) == '+' else -1))); continue
        m = re.match(r'jump\s+(\w+)$', t)
        if m: nodes.append(('jump', m.group(1))); continue
        m = re.match(r'call\s+(\w+)', t)
        if m: nodes.append(('call', m.group(1))); continue
        if re.match(r'return\b', t): nodes.append(('ret',)); continue
        m = re.match(r'scene\s+(.+)$', t)
        if m:
            toks = re.split(r'\s+(?:with|at|behind|onlayer|zorder)\b', m.group(1))[0].split()
            if toks and toks[0] != 'black': nodes.append(('bg', ' '.join(toks)))
            else: nodes.append(('bg', ''))
            continue
        m = re.match(r'show\s+(.+)$', t)
        if m and not t.startswith('show_'):
            toks = re.split(r'\s+(?:with|at|behind|as|onlayer|zorder)\b', m.group(1))[0].split()
            if toks: nodes.append(('show', toks[0], ' '.join(toks[1:]))); continue
        m = re.match(r'hide\s+(\w+)', t)
        if m: nodes.append(('hide', m.group(1))); continue
        m = re.match(r'play\s+music\s+(\S+)', t)
        if m: nodes.append(('music', m.group(1).strip('"\''))); continue
        if re.match(r'stop\s+music', t): nodes.append(('music', '')); continue
        m = re.match(r'(?:(\w+)\s+)?' + STR + r'\s*(?:with\s+\w+)?$', t)
        if m: nodes.append(('say', m.group(1), unq(m.group(2)))); continue
        key = t.split()[0]
        if re.match(r'define\s+\w+\s*=\s*Character', t): continue      # уже учтено в scan_defines
        if t.endswith(':'):                      # init python:, screen, transform, def... - тело пропускаем целиком
            while i < len(L) and L[i][0] > ind: i += 1
            note('skipped_block:' + key)
        else: note('ignored:' + key)
    return nodes, i

# ---------- генерация ----------
class Emit:
    def __init__(self):
        self.c = bytearray(); self.strs = []; self.sidx = {}; self.vars = {}
        self.labels = {}; self.fix = []; self.say_id = 0; self.svars = {}
    def s(self, x):
        if x is None: return NONE
        if x not in self.sidx: self.sidx[x] = len(self.strs); self.strs.append(x)
        return self.sidx[x]
    def v(self, name):
        if name not in self.vars:
            if len(self.vars) >= 256: raise SystemExit('больше 256 переменных')
            self.vars[name] = len(self.vars)
        return self.vars[name]
    def sv(self, name):
        if name not in self.svars:
            if len(self.svars) >= 64: raise SystemExit('больше 64 строковых переменных')
            self.svars[name] = len(self.svars)
        return self.svars[name]
    def expand(self, text):
        """[имя] строковой переменной -> маркер 0x01 + 2 символа индекса; неизвестные [..] остаются как есть."""
        def sub(m):
            if m.group(1) not in self.svars: return m.group(0)
            i = self.svars[m.group(1)]; return '\x01' + chr(0x30 + (i >> 4)) + chr(0x30 + (i & 15))
        return re.sub(r'\[(\w+)\]', sub, text)
    def prescan(self, nodes):
        for n in nodes:
            if n[0] in ('sset', 'sdefault'): self.sv(n[1])
            elif n[0] == 'if':
                for _, b in n[1]: self.prescan(b)
                if n[2]: self.prescan(n[2])
            elif n[0] == 'menu':
                for ch in n[1]: self.prescan(ch[1])
    def op(self, n, fmt='', *a): self.c += bytes([OP[n]]) + struct.pack('<' + fmt, *a)
    def addr(self, label=None):
        pos = len(self.c); self.c += b'\0\0\0\0'
        if label: self.fix.append((pos, label))
        return pos
    def patch(self, pos, val): self.c[pos:pos+4] = struct.pack('<I', val)
    def here(self, poslist):
        for p in poslist: self.patch(p, len(self.c))

    def gen_jf(self, n):
        """Код, который прыгает (по возвращённым адресам) если условие ЛОЖНО; иначе проваливается дальше."""
        k = n[0]
        if k == 'const':
            if n[1]: return []
            self.op('JUMP'); return [self.addr()]
        if k == 'and': return self.gen_jf(n[1]) + self.gen_jf(n[2])
        if k == 'or':
            fa = self.gen_jf(n[1]); self.op('JUMP'); t = [self.addr()]
            self.here(fa); fb = self.gen_jf(n[2]); self.here(t); return fb
        _, l, op, r = n                                   # cmp: l - переменная
        flag = 0x80 if r[0] == 'var' else 0
        rv = self.v(r[1]) if r[0] == 'var' else r[1]
        self.op('JF', 'HBh', self.v(l[1]), CMP[op] | flag, rv); return [self.addr()]
    def gen(self, nodes):
        for n in nodes:
            k = n[0]
            if k == 'label': self.labels[n[1]] = len(self.c)
            elif k == 'say':
                if self.say_id > 65535: raise SystemExit('больше 65536 реплик')
                who = names.get(n[1], n[1]) if n[1] else None
                self.op('SAY', 'HHH', self.s(who), self.s(self.expand(n[2])), self.say_id); self.say_id += 1
            elif k == 'bg': self.op('BG', 'H', self.s(n[1]))
            elif k == 'show': self.op('SHOW', 'HH', self.s(n[1]), self.s(n[2]))
            elif k == 'hide': self.op('HIDE', 'H', self.s(n[1]))
            elif k == 'music': self.op('MUSIC', 'H', self.s(n[1]))
            elif k in ('set', 'default'): self.op('SET', 'Hh', self.v(n[1]), n[2])
            elif k == 'add': self.op('ADD', 'Hh', self.v(n[1]), n[2])
            elif k in ('sset', 'sdefault'): self.op('SETS', 'HH', self.sv(n[1]), self.s(n[2]))
            elif k == 'jump': self.op('JUMP'); self.addr(n[1])
            elif k == 'call': self.op('CALL'); self.addr(n[1])
            elif k == 'ret': self.op('RET')
            elif k == 'if': self.gen_if(n)
            elif k == 'menu': self.gen_menu(n)
    def gen_if(self, n):
        ends = []
        for cond, body in n[1]:
            try: ast = norm(parse_expr(cond))
            except Bad: note('unsupported_cond'); ast = ('const', True)
            f = self.gen_jf(ast); self.gen(body)
            self.op('JUMP'); ends.append(self.addr()); self.here(f)
        if n[2]: self.gen(n[2])
        self.here(ends)
    def gen_menu(self, n):
        ch = n[1]
        if not 1 <= len(ch) <= 8: raise SystemExit('menu: нужно 1..8 вариантов')
        vis = []
        for k, (text, body, cond) in enumerate(ch):          # флаги видимости считаем до MENU
            if cond is None: vis.append(NONE); continue
            try: ast = norm(parse_expr(cond))
            except Bad: note('unsupported_cond'); vis.append(NONE); continue
            vid = self.v(f'__vis{len(self.vars)}'); vis.append(vid)
            self.op('SET', 'Hh', vid, 0); f = self.gen_jf(ast); self.op('SET', 'Hh', vid, 1); self.here(f)
        self.op('MENU', 'B', len(ch)); slots = []
        for (text, _, _), vid in zip(ch, vis):
            self.c += struct.pack('<H', self.s(self.expand(text))); slots.append(self.addr()); self.c += struct.pack('<H', vid)
        ends = []
        for (text, body, _), sl in zip(ch, slots):
            self.patch(sl, len(self.c)); self.gen(body); self.op('JUMP'); ends.append(self.addr())
        self.here(ends)

def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    L = load(sys.argv[2:]); scan_defines(L)
    nodes, _ = parse(L, 0, L[0][0])
    e = Emit()
    e.prescan(nodes)
    e.gen([n for n in nodes if n[0] in ('default', 'sdefault')])                 # прелюдия: значения по умолчанию
    e.op('JUMP'); e.fix.append((len(e.c), '__entry__')); e.addr()
    e.gen([n for n in nodes if n[0] not in ('default', 'sdefault')]); e.op('END')
    labs = e.labels; labs['__entry__'] = labs.get('start', min(labs.values()) if labs else len(e.c) - 1)
    for pos, name in e.fix:
        if name not in labs: note('missing_label:' + name); e.patch(pos, len(e.c) - 1)
        else: e.patch(pos, labs[name])
    code_off = 20; stroff = code_off + len(e.c); blob = bytearray(); offs = []
    base = stroff + 4 * len(e.strs)
    for s in e.strs: offs.append(base + len(blob)); blob += s.encode('utf-8') + b'\0'
    out = b'ESN1' + struct.pack('<IIII', len(e.strs), stroff, code_off, 0)
    out += bytes(e.c) + b''.join(struct.pack('<I', o) for o in offs) + bytes(blob)
    open(sys.argv[1], 'wb').write(out)
    print(f'{sys.argv[1]}: {len(out)} байт, код {len(e.c)}, строк {len(e.strs)}, меток {len(labs)-1}, переменных {len(e.vars)}, строковых {len(e.svars)}, реплик {e.say_id}')
    for k, v in sorted(stats.items()): print('  замечание', k, v)
if __name__ == '__main__': main()
