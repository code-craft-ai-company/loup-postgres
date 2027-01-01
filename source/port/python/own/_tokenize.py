# The module _tokenize: the tokens of a Python text (what Parser/tokenizer.c gives to Lib/tokenize.py).

import re
from token import *
from token import EXACT_TOKEN_TYPES

_name = r'\w+'
_number = (r'(?:0[xX](?:_?[0-9a-fA-F])+|0[bB](?:_?[01])+|0[oO](?:_?[0-7])+|'
           r'(?:(?:[0-9](?:_?[0-9])*\.(?:[0-9](?:_?[0-9])*)?|\.[0-9](?:_?[0-9])*)(?:[eE][-+]?[0-9](?:_?[0-9])*)?|'
           r'[0-9](?:_?[0-9])*[eE][-+]?[0-9](?:_?[0-9])*|[0-9](?:_?[0-9])*)[jJ]?)')
_start = re.compile(r'(?P<number>%s)|(?P<string>(?:[rRbBuUfF]{0,2})(?:\'\'\'|"""|\'|"))|(?P<name>%s)|(?P<op>%s)' % (
    _number, _name, '|'.join(re.escape(t) for t in sorted(EXACT_TOKEN_TYPES, key=len, reverse=True))))


class TokenizerIter:
    def __init__(self, readline, *, encoding=None, extra_tokens=False):
        self._tokens = self._run(readline, encoding, extra_tokens)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._tokens)

    def _run(self, readline, encoding, extra):
        lines = []

        def more():
            try:
                line = readline()
            except StopIteration:
                return False
            if isinstance(line, bytes):
                line = line.decode(encoding or 'utf-8')
            if not line:
                return False
            lines.append(line)
            return True

        def wrong(text, row, col):
            line = lines[row - 1] if row <= len(lines) else ''
            return SyntaxError(text, ('<string>', row, col, line, row, col))
        indents = [0]
        depth = []
        row = 0
        joined = False
        ended = True
        while True:
            if not more():
                break
            row += 1
            line = lines[row - 1]
            at = 0
            if not depth and not joined:
                while at < len(line) and line[at] in ' \t\f':
                    at += 1
                rest = line[at:]
                if not rest.strip('\r\n') or rest[0] == '#':
                    if extra:
                        body = rest.rstrip('\r\n')
                        if body:
                            yield COMMENT, body, (row, at), (row, at + len(body)), line
                        end = rest[len(body):]
                        if end or body:
                            yield NL, end, (row, at + len(body)), (row, at + len(body) + (len(end) or 1)), line
                    continue
                column = 0
                for c in line[:at]:
                    column = column // 8 * 8 + 8 if c == '\t' else 0 if c == '\f' else column + 1
                if column > indents[-1]:
                    indents.append(column)
                    yield INDENT, line[:at], (row, 0), (row, at), line
                while column < indents[-1]:
                    if column not in indents:
                        raise IndentationError('unindent does not match any outer indentation level',
                                               ('<string>', row, at + 1, line, row, at + 1))
                    indents.pop()
                    yield DEDENT, '', (row, at), (row, at), line
            joined = False
            while at < len(line):
                c = line[at]
                if c in ' \t\f':
                    at += 1
                    continue
                if c in '\r\n':
                    end = line[at:]
                    if extra or not depth:
                        yield NL if depth else NEWLINE, end if extra else '', (row, at), (row, at + len(end)), line
                    ended = True
                    at = len(line)
                    break
                if c == '#':
                    body = line[at:].rstrip('\r\n')
                    if extra:
                        yield COMMENT, body, (row, at), (row, at + len(body)), line
                    at += len(body)
                    continue
                if c == '\\' and line[at + 1:] in ('\n', '\r\n'):
                    joined = True
                    break
                m = _start.match(line, at)
                if m is None:
                    raise wrong('invalid non-printable character U+%04X' % ord(c) if not c.isprintable() else
                                'unexpected character after line continuation character' if c == '\\' else
                                "invalid character '%s' (U+%04X)" % (c, ord(c)) if ord(c) > 127 else 'invalid syntax',
                                row, at + 1)
                ended = False
                text = m.group()
                kind = m.lastgroup
                start = (row, at)
                if kind == 'string':
                    quote = text.lstrip('rRbBuUfF')
                    k = m.end()
                    first = row
                    parts = []
                    line0 = line
                    while True:
                        while k < len(line) and not line.startswith(quote, k):
                            k += 2 if line[k] == '\\' else 1
                        if k < len(line) and (len(quote) == 3 or '\n' not in line[m.end() if not parts else 0:k]):
                            break
                        if len(quote) == 1 and not (line.rstrip('\r\n').endswith('\\') and k >= len(line)):
                            raise wrong('unterminated string literal (detected at line %d)' % row, first, start[1] + 1)
                        parts.append(line[at:])
                        if not more():
                            raise wrong('unterminated triple-quoted string literal (detected at line %d)' % row,
                                        first, start[1] + 1)
                        row += 1
                        line = lines[row - 1]
                        line0 += line
                        at = k = 0
                    k += len(quote)
                    yield STRING, ''.join(parts) + line[at:k], start, (row, k), line0
                    at = k
                    continue
                at = m.end()
                if kind == 'op':
                    if text in '([{':
                        depth.append((text, row, start[1]))
                    elif text in ')]}':
                        if not depth:
                            raise wrong("unmatched '%s'" % text, row, at)
                        if depth[-1][0] + text not in ('()', '[]', '{}'):
                            raise wrong("closing parenthesis '%s' does not match opening parenthesis '%s'"
                                        % (text, depth[-1][0]), row, at)
                        depth.pop()
                    yield OP if extra else EXACT_TOKEN_TYPES[text], text, start, (row, at), line
                else:
                    yield NUMBER if kind == 'number' else NAME, text, start, (row, at), line
        if depth:
            raise wrong("'%s' was never closed" % depth[-1][0], depth[-1][1], depth[-1][2] + 1)
        if joined:
            raise wrong('unexpected EOF while parsing', row, 1)
        if not ended:
            n = len(lines[-1])
            yield NEWLINE, '', (row, n), (row, n + 1), lines[-1] if not extra else ''
        for _ in indents[1:]:
            yield DEDENT, '', (row + 1, 0), (row + 1, 0), ''
        yield ENDMARKER, '', (row + 1, 0), (row + 1, 0), ''
