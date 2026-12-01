content = open('test_script_decoded.js', encoding='utf-8').read()
i = 0
depth = 0
n = len(content)
in_str = None
escaped = False
line_num = 1
BACKTICK = '`'
BACKSLASH = '\\'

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
        depth += 1
    elif c == ')':
        depth -= 1
        if depth < 0:
            print(f'Extra ) at line {line_num}, depth went to {depth}')
            print(repr(content[max(0,i-100):i+50]))
            break
    i += 1

print(f'Final paren depth: {depth} at line {line_num}')
if depth > 0:
    print(f'WARNING: {depth} unclosed ( parentheses')
