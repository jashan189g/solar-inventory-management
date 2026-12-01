"""Narrow binary search within lines 1200-1250."""
import html, subprocess

with open('templates/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

idx_start = c.rfind('<script>')
idx_end = c.rfind('</script>')
script = c[idx_start+8:idx_end]
lines = script.split('\n')
total = len(lines)
print(f"Total lines: {total}")

def test_lines(lo, hi, label=''):
    chunk = '\n'.join(lines[lo:hi])
    test = f"(function(){{\n{chunk}\n}});"
    with open('_test_chunk.js', 'w', encoding='utf-8') as f:
        f.write(test)
    result = subprocess.run(['node', '-c', '_test_chunk.js'], capture_output=True, text=True)
    ok = result.returncode == 0
    err_line = ''
    if not ok and result.stderr:
        import re
        m = re.search(r':(\d+)\n', result.stderr)
        if m:
            err_line = f" (node says line {m.group(1)} of chunk)"
    print(f"  Lines {lo}-{hi} {label}: {'OK' if ok else 'ERROR' + err_line}")
    return ok

# Fine-grained search in 1200-1250
for lo in range(1200, 1252, 5):
    hi = min(lo + 5, 1252)
    ok = test_lines(lo, hi)
    if not ok:
        print(f"\nBroken 5-line window: {lo}-{hi}")
        for i, l in enumerate(lines[lo:hi], lo+1):
            print(f"  {i}: {l}")
        break
