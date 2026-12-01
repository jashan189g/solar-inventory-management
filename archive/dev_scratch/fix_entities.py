content = open('templates/index.html', 'r', encoding='utf-8').read()

idx_start = content.rfind('<script>')
idx_end = content.rfind('</script>')

before = content[:idx_start+8]
script = content[idx_start+8:idx_end]
after = content[idx_end:]

gt_count = script.count('&gt;')
lt_count = script.count('&lt;')
amp_count = script.count('&amp;')
print(f'Before: &gt;={gt_count}, &lt;={lt_count}, &amp;={amp_count}')

script_fixed = script
script_fixed = script_fixed.replace('&gt;', '>')
script_fixed = script_fixed.replace('&lt;', '<')
script_fixed = script_fixed.replace('&amp;', '&')
script_fixed = script_fixed.replace('&quot;', '"')
script_fixed = script_fixed.replace('&#39;', "'")
script_fixed = script_fixed.replace('&#10;', '\n')

print(f'After fix: &gt;={script_fixed.count("&gt;")} remaining')

content_fixed = before + script_fixed + after
with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content_fixed)
print('Saved successfully.')
