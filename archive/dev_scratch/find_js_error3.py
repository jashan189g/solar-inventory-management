"""Proper binary search wrapping chunks as object methods."""
import html, subprocess, re

with open('templates/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

idx_start = c.rfind('<script>')
idx_end = c.rfind('</script>')
script = c[idx_start+8:idx_end]
lines = script.split('\n')
total = len(lines)
print(f"Total lines: {total}")

def test_lines(lo, hi):
    chunk = '\n'.join(lines[lo:hi])
    # Wrap as part of Vue createApp methods object
    test = f"const Vue = {{ createApp: (x) => x }};\ncreateApp({{\n    methods: {{\n{chunk}\n        _dummy() {{}}\n    }}\n}});\n"
    with open('_test_chunk.js', 'w', encoding='utf-8') as f:
        f.write(test)
    result = subprocess.run(['node', '-c', '_test_chunk.js'], capture_output=True, text=True)
    ok = result.returncode == 0
    chunk_line = ''
    if not ok and result.stderr:
        m = re.search(r':(\d+)\n', result.stderr)
        if m:
            chunk_line = f" (chunk line {m.group(1)}, file line ~{lo + int(m.group(1)) - 4})"
    return ok, chunk_line

# First confirm the full file is broken
ok, err = test_lines(0, total)
print(f"Full file: {'OK' if ok else 'ERROR' + err}")

# Binary search
lo_start, hi_start = 0, total
step = 100
for lo in range(0, total, step):
    hi = min(lo + step, total)
    ok, err = test_lines(lo, hi)
    if not ok:
        print(f"\nBroken in lines {lo}-{hi}{err}")
        # Fine search in that window
        for lo2 in range(lo, hi, 10):
            hi2 = min(lo2 + 10, hi)
            ok2, err2 = test_lines(lo2, hi2)
            if not ok2:
                print(f"  Narrow: lines {lo2}-{hi2}{err2}")
                # Even finer
                for lo3 in range(lo2, hi2, 2):
                    hi3 = min(lo3 + 2, hi2)
                    ok3, err3 = test_lines(lo3, hi3)
                    if not ok3:
                        print(f"    Specific lines {lo3}-{hi3}{err3}:")
                        for i, l in enumerate(lines[lo3:hi3], lo3+1):
                            print(f"      {i}: {repr(l)}")
                break
        break
else:
    print("No broken section found! File may be OK.")
