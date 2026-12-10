from catalog import *
import shutil
out=ROOT/'public';out.mkdir(exist_ok=True)
data=build_catalog(); news=read(ROOT/'data/news.json',{'items':[],'feeds':[]}); starters=read(ROOT/'data/news-seed.json',{'items':[]}); news['items']=sorted({x['url']:x for x in starters['items']+news['items']}.values(),key=lambda x:x.get('date',''),reverse=True); data['news']=news;template=(ROOT/'src/index.html').read_text(encoding='utf-8');css=(ROOT/'src/style.css').read_text(encoding='utf-8');js=(ROOT/'src/app.js').read_text(encoding='utf-8'); js=js.replace('function render(){',(ROOT/'src/discovery-map.js').read_text(encoding='utf-8')+'\nfunction render(){',1);payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
html=template.replace('/*__STYLE__*/',css).replace('/*__DATA__*/',payload).replace('/*__SCRIPT__*/',js)
(out/'index.html').write_text(html,encoding='utf-8');(out/'.nojekyll').touch();write(out/'catalog.json',data)
(ROOT/'index.html').write_text(html,encoding='utf-8');write(ROOT/'catalog.json',data)
print(f'Built {len(data["papers"])} papers, {len(data["edges"])} edges')
