"""Evidence-first extraction. No LLM, no proof verification, no arbitrary code execution."""
import argparse, hashlib, re, time, urllib.request, urllib.error, json, os, datetime as dt
from html.parser import HTMLParser
from catalog import ROOT, read, write, now, aid, build_catalog

VERSION=2
FAMILIES={
 'Dynamic spanners':r'\b(?:dynamic|incremental|decremental)\b.{0,100}\bspanners?\b|\bspanners?\b.{0,100}\b(?:dynamic|incremental|decremental)\b',
 'Shortest paths / distance oracles':r'\b(?:shortest paths?|distance oracles?|all-pairs distances|APSP|SSSP)\b',
 'Hopsets / emulators':r'\b(?:hopsets?|emulators?)\b',
 'Sparsifiers / effective resistance':r'\b(?:sparsifiers?|sparsification|effective resistance)\b',
 'Network flows':r'\b(?:max(?:imum)?[- ]?flow|min(?:imum)?[- ]cost flow|network flows?|circulation problem|transshipment)\b',
 'Graph cuts':r'\b(?:min(?:imum)?[- ]cuts?|cut sparsif\w+|edge connectivity|graph cuts?)\b',
 'Expander / graph decomposition':r'\b(?:expander decomposition|low[- ]diameter decomposition|router decomposition|j[- ]tree decomposition)\b',
 'Matching':r'\b(?:maximum matching|dynamic matching|bipartite matching|weighted matching)\b',
 'Graph colouring':r'\b(?:graph colou?ring|dynamic colou?ring|vertex colou?ring)\b',
 'Matrix multiplication':r'\b(?:matrix multiplication|tensor rank)\b',
 'Complexity / lower bounds':r'\b(?:fine[- ]grained complexity|communication complexity|circuit complexity|SETH|ETH|3SUM|conditional lower bound)\b',
 'Formal reasoning / algorithm discovery':r'\b(?:theorem prov\w+|Lean 4|proof assistant|algorithm discovery|autoformalization|autoformalisation|AlphaEvolve|AlphaProof)\b',
 'Data structures':r'\b(?:data structures?|cell[- ]probe|range query|dynamic dictionary)\b',
 'Combinatorial optimization':r'\b(?:submodular optimization|linear programming|combinatorial optimization|approximation algorithm)\b',
 'Parameterized algorithms':r'\b(?:parameterized complexity|parameterised complexity|fixed[- ]parameter|kernelization)\b',
 'Streaming / sublinear':r'\b(?:streaming algorithms?|sublinear algorithms?|property testing)\b',
 'Computational geometry':r'\b(?:computational geometry|convex hull|nearest neighbou?r|minimum enclosing ball)\b',
 'Distributed / parallel algorithms':r'\b(?:distributed algorithms?|parallel algorithms?|CONGEST|PRAM)\b',
 'Quantum algorithms':r'\b(?:quantum algorithms?|quantum query complexity)\b'}
