"""Small writer of KiCad 7 schematics: takes symbols from the installed libraries, places them, draws wires and labels."""
import os
import uuid

LIB = os.environ.get('KICAD7_SYMBOL_DIR', '/usr/share/kicad/symbols')
NAMESPACE = uuid.UUID('6ba7b812-9dad-11d1-80b4-00c04fd430c8')


class Q(str):
    """Quoted string"""


def parse(text):
    stack, i, n = [[]], 0, len(text)
    while i < n:
        c = text[i]
        if c == '(':
            stack.append([])
        elif c == ')':
            done = stack.pop()
            stack[-1].append(done)
        elif c == '"':
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            stack[-1].append(Q(text[i + 1:j]))
            i = j
        elif not c.isspace():
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()':
                j += 1
            stack[-1].append(text[i:j])
            i = j - 1
        i += 1
    return stack[0][0]


def dump(node, indent=0):
    if isinstance(node, Q):
        return f'"{node}"'
    if not isinstance(node, list):
        return str(node)
    if all(not isinstance(c, list) for c in node):
        return '(' + ' '.join(dump(c) for c in node) + ')'
    out = '('
    for i, c in enumerate(node):
        if isinstance(c, list):
            out += '\n' + '  ' * (indent + 1) + dump(c, indent + 1)
        else:
            out += (' ' if i else '') + dump(c)
    return out + ')'


def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


