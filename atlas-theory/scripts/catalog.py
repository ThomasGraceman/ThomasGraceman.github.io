"""Catalogue normalization, evidence typing, deduplication and build helpers."""
import re, json, hashlib, datetime as dt
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TOPICS={
 'Flows & optimization':r'\b(flow|flows|circulation|linear programming|optimization|optimisation|matching|submodular|transport|cut|cuts)\b',
 'Dynamic graphs':r'\b(dynamic|decremental|incremental|fully dynamic|dynamic graph|update time)\b',
 'Distances & sparsification':r'\b(shortest path|shortest paths|distance oracle|spanner|spanners|hopset|hopsets|sparsifier|sparsifiers|sparsification|effective resistance|diameter)\b',
 'Matrix multiplication':r'\b(matrix multiplication|tensor rank|matrix exponent|strassen)\b',
 'Geometry':r'\b(geometry|geometric|enclosing ball|nearest neighbor|nearest neighbour|convex hull|euclidean|voronoi)\b',
 'Complexity & lower bounds':r'\b(complexity|lower bound|lower bounds|fine-grained|3sum|seth|np-hard|circuit|hardness|parameterized|parameterised)\b',
 'AI & formal proofs':r'\b(lean ?4|theorem prov|theorem proving|theorem prover|formal proof|formalization|formalisation|alphaproof|alphaevolve|alphatensor|algorithm discovery|autoformalization|proof assistant|leandojo|leanagent)\b',
 'Streaming & sublinear':r'\b(streaming|sublinear|sketching|property testing|sampling)\b',
 'Distributed & parallel':r'\b(distributed|parallel|congest|massively parallel|pram)\b',
 'Randomized & approximation':r'\b(randomized|randomised|randomization|approximation|approximate|derandomization|derandomisation|monte carlo|las vegas)\b',
 'Data structures':r'\b(data structure|data structures|range query|range queries|dictionary|cell probe|cell-probe)\b',
 'Quantum & information':r'\b(quantum|communication complexity|information theory|coding theory)\b',
 'Online & games':r'\b(online algorithm|competitive ratio|game theory|mechanism design|bandit)\b',
 'Graph algorithms':r'\b(graph|graphs|connectivity|treewidth|coloring|colouring|independent set|clique)\b'}
def read(p,default=None):
 return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default