MODELS={'updates':{'Fully dynamic':r'fully[- ]dynamic|edge insertions? and deletions?','Decremental':r'decremental|deletion[- ]only','Incremental':r'incremental|insertion[- ]only','Static':r'\bstatic\b'},'direction':{'Undirected':r'\bundirected\b','Directed':r'(?<!un)\bdirected\b'},'weights':{'Unweighted':r'\bunweighted\b','Weighted':r'(?<!un)\bweighted\b','Integral':r'integer (?:edge |arc )?(?:lengths?|weights?|capacities)|integral (?:edge |arc )?(?:lengths?|weights?|capacities)'},'adversary':{'Adaptive':r'adaptive adversar','Oblivious':r'oblivious adversar'},'randomness':{'Deterministic':r'\bdeterministic\b','Randomized':r'\brandomi[sz]ed\b'},'guarantee':{'Worst-case':r'worst[- ]case','Amortized':r'amorti[sz]ed','Expected':r'\bexpect(?:ed|ation)\b','High probability':r'high probability','Total':r'total update time'},'restriction':{'Planar':r'\bplanar\b','Bipartite':r'\bbipartite\b','Simple graph':r'\bsimple graphs?\b'},'machine':{'CONGEST':r'\bCONGEST\b','PRAM':r'\bPRAM\b','Word RAM':r'word[- ]RAM','Cell probe':r'cell[- ]probe','Sequential':r'\bsequential\b'}}
METRICS={'Update time':r'update time|time per update|per[- ]update time|process(?:es)? each update','Query time':r'query time|time per query','Preprocessing':r'preprocessing time|construction time|build time','Space':r'space(?: complexity| usage| bound)?|memory','Stretch':r'\bstretch\b','Size':r'\b(?:edges|spanner size|sparsifier size)\b','Recourse':r'\brecourse\b','Approximation':r'approximation (?:ratio|factor|guarantee)|approximate factor','Running time':r'running time|time complexity|\btime algorithm\b','Rounds':r'\brounds?\b','Work / depth':r'\b(?:work|depth)\b'}
MATH=re.compile(r'\$[^$\n]{1,240}\$|\\\([^\n]{1,240}?\\\)|(?:\\(?:widetilde|tilde|mathcal)\s*\{?O\}?|\b[OΘΩ]|\\(?:Theta|Omega))\s*\(',re.I)
STRONG=re.compile(r'\b(?:theorem|lemma|lower bounds?|upper bounds?|running time|update time|query time|approximation ratio|algorithm that|algorithm for|time complexity|polynomial time|optimal algorithm|proof assistant)\b',re.I)
NOISE=re.compile(r'\b(?:graph neural networks?|traffic prediction|medical imaging|sentiment analysis|image classification|drug discovery|clinical|patient|recommendation systems?)\b',re.I)

def snippet(s,n=200):return ' '.join(str(s).split())[:n]
def sentences(s):return re.split(r'(?<=[.!?])\s+(?=[A-Z])|\n+',s or '')
def formulas(s):
 out=[]
 for m in MATH.finditer(s):
  x=m.group();end=m.end()
  if x.endswith('('):
   depth=1;i=end
   while i<len(s) and i-end<220 and depth:
    depth+=(s[i]=='(')-(s[i]==')');i+=1
   if depth:continue
   x=s[m.start():i]
  if x not in out:out.append(x)
 return out[:8]
def model(s):
 return {k:[label for label,pat in opts.items() if re.search(pat,s,re.I)] for k,opts in MODELS.items()}
def relevance(p):
 title=p['title'][:600];a=p.get('abstract','')[:5000];families=[k for k,v in FAMILIES.items() if re.search(v,title,re.I) or re.search(v,a[:2200],re.I)]
 score=min(4,2*sum(bool(re.search(v,title,re.I)) for v in FAMILIES.values()))+min(3,len(families))+min(3,len(STRONG.findall(a)))+int(any(c in ('cs.DS','cs.CC','cs.DM','cs.CG') for c in p.get('categories',[])))*2-4*bool(NOISE.search(title))
 return max(0,score),families

def extract(s,source,kind,locator=''):
 rows=[]
 for sentence in sentences(s):
  fs=formulas(sentence);ms=[k for k,v in METRICS.items() if re.search(v,sentence,re.I)]
  if not fs or not ms:continue
  # No one-to-one assignment when multiple measures or formulas share a sentence.
  rows.append({'metrics':ms,'formulas':fs,'ambiguous':len(ms)!=1 or len(fs)!=1,'model':model(sentence),'source':source,'locator':locator,'kind':kind,'evidence':snippet(sentence,360),'status':'Candidate — scope and attribution require review'})
  if len(rows)>=8:break
 return rows

def abstract_analysis(p):
 score,families=relevance(p);s=p.get('abstract','')[:8000];source=p.get('links',{}).get('paper','')
 return {'score':score,'families':families,'modelMentions':model(p['title']+' '+s),'claims':extract(s,source,'Abstract'),'fulltext':'Not attempted','dependencies':[],'leanEvidence':[]}

