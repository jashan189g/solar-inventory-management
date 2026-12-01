"""Proper brace counter that handles regex literals."""
import re

content = open('test_raw.js', encoding='utf-8').read()

# We can remove all strings, comments, and regex literals to easily count braces.
# This regex removes:
# 1. Block comments /* ... */
# 2. Line comments // ...
# 3. Strings "..." and '...'
# 4. Template literals `...`
# 5. Regex literals /.../g (heuristically)

# A more bulletproof way: use a small JS script and acorn's tokenizer!
