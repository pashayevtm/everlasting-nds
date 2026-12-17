#!/usr/bin/env python3
"""Компилятор подмножества Ren'Py -> байткод ESN2 для движка NDS.
Использование: rpy2bin.py out.bin in1.rpy [in2.rpy ...]
Поддержано: define/Character (отображаемые имена), default/$ x = n / True / False / += -=, label, jump, call/return,
строковые переменные ($ x = "текст", [x] в репликах и вариантах), scene, show (все атрибуты образа), hide, play/stop music, menu, if/elif/else с and/or/not, сравнениями и булевыми переменными.
Варианты меню с условием ("текст" if cond:) скрываются во время игры. Остальное (python-блоки, screen, transform, with, звуки...) пропускается; сводка выводится в конце."""
import re, sys, struct
OP = dict(END=0, SAY=1, BG=2, SHOW=3, HIDE=4, MUSIC=5, JUMP=6, MENU=7, SET=8, ADD=9, JF=10, CALL=11, RET=12, SETS=13, SFX=14)
CMP = {'==': 0, '!=': 1, '>': 2, '<': 3, '>=': 4, '<=': 5}
INV = {'==': '!=', '!=': '==', '>': '<=', '<': '>=', '>=': '<', '<=': '>'}
FLIP = {'==': '==', '!=': '!=', '>': '<', '<': '>', '>=': '<=', '<=': '>='}
SNONE = 0xFFFFFFFF        # нет строки (ссылки на строки - 32 бита)
VNONE = 0xFFFF            # нет флага видимости
MAX_VARS, MAX_SVARS = 1024, 256
STR = r'"((?:[^"\\]|\\.)*)"'
stats = {}
names = {}          # id персонажа -> отображаемое имя (None = без имени)
examples = {}
ENTRY = 'start'
def note(k, ex=None):
    stats[k] = stats.get(k, 0) + 1
    if ex and len(examples.setdefault(k, [])) < 6: examples[k].append(ex)