def fingerprint(p):return hashlib.sha256((str(VERSION)+'\0'+p.get('abstract','')+'\0'+str(p.get('links',{}).get('version',''))).encode()).hexdigest()[:20]

class ArxivHTML(HTMLParser):
 """Extract LaTeXML theorem/proof containers, MathML alttext and citation anchors."""
 VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
 def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.blocks=[];self.active=None;self.mathdepth=0;self.skip=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);classes=a.get('class','').split();depth=len(self.stack)
  if tag not in self.VOID:self.stack.append(tag)
  if tag in ('script','style'):self.skip+=1
  if not self.active and any(c.startswith('ltx_theorem') and c not in ('ltx_theorem_title','ltx_theorem_proof') or c=='ltx_proof' for c in classes):
   self.active={'depth':depth,'kind':'Proof' if 'ltx_proof' in classes else 'Theorem','id':a.get('id',''),'parts':[],'refs':[]}
  if self.active:
   if tag=='math':
    self.mathdepth+=1
    if a.get('alttext'):self.active['parts'].append(' $'+a['alttext']+'$ ')
   if tag=='a' and a.get('href','').startswith('#') and any(c in ('ltx_ref','ltx_cite') for c in classes):self.active['refs'].append(a['href'])
   if tag in ('p','div','h1','h2','h3','h4','br'):self.active['parts'].append('\n')
 def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs);self.handle_endtag(tag)
 def handle_endtag(self,tag):
  if tag=='math':self.mathdepth=max(0,self.mathdepth-1)
  if tag in ('script','style'):self.skip=max(0,self.skip-1)
  if tag in self.stack:
   i=len(self.stack)-1-self.stack[::-1].index(tag);self.stack=self.stack[:i]
  if self.active and len(self.stack)<=self.active['depth']:
   a=self.active;self.active=None;a['text']=''.join(a.pop('parts'));self.blocks.append(a)
 def handle_data(self,data):
  if self.active and not self.mathdepth and not self.skip:self.active['parts'].append(data)

def parse_html(raw,source):
 h=ArxivHTML();h.feed(raw);claims=[];deps=[];nodes=[]
 for b in h.blocks:
  loc=b['id'];url=source+('#'+loc if loc else '')
  if b['kind']=='Theorem':
   rows=extract(b['text'],url,'Full-text theorem',loc)
   claims.extend(rows);nodes.append({'id':loc,'kind':'Theorem','label':snippet(b['text'],100),'url':url})
  else:
   # A proof-context mention is not necessarily a premise. Keep it separate from verified edges.
   for ref in dict.fromkeys(b['refs']):
    if ref=='#'+loc:continue
    deps.append({'from':loc or 'proof','to':ref[1:],'kind':'Proof-context reference','url':url,'targetUrl':source+ref,'status':'Unresolved reference — inspect proof'})
 return {'claims':claims[:24],'dependencies':deps[:60],'nodes':nodes[:40],'fulltext':'HTML parsed' if h.blocks else 'HTML available; no theorem markup detected','source':source}

def fetch(url,limit=8_000_000,token=None):
 headers={'User-Agent':'TheoryAtlas/6 (research metadata; bounded extraction)','Accept':'text/html, application/json'}
 if token:headers['Authorization']='Bearer '+token
 with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=20) as r:
  data=r.read(limit+1)
 if len(data)>limit:raise ValueError('Response exceeds size cap')
 return data

def check_lean(p):
 out=[]
 for url in p.get('repos',[])[:1]:
  m=re.fullmatch(r'https://github\.com/([\w.-]+)/([\w.-]+)(?:/.*)?',url)
  if not m:continue
  owner,repo=m.groups();repo=repo.removesuffix('.git');base=f'https://api.github.com/repos/{owner}/{repo}';token=os.getenv('GITHUB_TOKEN')
  try:
   info=json.loads(fetch(base,token=token));branch=info['default_branch'];from urllib.parse import quote
   tree=json.loads(fetch(base+'/git/trees/'+quote(branch,safe='')+'?recursive=1',token=token));paths=[x['path'] for x in tree.get('tree',[]) if x.get('type')=='blob' and x['path'].endswith('.lean')]
   out.append({'url':f'https://github.com/{owner}/{repo}','state':'Lean source files detected' if paths else 'No Lean files in returned tree','paths':paths[:10],'truncated':bool(tree.get('truncated')),'checked':now(),'verified':False})
  except Exception as e:out.append({'url':url,'state':'Repository inspection unavailable: '+type(e).__name__,'verified':False,'checked':now()})
 return out

