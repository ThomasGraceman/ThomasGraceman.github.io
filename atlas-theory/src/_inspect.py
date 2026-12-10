from pathlib import Path
s = Path(__file__).with_name('app.js').read_text(encoding='utf-8')
out = Path(__file__).with_name('_inspect.txt')
chunks = []
i = s.find('graphreset')
chunks.append('GRAPHRESET idx %s\n%s' % (i, s[max(0,i-40):i+240]))
i = s.find("gf={topic")
chunks.append('\nGF idx %s\n%s' % (i, s[i:i+160]))
chunks.append('\nmakeGraph %s inspectNode %s' % (s.find('function makeGraph(){'), s.find('function inspectNode(')))
i = s.find("id==='gl'")
chunks.append('\nGL idx %s\n%s' % (i, s[max(0,i-30):i+240]))
chunks.append('\ndesc %s fit %s plus %s' % ('Drag nodes, pan, zoom' in s, "btn('Fit','fit')" in s, "btn('" in s))
out.write_text('\n'.join(chunks), encoding='utf-8')
print('wrote', out)