def unq(s):
    s = re.sub(r'\{[^}]*\}', '', s)
    return s.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\').replace('%%', '%').replace('[[', '[')

def load(paths):
    L = []
    for p in paths:
        for n, raw in enumerate(open(p, encoding='utf-8-sig'), 1):
            raw = raw.rstrip('\n').replace('\t', '    ')
            t = raw.strip()
            if not t or t.startswith('#'): continue
            L.append((len(raw) - len(raw.lstrip()), norm_line(t), f'{p}:{n}'))
    return L

def audio_name(tok):
    """Имя звука для движка: music_list["door"] -> music_door, "sound/x/y.ogg" -> file_y, идентификатор остаётся как есть."""
    m = re.match(r'music_list\[[\"\'](\w+)[\"\']\]', tok)
    if m: return 'music_' + m.group(1)
    m = re.match(r'[\"\']?(?:.*/)?([^/\"\']+?)(?:\.\w+)?[\"\']?$', tok)
    if tok[:1] in '"\'' and m: return 'file_' + m.group(1)
    return tok.strip('"\'')
ZONE_NAMES = {  # отображаемые названия зон карты (из map_zones оригинала, media.rpy)
    'me_mt_house': 'Мой домик', 'estrade': 'Эстрада', 'music_club': 'Музклуб', 'square': 'Площадь', 'dining_hall': 'Столовая',
    'sport_area': 'Спорткомплекс', 'beach': 'Пляж', 'boat_station': 'Лодочный причал', 'clubs': 'Клубы', 'library': 'Библиотека',
    'medic_house': 'Медпункт', 'camp_entrance': 'Ворота в лагерь', 'forest': 'о. Лес'}
def norm_line(t):
    t = re.sub(r'persistent\.(\w+)\["(\w+)"\]', r'persistent_\1_\2', t)          # persistent.endings["x"] -> одна переменная
    t = re.sub(r'_preferences\.language\s*==\s*None', 'True', t)
    t = re.sub(r'_preferences\.language\s*!=\s*None', 'False', t)
    t = re.sub(r'_preferences\.language\s*==\s*"(\w+)"', lambda m: 'True' if m.group(1) == 'russian' else 'False', t)
    t = re.sub(r'_preferences\.language\s*!=\s*"(\w+)"', lambda m: 'False' if m.group(1) == 'russian' else 'True', t)
    t = re.sub(r'True in \{i for i in persistent\.endings\.values\(\)\}', 'persistent_any_ending', t)   # «открыта ли хоть одна концовка»
    t = re.sub(r'persistent\.replay\s*==\s*"\w+"', 'False', t)                      # режим повтора концовок выключен
    t = re.sub(r'persistent\.replay\s*!=\s*"\w+"', 'True', t)
    return t
MINE = {'map': None, 'routes': {}, 'pid': {}}
def scan_mine(L):
    """Лабиринт шахты (mine_map и mine_eval в Python) -> числовые состояния: mpoint, mprev, mroute."""
    import ast
    for i, (_, t, _) in enumerate(L):
        if re.match(r'mine_map\s*=\s*\{', t):
            buf, depth, j = '', 0, i
            while j < len(L):
                buf += L[j][1] + ' '; depth = buf.count('{') - buf.count('}')
                if depth == 0: break
                j += 1
            MINE['map'] = ast.literal_eval(buf.split('=', 1)[1].strip()); break
        m = re.match(r'\$\s*mine_route\s*=\s*"(\w+)"', t)
    for _, t, _ in L:
        m = re.match(r'\$\s*mine_route\s*=\s*"(\w+)"', t)
        if m and m.group(1) not in MINE['routes']: MINE['routes'][m.group(1)] = len(MINE['routes']) + 1
    names = {'halt': 100, 'exit': 101, 'coalface': 102}
    if MINE['map']:
        for p, d in MINE['map'].items():
            for q, lr in d.items():
                for x in [p, q] + list(lr):
                    if x not in names: names[x] = int(x) if x.isdigit() else 200 + len(names)
    MINE['pid'] = names
def patch_cards(L):
    """Мини-игра в карты (Python в оригинале) заменена выбором исхода партии - заглушка до отдельной реализации."""
    out, blk, inblk = [], [], False
    for ind, t, loc in L:
        if re.match(r'dialogs\s*=\s*\{', t): blk = [t]; inblk = True
        elif inblk:
            blk.append(t)
            if t.strip() == '}': inblk = False
        if t == 'jump cards_gameloop':
            txt = '\n'.join(blk); outs = {m.group(1): m.group(2) for m in re.finditer(r'\(\s*0\s*,\s*"(win|fail|draw)"\s*,\s*"jump"\s*\)\s*:\s*"(\w+)"', txt)}
            if outs:
                out.append((ind, 'menu:', loc))
                for k, ru in (('win', 'победа'), ('fail', 'поражение'), ('draw', 'ничья')):
                    if k in outs: out += [(ind + 4, f'"Карточная партия: {ru}":', loc), (ind + 8, f'jump {outs[k]}', loc)]
            else:
                m = re.search(r'"jump"\s*\)\s*:\s*"(\w+)"', txt)
                out.append((ind, f'jump {m.group(1)}' if m else 'return', loc))
            continue
        out.append((ind, t, loc))
    return out
def load_translation(paths):
    """translation.rpy оригинала: ключ -> русский текст (язык None)."""
    tr = {}
    for p in paths:
        txt = ' '.join(x.strip() for x in open(p, encoding='utf-8-sig'))
        for m in re.finditer(r'"(\w+)"\s*:\s*\{[^{}]*?None\s*:\s*u?"((?:[^"\\]|\\.)*)"', txt): tr.setdefault(m.group(1), unq(m.group(2)))
        for m in re.finditer(r'translation\["(\w+)"\]\s*=\s*\{[^{}]*?None\s*:\s*u?"((?:[^"\\]|\\.)*)"', txt): tr.setdefault(m.group(1), unq(m.group(2)))
    return tr
def scan_names(L, tr):
    for _, t, _ in L:
        m = re.match(r"\$\s*names\['(\w+)'\]\s*=\s*translation\[\"(\w+)\"\]", t)
        if m and m.group(2) in tr: names[m.group(1)] = tr[m.group(2)]
        elif m: stats['name_not_translated:' + m.group(2)] = 1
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
        if L[i][0] > ind: note('bad_indent', f'{L[i][2]}: {L[i][1][:90]}'); i += 1; continue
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
        m = re.match(r'\$\s*(point|previous_point)\s*=\s*"(\w+)"\s*$', t)
        if m and MINE['map']: nodes.append(('set', 'mpoint' if m.group(1) == 'point' else 'mprev', MINE['pid'][m.group(2)])); continue
        m = re.match(r'\$\s*mine_route\s*=\s*"(\w+)"\s*$', t)
        if m and MINE['map']: nodes.append(('set', 'mroute', MINE['routes'][m.group(1)])); continue
        m = re.match(r'\$\s*mine_eval\(\s*"(left|right)"\s*\)', t)
        if m and MINE['map']: nodes.append(('mine', m.group(1))); continue
        if re.match(r'\$\s*persistent\.(sprite_time|timeofday)\s*=', t) or re.match(r'\$\s*(set_chibi|reset_chibi)\(', t): continue      # оформление, не логика
        m = re.match(r'\$\s*set_zone\(\s*"(\w+)"\s*,\s*"(\w+)"\s*\)', t)
        if m: nodes.append(('zset', m.group(1), m.group(2))); continue
        m = re.match(r'\$\s*(disable_all_zones|disable_current_zone|show_map|reset_zone|enable_all_zones)\(\s*(?:"(\w+)")?\s*\)', t)
        if m: nodes.append(('z_' + m.group(1), m.group(2))); continue
        if re.match(r'\$\s*renpy\.quit\(', t): nodes.append(('end',)); continue
        m = re.match(r'(?:\$|default|define)\s*([\w.]+)\s*=\s*u?' + STR + r'\s*$', t)
        if m:
            nodes.append(('sdefault' if t.startswith(('default', 'define')) else 'sset', m.group(1), unq(m.group(2)))); continue
        m = re.match(r'(?:\$|default|define)\s*([\w.]+)\s*=\s*(-?\d+|True|False)\s*$', t)
        if m:
            v = {'True': 1, 'False': 0}.get(m.group(2)) if m.group(2) in ('True', 'False') else int(m.group(2))
            nodes.append(('default' if t.startswith(('default', 'define')) else 'set', m.group(1), v)); continue
        m = re.match(r'\$\s*([\w.]+)\s*(\+=|-=)\s*(\d+)\s*$', t)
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
            body = m.group(1)
            if body.endswith(':'):                          # scene x: + блок ATL (анимация) - блок пропускаем, имя без ':'
                body = body[:-1]
                while i < len(L) and L[i][0] > ind: i += 1
            toks = re.split(r'\s+(?:with|at|behind|onlayer|zorder)\b', body)[0].split()
            if toks and toks[0] != 'black': nodes.append(('bg', ' '.join(toks)))
            else: nodes.append(('bg', 'bg black'))
            continue
        m = re.match(r'(?:show|image)\s+(.+)$', t) if t.startswith('show ') else None
        if m:
            if t.endswith(':'):                      # ATL-блок под show (pos, anim...): пропускаем тело
                while i < len(L) and L[i][0] > ind: i += 1
                m = re.match(r'show\s+(.+):$', t)
            if m.group(1).split()[0] in ('bg', 'cg', 'anim'):          # show bg/cg/anim X - это смена картинки на экране, не спрайт
                nodes.append(('bg', ' '.join(re.split(r'\s+(?:with|at|behind|as|onlayer|zorder)\b', m.group(1))[0].split()))); continue
            toks = re.split(r'\s+(?:with|at|behind|as|onlayer|zorder)\b', m.group(1))[0].split()
            pm = re.search(r'\sat\s+(\w+)', m.group(1))
            if toks: nodes.append(('show', toks[0], ' '.join(toks[1:]), pm.group(1) if pm else '')); continue
        m = re.match(r'hide\s+(\w+)', t)
        if m: nodes.append(('hide', m.group(1))); continue
        m = re.match(r'play\s+music\s+(\S+)', t)
        if m: nodes.append(('music', audio_name(m.group(1)))); continue
        if re.match(r'stop\s+music', t): nodes.append(('music', '')); continue
        m = re.match(r'play\s+(?:sound|sound_loop|ambience|sound1|sound2|sound3)\s+(\S+)', t)
        if m: nodes.append(('sfx', audio_name(m.group(1)))); continue
        if re.match(r'stop\s+(?:sound|sound_loop|ambience)', t): nodes.append(('sfx', '')); continue
        m = re.match(r'(?:(\w+)\s+)?' + STR + r'\s*(?:with\s+\w+)?$', t)
        if m: nodes.append(('say', m.group(1), unq(m.group(2)))); continue
        key = t.split()[0]
        if re.match(r'define\s+\w+\s*=\s*Character', t): continue      # уже учтено в scan_defines
        if t.endswith(':'):                      # init python:, screen, transform, def... - тело пропускаем целиком
            while i < len(L) and L[i][0] > ind: i += 1
            note('skipped_block:' + key)
        else: note('ignored:' + key, f'{loc}: {t[:90]}')
    return nodes, i

# ---------- генерация ----------
class Emit:
    def __init__(self):
        self.c = bytearray(); self.strs = []; self.sidx = {}; self.vars = {}
        self.labels = {}; self.fix = []; self.say_id = 0; self.svars = {}
    def s(self, x):
        if x is None: return SNONE
        if x not in self.sidx: self.sidx[x] = len(self.strs); self.strs.append(x)
        return self.sidx[x]
    def v(self, name):
        if name not in self.vars:
            if len(self.vars) >= MAX_VARS: raise SystemExit(f'больше {MAX_VARS} переменных')
            self.vars[name] = len(self.vars)
        return self.vars[name]
    def sv(self, name):
        if name not in self.svars:
            if len(self.svars) >= MAX_SVARS: raise SystemExit(f'больше {MAX_SVARS} строковых переменных')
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
                who = names.get(n[1], n[1]) if n[1] else None
                self.op('SAY', 'III', self.s(who), self.s(self.expand(n[2])), self.say_id); self.say_id += 1
            elif k == 'bg': self.op('BG', 'I', self.s(n[1]))
            elif k == 'show': self.op('SHOW', 'III', self.s(n[1]), self.s(n[2]), self.s(n[3]) if n[3] else SNONE)
            elif k == 'hide': self.op('HIDE', 'I', self.s(n[1]))
            elif k == 'music': self.op('MUSIC', 'I', self.s(n[1]))
            elif k == 'sfx': self.op('SFX', 'I', self.s(n[1]))
            elif k in ('set', 'default'): self.op('SET', 'Hh', self.v(n[1]), n[2])
            elif k == 'add': self.op('ADD', 'Hh', self.v(n[1]), n[2])
            elif k in ('sset', 'sdefault'): self.op('SETS', 'HI', self.sv(n[1]), self.s(n[2]))
            elif k == 'end': self.op('END')
            elif k == 'jump': self.op('JUMP'); self.addr(n[1])
            elif k == 'call': self.op('CALL'); self.addr(n[1])
            elif k == 'ret': self.op('RET')
            elif k == 'if': self.gen_if(n)
            elif k == 'menu': self.gen_menu(n)
    def gen_if(self, n):
        ends = []
        for cond, body in n[1]:
            try: ast = norm(parse_expr(cond))
            except Bad: note('unsupported_cond', cond[:100]); ast = ('const', True)
            f = self.gen_jf(ast); self.gen(body)
            self.op('JUMP'); ends.append(self.addr()); self.here(f)
        if n[2]: self.gen(n[2])
        self.here(ends)
    def gen_menu(self, n):
        ch = n[1]
        if not 1 <= len(ch) <= 32: raise SystemExit('menu: нужно 1..32 вариантов')
        vis = []
        for k, (text, body, cond) in enumerate(ch):          # флаги видимости считаем до MENU
            if cond is None: vis.append(VNONE); continue
            try: ast = norm(parse_expr(cond))
            except Bad: note('unsupported_cond'); vis.append(VNONE); continue
            vid = self.v(f'__vis{len(self.vars)}'); vis.append(vid)
            self.op('SET', 'Hh', vid, 0); f = self.gen_jf(ast); self.op('SET', 'Hh', vid, 1); self.here(f)
        self.op('MENU', 'B', len(ch)); slots = []
        for (text, _, _), vid in zip(ch, vis):
            self.c += struct.pack('<I', self.s(self.expand(text))); slots.append(self.addr()); self.c += struct.pack('<H', vid)
        ends = []
        for (text, body, _), sl in zip(ch, slots):
            self.patch(sl, len(self.c)); self.gen(body); self.op('JUMP'); ends.append(self.addr())
        self.here(ends)

def expand(nodes, ctx):
    """Карта локаций оригинала -> переменные и обычное меню: zone_<имя> (включена), zl_<имя> (номер метки), cur_zone."""
    zl, zid = ctx
    out = []
    for n in nodes:
        k = n[0]
        if k == 'if': out.append(('if', [(c, expand(b, ctx)) for c, b in n[1]], expand(n[2], ctx) if n[2] else None))
        elif k == 'menu': out.append(('menu', [(c[0], expand(c[1], ctx)) + tuple(c[2:]) for c in n[1]]))
        elif k == 'mine':
            pid, i = MINE['pid'], 0 if n[1] == 'left' else 1
            arms = [(f'mpoint == {pid[p]} and mprev == {pid[q]}', [('set', 'mprev', pid[p]), ('set', 'mpoint', pid[lr[i]])]) for p, d in MINE['map'].items() for q, lr in d.items()]
            def by_route(suffix):
                return [('if', [(f'mroute == {rid}', [('jump', f'{rn}_mine_{suffix}')]) for rn, rid in MINE['routes'].items()], None)]
            def fail_or(a, b):
                return [('if', [(f'mroute == {MINE["routes"].get("fail", 0)}', [('jump', a)])], [('jump', b)])]
            halt = [('if', [(f'mprev == {pid["10"]}', [('set', 'mpoint', pid['3']), ('set', 'mprev', pid['halt'])] + fail_or('fail_mine_halt', 'girls_mine_halt')),
                            (f'mprev == {pid["3"]}', [('set', 'mpoint', pid['10']), ('set', 'mprev', pid['halt'])] + fail_or('fail_mine_halt', 'girls_mine_halt'))], None)]
            post = [('if', [(f'mpoint == {pid["exit"]}', by_route('exit')),
                            (f'mpoint == {pid["coalface"]}', [('set', 'mpoint', pid['13']), ('set', 'mprev', pid['coalface'])] + by_route('coalface')),
                            (f'mpoint == {pid["halt"]}', halt),
                            (f'back_to_start == 1 and mpoint == {pid["1"]}', fail_or('fail_mine_return_to_start', 'girls_mine_return_to_start'))],
                     [('set', 'back_to_start', 1), ('jump', 'mine_crossroad')])]
            out += [('if', arms, None)] + post
        elif k == 'zset': out += [('set', 'zone_' + n[1], 1), ('set', 'zl_' + n[1], zl[n[1]].index(n[2]) + 1)]
        elif k in ('z_disable_all_zones', 'z_enable_all_zones'): out += [('set', 'zone_' + z, 1 if k == 'z_enable_all_zones' else 0) for z in sorted(zid)]
        elif k == 'z_reset_zone': out.append(('set', 'zone_' + n[1], 1))
        elif k == 'z_disable_current_zone': out.append(('if', [(f'cur_zone == {zid[z]}', [('set', 'zone_' + z, 0)]) for z in sorted(zid)], None))
        elif k == 'z_show_map':
            ch = []
            for z in sorted(zid):
                disp = [('if', [(f'zl_{z} == {i + 1}', [('jump', lb)]) for i, lb in enumerate(zl[z])], None)]
                ch.append((ZONE_NAMES.get(z, z), [('set', 'cur_zone', zid[z])] + disp, f'zone_{z} == 1'))
            out.append(('menu', ch))
        else: out.append(n)
    return out
def zone_tables(nodes, zl):
    for n in nodes:
        if n[0] == 'zset': zl.setdefault(n[1], [])
        if n[0] == 'zset' and n[2] not in zl[n[1]]: zl[n[1]].append(n[2])
        elif n[0] == 'if':
            for _, b in n[1]: zone_tables(b, zl)
            if n[2]: zone_tables(n[2], zl)
        elif n[0] == 'menu':
            for c in n[1]: zone_tables(c[1], zl)
    return zl
def refs(nodes, acc):
    """Имена меток, на которые ссылаются jump/call внутри узлов (включая вложенные)."""
    for n in nodes:
        if n[0] in ('jump', 'call'): acc.add(n[1])
        elif n[0] == 'if':
            for _, b in n[1]: refs(b, acc)
            if n[2]: refs(n[2], acc)
        elif n[0] == 'menu':
            for ch in n[1]: refs(ch[1], acc)
    return acc
def prune(nodes):
    """Оставляет только метки, достижимые из start (jump/call и проваливание в следующую метку). Возвращает (узлы, сколько отброшено)."""
    head, segs, cur = [], [], None
    for n in nodes:
        if n[0] == 'label': cur = [n[1], [n]]; segs.append(cur)
        elif cur is None: head.append(n)
        else: cur[1].append(n)
    if not segs: return nodes, 0
    idx = {s[0]: i for i, s in enumerate(segs)}
    start = ENTRY if ENTRY in idx else ('start' if 'start' in idx else segs[0][0])
    seen, todo = set(), [start] + sorted(refs(head, set()))
    while todo:
        name = todo.pop()
        if name in seen or name not in idx: continue
        seen.add(name); body = segs[idx[name]][1]
        todo += list(refs(body, set()))
        last = body[-1] if len(body) > 1 else None
        if (last is None or last[0] not in ('jump', 'ret')) and idx[name] + 1 < len(segs): todo.append(segs[idx[name] + 1][0])
    kept = head[:]
    for s in segs:
        if s[0] in seen: kept += s[1]
    return kept, len(segs) - len(seen)
def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    entry_label = sys.argv[sys.argv.index('--entry') + 1] if '--entry' in sys.argv else 'start'
    tr_files = [sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == '--translation']
    args = [x for i, x in enumerate(sys.argv[2:], 2) if x not in ('--examples', '--entry', '--translation') and sys.argv[i - 1] not in ('--entry', '--translation')]; show_ex = '--examples' in sys.argv
    L = load(args); scan_defines(L); tr = load_translation(tr_files); scan_names(L, tr)
    if tr:                                   # русские имена говорящих по translation.rpy; суффиксы p/g/_voice - варианты того же имени
        for sp in {m.group(1) for _, t, _ in L for m in [re.match(r'(\w+)\s+u?"', t)] if m}:
            if sp in names: continue
            if sp in tr: names[sp] = tr[sp]
            elif sp.endswith(('p', 'g')) and sp[:-1] in tr: names[sp] = tr[sp[:-1]]
            elif sp.endswith('_voice') and sp[:-6] in tr: names[sp] = tr[sp[:-6]]
        names.setdefault('th', None)        # th - мысли героя, без имени
    global ENTRY
    ENTRY = entry_label
    scan_mine(L); L = patch_cards(L)
    nodes, _ = parse(L, 0, L[0][0])
    zl = zone_tables(nodes, {}); nodes = expand(nodes, (zl, {z: i + 1 for i, z in enumerate(sorted(ZONE_NAMES.keys() | zl.keys()))}))
    nodes, dropped = prune(nodes)
    e = Emit()
    pers = sorted({m for _, t, _ in L for m in re.findall(r'\bpersistent[\w.]*\w', t) if not re.match(r'persistent\.(sprite_time|timeofday|replay|achievement|licensed)$', m)})
    if len(pers) > 64: raise SystemExit(f'persistent-переменных больше 64: {len(pers)}')
    for nm in pers: e.v(nm)           # номера 0..63 - профиль, переживает новую игру (сохраняется отдельным файлом)
    stats['persistent_vars'] = len(pers)
    e.prescan(nodes)
    e.gen([n for n in nodes if n[0] in ('default', 'sdefault')])                 # прелюдия: значения по умолчанию
    e.op('JUMP'); e.fix.append((len(e.c), '__entry__')); e.addr()
    e.gen([n for n in nodes if n[0] not in ('default', 'sdefault')]); e.op('END')
    labs = e.labels; labs['__entry__'] = labs.get(entry_label if entry_label in labs else 'start', min(labs.values()) if labs else len(e.c) - 1)
    for pos, name in e.fix:
        if name not in labs: note('missing_label:' + name); e.patch(pos, len(e.c) - 1)
        else: e.patch(pos, labs[name])
    code_off = 20; stroff = code_off + len(e.c); blob = bytearray(); offs = []
    base = stroff + 4 * len(e.strs)
    for s in e.strs: offs.append(base + len(blob)); blob += s.encode('utf-8') + b'\0'
    out = b'ESN2' + struct.pack('<IIII', len(e.strs), stroff, code_off, 0)
    out += bytes(e.c) + b''.join(struct.pack('<I', o) for o in offs) + bytes(blob)
    def names_block(items, fmt):
        b = struct.pack('<I', len(items))
        for key, nm in items: nb = nm.encode('utf-8')[:255]; b += struct.pack(fmt, key) + bytes([len(nb)]) + nb
        return b
    sym = b'ESYM' + names_block(sorted((a, n) for n, a in labs.items() if n != '__entry__'), '<I') \
        + names_block(sorted((i, n) for n, i in e.vars.items()), '<H') + names_block(sorted((i, n) for n, i in e.svars.items()), '<H')
    out += sym          # хвост для инструментов (дизассемблер); VM его не читает
    open(sys.argv[1], 'wb').write(out)
    print(f'{sys.argv[1]}: {len(out)} байт, код {len(e.c)}, строк {len(e.strs)}, меток {len(labs)-1}, переменных {len(e.vars)}, строковых {len(e.svars)}, реплик {e.say_id}')
    print(f'  недостижимых меток отброшено: {dropped}')
    for k, v in sorted(stats.items()): print('  замечание', k, v)
    if show_ex:
        for k, v in sorted(examples.items()):
            print('  примеры', k)
            for x in v: print('     ', x)
if __name__ == '__main__': main()