LEAN_CONTEXT=re.compile(r'\bLean\s*4\b|\bLean\s*3\b|\bLean\s+(?:proof assistant|theorem prover|proofs?|formalization|formalisation|code|library)\b|\b(?:formalized|formalised|formalization|formalisation|verified|proved|checked|proofs?)\s+(?:in|using|with|for)\s+Lean\b|\b(?:Mathlib|LeanDojo|LeanAgent|LeanCopilot|LeanSearch)\b',re.I)
FORMAL_TOOL=re.compile(r'\b(?:theorem provers?|proof[- ]generation|proof search|autoformalization|autoformalisation|proof assistant|benchmark|LeanDojo|LeanAgent|AlphaProof|DeepSeek-Prover|Goedel-Prover|PutnamBench)\b',re.I)
AI_ALGO=re.compile(r'\b(?:AlphaEvolve|AlphaTensor|algorithm discovery|automated algorithm design|AI[- ]assisted (?:algorithm|mathematical|proof)|neural theorem proving|automated theorem proving)\b',re.I)
FORMAL_CLAIM=re.compile(r'\b(?:machine[- ](?:checked|verified)|formal(?:ly)?[- ](?:verified|checked|proved)|formaliz(?:ed|ation)|formalis(?:ed|ation)|Lean[- ]verified)\b',re.I)
def lean_classification(p,a):
 text=p['title']+' '+p.get('abstract','')[:6000];repos=p.get('repos',[]); old=p.get('lean','Unknown'); context=LEAN_CONTEXT.search(text); ai=AI_ALGO.search(text); tool=FORMAL_TOOL.search(text); claim=FORMAL_CLAIM.search(text); files=[x for x in a.get('leanEvidence',[]) if x.get('paths')]; direct=[u for u in repos if re.search(r'/blob/[^?#]+\.lean(?:[?#]|$)',u,re.I)]
 if old=='Theorem linked' and direct:kind='Linked theorem artifact';reason='Inherited theorem-to-file annotation; statement and compilation not independently audited.'
 elif old=='Lean tooling' or (tool and context):kind='Lean tooling / benchmark';reason='Proof tool or benchmark; not evidence that a specific algorithm theorem is verified.'
 elif files:kind='Lean source tree detected';reason='Repository tree contains .lean files; theorem coverage and compilation unknown.'
 elif direct:kind='Linked Lean source file';reason='Direct .lean file link; file not inspected.'
 elif context and (claim or re.search(r'\b(?:verified|proved|checked) (?:in|using|with) Lean\b',text,re.I)):kind='Author-reported formalisation';reason='Author text describes formalisation; no independently checked proof artifact.'
 elif context:kind='Lean mention';reason='Explicit Lean context; no theorem-to-artifact evidence.'
 elif ai or (tool and re.search(r'theorem prov|proof assistant|proof[- ]generation|autoformali|proof search',text,re.I)):kind='AI / proof research';reason='Research on algorithm discovery or proof methods; Lean status unknown.'
 else:kind='Unknown';reason='No specific Lean evidence identified.'
 return {'kind':kind,'reason':reason,'source':p.get('links',{}).get('paper',''),'repos':repos[:8],'directFiles':direct,'verified':False,'evidence':snippet(next((v for v in sentences(text) if LEAN_CONTEXT.search(v) or AI_ALGO.search(v)),''),260)}

