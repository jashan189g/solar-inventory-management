content = open('test_script_decoded.js', encoding='utf-8').read()
i = 0
n = len(content)
in_str = None
escaped = False
line_num = 1
BACKTICK = '`'
BACKSLASH = '\\'
open_parens = []  # stack of (line_num, pos)

while i < n:
    c = content[i]
    if c == '\n': line_num += 1

    if escaped:
        escaped = False
        i += 1
        continue

    if in_str:
        if c == BACKSLASH:
            escaped = True
        elif c == in_str:
            in_str = None
        i += 1
        continue

    if c == BACKTICK:
        in_str = BACKTICK
        i += 1
        continue
    if c in ('"', "'"):
        in_str = c
        i += 1
        continue

    if content[i:i+2] == '//':
        while i < n and content[i] != '\n':
            i += 1
        continue

    if content[i:i+2] == '/*':
        i += 2
        while i < n-1 and content[i:i+2] != '*/':
            i += 1
        i += 2
        continue

    if c == '(':
        open_parens.append((line_num, i))
    elif c == ')':
        if open_parens:
            open_parens.pop()
    i += 1

print(f'Unclosed parens: {len(open_parens)}')
for ln, pos in open_parens:
    snippet = content[max(0,pos-60):pos+60].replace('\n', ' ')
    print(f'  Line {ln}: ...{snippet}...')
