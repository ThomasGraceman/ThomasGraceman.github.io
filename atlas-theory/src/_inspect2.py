from pathlib import Path
s = Path(__file__).with_name('app.js').read_text(encoding='utf-8')
out = Path(__file__).with_name('_inspect.txt')
i = s.find("case'graphreset'")
out.write_text('idx %s\n%s' % (i, s[i:i+250] if i>=0 else 'NOT FOUND'), encoding='utf-8')
print(i)
