"""Find the structural brace mismatch in the Vue createApp structure."""
content = open('test_raw.js', encoding='utf-8').read()
lines = content.split('\n')

# Track depth and find createApp structure
in_str = None
escaped = False
depth = 0
BACKSLASH = chr(92)
BACKTICK = chr(96)

# Track what each depth level opened
stack = []  # (line_num, char, depth)

for line_idx, line in enumerate(lines, 1):
    for col, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        
        if in_str is not None:
            if ch == BACKSLASH:
                escaped = True
            elif ch == in_str:
                in_str = None
            continue
        
        if ch == BACKTICK:
            in_str = BACKTICK
            continue
        if ch in ('"', "'"):
            in_str = ch
            continue
        
        if ch == '{':
            depth += 1
            stack.append((line_idx, depth, line.strip()[:50]))
        elif ch == '}':
            depth -= 1
            if stack:
                stack.pop()
    
    # Skip line comments after processing (rough)
    # (Not doing comment tracking for simplicity)

print(f"Final brace depth: {depth}")
print(f"Stack remaining ({len(stack)} unclosed):")
for ln, d, ctx in stack[-10:]:
    print(f"  Line {ln} depth {d}: {ctx}")

# Also print the last 10 lines of the file
print("\nLast 10 lines:")
for i, l in enumerate(lines[-10:], len(lines)-9):
    print(f"  {i}: {l}")