class Sheet:
    def __init__(self, project, title, revision, date, comments=(), paper='A4'):
        self.libs, self.symbols, self.items, self.pins, self.parts = {}, {}, [], {}, {}
        self.project, self.count = project, 0
        self.uuid = self.uid()
        self.head = [['paper', Q(paper)],
                     ['title_block', ['title', Q(title)], ['date', Q(date)], ['rev', Q(revision)],
                      *[['comment', str(i + 1), Q(c)] for i, c in enumerate(comments)]]]

    def uid(self):
        """The same input gives the same file, good for git"""
        self.count += 1
        return str(uuid.uuid5(NAMESPACE, f'{self.project}{self.count}'))

    def library_symbol(self, lib_id):
        if lib_id in self.symbols:
            return self.symbols[lib_id]
        lib, name = lib_id.split(':')
        if lib not in self.libs:
            path = f'{LIB}/{lib}.kicad_sym'
            self.libs[lib] = {s[1]: s for s in children(parse(open(path, encoding='utf-8').read()), 'symbol')}
        s = self.libs[lib].get(name)
        if s is None and lib == 'power':  # a voltage that KiCad does not have: +5V under another name
            s = parse(dump(self.libs[lib]['+5V']).replace('+5V', name))
        ext = children(s, 'extends')
        if ext:
            base = self.libs[lib][ext[0][1]]
            own = {p[1]: p for p in children(s, 'property')}
            s = [own.get(c[1], c) if isinstance(c, list) and c[0] == 'property' else c for c in base]
            old = ext[0][1]
        else:
            s, old = list(s), name
        s[1] = Q(lib_id)
        s = [['symbol', Q(c[1].replace(old, name, 1)), *c[2:]] if isinstance(c, list) and c[0] == 'symbol' else c for c in s]
        self.symbols[lib_id] = s
        return s

    def place(self, lib_id, ref, value, x, y, angle=0, unit=1, footprint='', ref_at=None, value_at=None, hide=(),
              dnp=False, justify=None, **fields):
        s = self.library_symbol(lib_id)
        self.parts[ref] = (value, footprint, fields, dnp)
        in_bom = 'LCSC' in fields  # holes, test points and solder bridges are not bought
        node = ['symbol', ['lib_id', Q(lib_id)], ['at', x, y, angle], ['unit', unit],
                ['in_bom', 'yes' if in_bom else 'no'], ['on_board', 'yes'], ['dnp', 'yes' if dnp else 'no'], ['uuid', self.uid()]]
        ref_at = ref_at or (2.54, -1.27)
        value_at = value_at or (2.54, 1.27)

        def prop(name, text, at, hidden):
            effects = ['effects', ['font', ['size', 1.27, 1.27]]]
            effects += [['justify', justify or 'left']] if name in ('Reference', 'Value') and justify != 'center' else []
            effects += ['hide'] if hidden else []
            # Texts of a rotated symbol rotate with it, keep them horizontal
            node.append(['property', Q(name), Q(text), ['at', round(x + at[0], 4), round(y + at[1], 4), 90 if angle in (90, 270) else 0], effects])

        prop('Reference', ref, ref_at, 'ref' in hide or ref.startswith('#'))
        prop('Value', value, value_at, 'value' in hide)
        prop('Footprint', footprint, (0, 0), True)
        prop('Datasheet', fields.pop('Datasheet', '~'), (0, 0), True)
        for k, v in fields.items():
            prop(k, v, (0, 0), True)
        for body in children(s, 'symbol'):
            u = int(body[1].rsplit('_', 2)[1])
            if u not in (0, unit) or body[1].rsplit('_', 1)[1] == '2':
                continue
            for p in children(body, 'pin'):
                px, py = (float(v) for v in children(p, 'at')[0][1:3])
                dx, dy = {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[angle]
                number = children(p, 'number')[0][1]
                self.pins[(ref, str(number))] = (round(x + dx, 4), round(y + dy, 4))
                node.append(['pin', Q(number), ['uuid', self.uid()]])
        node.append(['instances', ['project', Q(self.project), ['path', Q(f'/{self.uuid}'), ['reference', Q(ref)], ['unit', unit]]]])
        self.items.append(node)

    def pin(self, ref, number):
        return self.pins[(ref, str(number))]

    def wire(self, *points):
        for a, b in zip(points, points[1:]):
            if a != b:
                self.items.append(['wire', ['pts', ['xy', *a], ['xy', *b]], ['stroke', ['width', 0], ['type', 'default']], ['uuid', self.uid()]])

    def junction(self, *points):
        for p in points:
            self.items.append(['junction', ['at', *p], ['diameter', 0], ['color', 0, 0, 0, 0], ['uuid', self.uid()]])

    def label(self, text, at, angle=0):
        justify = {0: 'left', 90: 'left', 180: 'right', 270: 'right'}[angle]
        self.items.append(['label', Q(text), ['at', *at, angle], ['effects', ['font', ['size', 1.27, 1.27]], ['justify', justify, 'bottom']], ['uuid', self.uid()]])

    def no_connect(self, *points):
        for p in points:
            self.items.append(['no_connect', ['at', *p], ['uuid', self.uid()]])

    def power(self, net, at, angle=0):
        ref = f'#PWR{len([r for r in self.parts if r.startswith("#PWR")]) + 1:02}'
        dy = {'GND': 5.08, 'PWR_FLAG': -5.08}.get(net, -3.81)
        dx = (2.8 + 0.55 * len(net)) * (1 if (angle == 90) == (net == 'GND') else -1)
        self.place(f'power:{net}', ref if net != 'PWR_FLAG' else ref.replace('PWR', 'FLG'), net, *at, angle,
                   value_at={0: (0, dy), 90: (dx, 0), 180: (0, -dy), 270: (dx, 0)}[angle], justify='center')

    def text(self, text, at, size=1.27, bold=False):
        font = ['font', ['size', size, size]] + (['bold'] if bold else [])
        self.items.append(['text', Q(text.replace('\n', '\\n')), ['at', *at, 0], ['effects', font, ['justify', 'left', 'top']], ['uuid', self.uid()]])

    def box(self, x0, y0, x1, y1):
        self.items.append(['rectangle', ['start', x0, y0], ['end', x1, y1], ['stroke', ['width', 0.2], ['type', 'dash']],
                           ['fill', ['type', 'none']], ['uuid', self.uid()]])

    def split_wires(self):
        """KiCad connects wires only at their ends, a junction in the middle of a wire has to divide it"""
        points = [tuple(i[1][1:3]) for i in self.items if i[0] == 'junction']
        result = []
        for item in self.items:
            if item[0] != 'wire':
                result.append(item)
                continue
            a, b = (tuple(p[1:]) for p in item[1][1:])
            inside = [p for p in points if p not in (a, b) and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
                      and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])]
            ends = sorted({a, b, *inside})
            for c, d in zip(ends, ends[1:]):
                result.append(['wire', ['pts', ['xy', *c], ['xy', *d]], item[2], ['uuid', self.uid()]])
        self.items = result

    def save(self, path):
        self.split_wires()
        order = {'junction': 0, 'no_connect': 1, 'wire': 2, 'rectangle': 3, 'text': 4, 'label': 5, 'symbol': 6}
        node = ['kicad_sch', ['version', '20230121'], ['generator', 'kisch'], ['uuid', self.uuid], *self.head,
                ['lib_symbols', *self.symbols.values()], *sorted(self.items, key=lambda i: order[i[0]]),
                ['sheet_instances', ['path', Q('/'), ['page', Q('1')]]]]
        open(path, 'w', encoding='utf-8').write(dump(node) + '\n')
