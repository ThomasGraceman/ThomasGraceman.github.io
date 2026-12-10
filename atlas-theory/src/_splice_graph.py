from pathlib import Path
root = Path(__file__).resolve().parent
s = (root / 'app.js').read_text(encoding='utf-8')
new_fn = (root / '_make_graph.js').read_text(encoding='utf-8').strip() + '\n'

old_gf = "gf={topic:'',kind:'all',layout:'force',limit:45,focus:'',labels:true,q:'',neighbors:false,year:0}"
new_gf = "gf={topic:'',kind:'all',layout:'force',limit:45,focus:'',labels:true,q:'',neighbors:false,year:0,physics:true}"
assert s.count(old_gf) >= 1, s.count(old_gf)
s = s.replace(old_gf, new_gf)

old_desc = 'Explore relationships between papers. Drag nodes, pan, zoom, switch layouts and inspect the evidence behind every edge.'
new_desc = 'Drag to pin a paper, hover to light up its neighbourhood, double-click to isolate it, and scroll to zoom. Live physics keeps the layout moving until you pause it.'
assert old_desc in s
s = s.replace(old_desc, new_desc)

old_tools = "${btn('＋','zoom','1.25')}${btn('−','zoom','0.8')}${btn('Fit','fit')}${btn('Fullscreen','graphfull')}${btn('Export SVG','graphsvg')}${btn('Labels','labels','',gf.labels?'selected':'')}"
new_tools = "${btn('＋','zoom','1.25')}${btn('−','zoom','0.8')}${btn('Fit','fit')}${btn(gf.physics?'Pause':'Play','physics','',gf.physics?'selected':'')}${btn('Unpin','unpin')}${btn('Fullscreen','graphfull')}${btn('Export SVG','graphsvg')}${btn('Labels','labels','',gf.labels?'selected':'')}"
assert old_tools in s
s = s.replace(old_tools, new_tools)

old_svg = '</svg><div class="graph-foot">'
new_svg = '</svg><div id="graphTip" class="graph-tip" hidden></div><p class="graph-hint">Hover a node · drag to pin · double-click to isolate · scroll to zoom · drag the canvas to pan</p><div class="graph-foot">'
assert old_svg in s
s = s.replace(old_svg, new_svg)

start = s.find('function makeGraph(){')
end = s.find('function inspectNode(')
assert start >= 0 and end > start, (start, end)
s = s[:start] + new_fn + s[end:]

old_reset = "case'graphreset':graphOptions={depth:2,direction:'both',from:0,to:9999,rank:'connected',isolate:true,pathStart:'',pathEnd:''};gf={topic:'',kind:'all',layout:'force',limit:45,focus:'',labels:true,q:'',neighbors:false,year:0,physics:true};render();break;"
new_reset = "case'graphreset':graphOptions={depth:2,direction:'both',from:0,to:9999,rank:'connected',isolate:true,pathStart:'',pathEnd:''};gf={topic:'',kind:'all',layout:'force',limit:45,focus:'',labels:true,q:'',neighbors:false,year:0,physics:true};render();break;case'physics':scene?.setPhysics(!gf.physics);break;case'unpin':scene?.unpin();break;"
assert old_reset in s
s = s.replace(old_reset, new_reset)

(root / 'app.js').write_text(s, encoding='utf-8')
print('patched', (root / 'app.js').stat().st_size)