def attach(data,cache,metadata=None,review=None):
 from metadata import fingerprint as metadata_fingerprint, materialise
 metadata=metadata or {};review=review or {}
 cached=metadata.get("papers",{})
 rows=cache.get('papers',{});counts={'papers':len(data['papers']),'abstractCandidates':0,'fulltextParsed':0,'fulltextCandidates':0,'proofReferences':0,'highRelevance':0,'leanRepositories':0}
 for p in data['papers']:
  saved=cached.get(p['id'],{});a=dict(saved['analysis']) if saved.get('fingerprint')==metadata_fingerprint(p) and 'analysis' in saved else materialise(p,review);old=rows.get(p['id'],{})
  if old.get('fingerprint')==fingerprint(p):
   a['fulltext']=old.get('fulltext','Not attempted');a['fulltextClaims']=old.get('claims',[]);a['dependencies']=old.get('dependencies',[]);a['nodes']=old.get('nodes',[]);a['leanEvidence']=old.get('leanEvidence',[]);a['source']=old.get('source','');a['checked']=old.get('checked','')
  counts['abstractCandidates']+=bool(a['claims']);counts['fulltextParsed']+=a['fulltext']=='HTML parsed';counts['fulltextCandidates']+=len(a.get('fulltextClaims',[]));counts['proofReferences']+=len(a['dependencies']);counts['highRelevance']+=a['score']>=6;counts['leanRepositories']+=any(x.get('paths') for x in a['leanEvidence']);a['formalisation']=lean_classification(p,a);p['analysis']=a
 data['intelligence']={'version':VERSION,'counts':counts,'families':list(FAMILIES),'lastRun':cache.get('lastRun',''),'note':'Heuristic candidates, not verified theorem statements or state-of-the-art rankings.'};return data

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int,default=20);ap.add_argument('--minutes',type=int,default=12);ap.add_argument('--query',default='');args=ap.parse_args();deadline=time.monotonic()+max(1,args.minutes)*60
 path=ROOT/'data/intelligence.json';cache=read(path,{'papers':{}});rows=cache['papers'];data=build_catalog();candidates=[]
 for p in data['papers']:
  a=abstract_analysis(p);old=rows.get(p['id'],{});ar=p.get('ids',{}).get('arxiv','')
  if not ar or aid(ar)!=ar or not re.fullmatch(r'(?:\d{4}\.\d{4,5}|[a-z.-]+/\d{7})',ar):continue
  if args.query and not all(w in (p['title']+' '+p.get('abstract','')).lower() for w in args.query.lower().split()):continue
  if a['score']<4:continue
  if old.get('fingerprint')==fingerprint(p):
   if old.get('fulltext')=='HTML parsed':continue
   try:
    if (dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(old['checked'])).days<7:continue
   except (KeyError,ValueError):pass
  candidates.append((a['score'],bool(a['claims']),p.get('date',''),p,ar))
 candidates.sort(key=lambda x:x[:3],reverse=True);attempted=0
 for _,_,_,p,ar in candidates[:max(0,min(args.limit,100))]:
  if time.monotonic()+25>deadline:break
  source='https://arxiv.org/html/'+ar;v=re.search(r'v\d+$',p.get('links',{}).get('version',''));source+=v.group() if v else '';record={'fingerprint':fingerprint(p),'checked':now(),'source':source}
  try:record.update(parse_html(fetch(source).decode('utf-8','replace'),source))
  except urllib.error.HTTPError as e:
   record['fulltext']='HTTP '+str(e.code)+' — HTML unavailable';
   if e.code==429:rows[p['id']]=record;write(path,cache);break
  except Exception as e:record['fulltext']='Extraction unavailable: '+type(e).__name__
  if p.get('repos') and (LEAN_CONTEXT.search(p['title']+' '+p.get('abstract','')) or p.get('lean') in ('Theorem linked','Lean tooling')):record['leanEvidence']=check_lean(p)
  rows[p['id']]=record;attempted+=1;cache['lastRun']=now();write(path,cache);print(p['id'],record['fulltext'],len(record.get('claims',[])),flush=True)
  if time.monotonic()+15>deadline:break
  time.sleep(15)
 cache['lastRun']=now();write(path,cache);print('Full-text attempts:',attempted,'; cached:',len(rows))
if __name__=='__main__':main()
