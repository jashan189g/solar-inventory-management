"""Binary search the broken JS region."""
import html, subprocess, sys

with open('templates/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

idx_start = c.rfind('<script>')
idx_end = c.rfind('</script>')
script = html.unescape(c[idx_start+8:idx_end])
lines = script.split('\n')
total = len(lines)
print(f"Total lines: {total}")

def test_range(lo, hi):
    """Test lines lo..hi (0-indexed) by wrapping in a valid JS closure."""
    chunk = '\n'.join(lines[lo:hi])
    # Wrap so it's parseable standalone
    test = f"(function(){{\n{chunk}\n}});"
    with open('_test_chunk.js', 'w', encoding='utf-8') as f:
        f.write(test)
    result = subprocess.run(['node', '-c', '_test_chunk.js'], capture_output=True, text=True)
    return result.returncode == 0, result.stderr.strip()

# We know lines 0-1200 are OK. Search in 1200-total
lo, hi = 1200, total
# Binary search: find first line that breaks it
print(f"Searching in range {lo}-{hi}")
for step_lo in range(lo, hi, 50):
    step_hi = min(step_lo + 50, hi)
    ok, err = test_range(step_lo, step_hi)
    print(f"  Lines {step_lo}-{step_hi}: {'OK' if ok else 'ERROR'}")
    if not ok:
        # Found the broken 50-line window, print those lines
        print(f"\n=== BROKEN REGION lines {step_lo}-{step_hi} ===")
        for i, l in enumerate(lines[step_lo:step_hi], step_lo+1):
            print(f"{i:4d}: {l}")
        break