def write(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def norm(s):return re.sub(r'[^a-z0-9]+','',str(s).lower())
def aid(s):
 m=re.search(r'(?:arxiv\.org/(?:abs|pdf|html)/|arxiv:|^)(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v\d+)?',str(s),re.I)
 return m.group(1).lower() if m else ''
def doi(s):
 m=re.search(r'10\.\d{4,9}/\S+',str(s),re.I)
 return m.group(0).lower().rstrip('.,;') if m else ''
def uid(prefix,s):return prefix+':'+hashlib.sha256(s.encode()).hexdigest()[:20]
def tags(title,abstract='',area=''):
 text=title+' '+abstract[:1600]+' '+area
 return [k for k,p in TOPICS.items() if re.search(p,text,re.I)] or ['Other theory']
def clean(s):return ' '.join(str(s or '').split())
def bound_candidates(abstract):
 # A sentence with complexity syntax is a review lead, never a certified bound.
 if not abstract:return []
 lines=re.split(r'(?<=[.!?])\s+(?=[A-Z])',abstract)
 pattern=r'(?:\\widetilde\s*\{?O|\\tilde\s*\{?O|\b[OoΘΩ]\s*\(|\\(?:mathcal\{O\}|Omega|Theta)|\^\{1\+o\(1\)\}|\balmost[- ]linear\b|\bpolylogarithmic\b|\bnear[- ]linear\b|\bsubquadratic\b)'
 return [s[:800] for s in lines if re.search(pattern,s)][:4]
def make(**p):
 p.setdefault('abstract','');p.setdefault('authors',[]);p.setdefault('year',0);p.setdefault('date','');p.setdefault('sources',[]);p.setdefault('links',{});p.setdefault('refs',[]);p.setdefault('claims',[]);p.setdefault('lean','Unknown');p.setdefault('leanNote','No formalization evidence recorded.');p.setdefault('repos',[]);p.setdefault('venue','');p.setdefault('type','Paper');p.setdefault('review','Metadata only');p.setdefault('citationCount',None);p.setdefault('deps',[]);p.setdefault('ids',{});p.setdefault('topics',tags(p['title'],p['abstract']+' '+ ' '.join(str(c.get('statement','')) for c in p['claims']),p.get('area','')));p.setdefault('candidates',bound_candidates(p['abstract']));return p

def original():
 out=[]
 for x in read(ROOT/'data/original-curated.json',[]):
  a=aid(x['paper']);d=doi(x['paper']);ids={k:v for k,v in [('arxiv',a),('doi',d)] if v}; repos=[x['repo']] if x.get('repo') else []
  out.append(make(id=x['id'],title=x['title'],authors=[x['authors']],year=x['year'],area=x['area'],type=x['type'],ids=ids,links={'paper':x['paper']},sources=['Original catalogue'],review='Inherited annotation — review required',claims=[{'bound':x['bound'],'statement':x['claim'],'model':x['model'],'source':x['paper'],'status':'Inherited author claim; not independently verified'}],lean=x['lean'],leanNote=x['leanNote']+' Inherited annotation; not independently checked.',repos=repos,deps=[{'target':d['id'],'kind':'Annotated relationship','label':d.get('kind','Related work'),'evidence':d.get('why',''),'url':d.get('url',x['paper'])} for d in x['deps']]))
 return out

def identities(p):
 return [p['id']]+[k+':'+v.lower() for k,v in p['ids'].items() if v]

def merge(a,b):
 for k in ('sources','repos','topics','refs','candidates'):
  a[k]=list(dict.fromkeys(a.get(k,[])+b.get(k,[])))
 for k in ('ids','links'):
  a[k]={**b.get(k,{}),**a.get(k,{})}
 for k in ('abstract','venue','date','authors'):
  if not a.get(k) or (k=='abstract' and len(b.get(k,''))>len(a.get(k,''))):a[k]=b.get(k,a.get(k))
 if b.get('citationCount') is not None:a['citationCount']=b['citationCount']
 if not a.get('year'):a['year']=b.get('year',0)
 if not a['claims'] and b.get('claims'):a['claims']=b['claims'];a['review']=b['review']
 if a['lean']=='Unknown' and b['lean']!='Unknown':a['lean']=b['lean'];a['leanNote']=b['leanNote']
 for dep in b.get('deps',[]):
  if dep not in a['deps']:a['deps'].append(dep)
 if a.get('abstract'):a['candidates']=bound_candidates(a['abstract'])
 return a

def combine(records):
 # Prefer stable original IDs. Exact normalized title + publication year is a fallback;
 # don't merge title-only matches if authors conflict or identifiers conflict.
 by={}; alias={}; titles={}; redirect={}; order={}
 for p in records:
  ids=identities(p); title=(norm(p['title']),p['year']); matches={alias[i] for i in ids if i in alias}
  if not matches and len(title[0])>25 and title in titles:
   old=by[titles[title]]; aa=norm(' '.join(old['authors']));bb=norm(' '.join(p['authors']));
   if aa and bb and (aa[:12] in bb or bb[:12] in aa) and not any(k in old['ids'] and old['ids'][k]!=v for k,v in p['ids'].items() if k in ('arxiv','doi')):matches.add(old['id'])
  if matches:
   first=min(matches,key=lambda k:order[k]); target=by[first]
   for other in matches-{first}:
    merge(target,by.pop(other));redirect[other]=first
    for k,v in list(alias.items()):
     if v==other:alias[k]=first
    for k,v in list(titles.items()):
     if v==other:titles[k]=first
   merge(target,p);redirect[p['id']]=first
  else:first=p['id'];by[first]=p;order[first]=len(order)
  for i in identities(by[first])+ids:alias[i]=first
  titles[title]=first
 for p in by.values():
  for dep in p['deps']:
   d=dep['target'];seen=set()
   while d in redirect and redirect[d]!=d and d not in seen:seen.add(d);d=redirect[d]
   dep['target']=d
 return list(by.values())

def build_catalog():
 original_records=original(); seeds=[make(**p) for p in read(ROOT/'data/seed.json',[])]; discovered=[make(**p) for p in read(ROOT/'data/archive.json',[])];
 records=combine(original_records+seeds+discovered); alias={i:p['id'] for p in records for i in identities(p)}; edges=[];seen=set()
 for p in records:
  for d in p['deps']:
   if d['target'] in alias and alias[d['target']]!=p['id']:
    edges.append({'from':p['id'],'to':alias[d['target']],**{k:v for k,v in d.items() if k!='target'}})
  for ref in p['refs']:
   if ref in alias and alias[ref]!=p['id']:
    edges.append({'from':p['id'],'to':alias[ref],'kind':'Citation','label':'Cites','evidence':'Bibliographic reference from OpenAlex or Semantic Scholar. Not proof of a technical dependency.','url':p['links'].get('openalex',p['links'].get('paper',''))})
 result=[]
 for e in edges:
  key=(e['from'],e['to'],e['kind'])
  if key not in seen:seen.add(key);result.append(e)
 records.sort(key=lambda p:(p.get('date') or str(p['year']),p['title']),reverse=True)
 return {'schema':3,'problems':read(ROOT/'data/problems.json',{}),'papers':records,'edges':result,'status':read(ROOT/'data/status.json',{'runs':[],'note':'No automated collection has run yet.'}),'config':read(ROOT/'data/config.json'), 'topics':list(TOPICS)+['Other theory']}
