import sys,unittest, pathlib, tempfile, json
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import intelligence as i, refresh
class IntelligenceTests(unittest.TestCase):
 def test_scope_and_formula(self):
  s='A deterministic fully dynamic algorithm has worst-case update time $O(n^{1/2})$.'
  c=i.extract(s,'https://example.org','Abstract')[0]
  self.assertEqual(c['formulas'],['$O(n^{1/2})$']); self.assertIn('Update time',c['metrics']);self.assertFalse(c['ambiguous']);self.assertEqual(c['model']['updates'],['Fully dynamic'])
 def test_ambiguity(self):
  c=i.extract('Update time $O(n)$ and query time $O(1)$.','x','Abstract')[0];self.assertTrue(c['ambiguous']);self.assertEqual(len(c['formulas']),2)
 def test_unknown_model(self):
  self.assertEqual(i.model('a graph')['adversary'],[])
 def test_html(self):
  raw='<div class="ltx_theorem ltx_theorem_theorem" id="T1"><h6>Theorem 1.</h6><p>Update time <math alttext="O(n^{1/2})"><mi>n</mi></math>.</p></div><div class="ltx_proof" id="P1"><p>Apply <a class="ltx_ref" href="#T2">Theorem 2</a>.</p></div>'
  r=i.parse_html(raw,'https://arxiv.org/html/2601.20718');self.assertEqual(r['fulltext'],'HTML parsed');self.assertEqual(r['claims'][0]['formulas'],['$O(n^{1/2})$']);self.assertEqual(r['dependencies'][0]['to'],'T2');self.assertIn('Unresolved',r['dependencies'][0]['status'])
 def test_relevance(self):
  a=i.relevance({'title':'Fully dynamic graph spanners','abstract':'A deterministic algorithm with worst-case update time.'})[0];b=i.relevance({'title':'Traffic prediction with graph neural networks','abstract':'We train a model.'})[0];self.assertGreater(a,b)
 def test_cache_fingerprint(self):
  p={'id':'x','title':'Dynamic spanners','abstract':'Update time $O(n)$.','links':{}}
  d={'papers':[p]};cache={'papers':{'x':{'fingerprint':'stale','fulltext':'HTML parsed','claims':[{}]}}};i.attach(d,cache);self.assertEqual(p['analysis']['fulltext'],'Not attempted')
 def test_dblp_xml_fallback(self):
  xml=b'<result><hits total="1"><hit><info><title>A graph paper</title><authors><author>A Author</author></authors><key>conf/test/A</key><year>2026</year></info></hit></hits></result>'
  with patch.object(refresh,'jget',side_effect=json.JSONDecodeError('bad','x',0)),patch.object(refresh,'get',return_value=xml):
   p,n=refresh.dblp_page('graph',0);self.assertEqual(n,1);self.assertEqual(p[0]['authors'],['A Author'])
 def test_formalisation_distinction(self):
  def classify(title,abstract='',repos=None,lean='Unknown'):
   return i.lean_classification({'title':title,'abstract':abstract,'repos':repos or [],'lean':lean},{})['kind']
  self.assertEqual(classify('Lean manufacturing and a benchmark'),'Unknown')
  self.assertEqual(classify('A formal theorem verified in Lean 4'),'Author-reported formalisation')
  self.assertEqual(classify('Lean 4 proof generation benchmark'),'Lean tooling / benchmark')
  self.assertEqual(classify('A proof','', ['https://github.com/user/repo/blob/main/Foo.lean'],'Theorem linked'),'Linked theorem artifact')
  self.assertEqual(classify('AlphaEvolve algorithm discovery'),'AI / proof research')
 def test_recovery(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);(root/'data').mkdir();(root/'data/status.json').write_text(json.dumps({'runs':[{'queries':[{'source':'arXiv','query':'cat:cs.DS','status':'partial (page cap)','from':'2026-01-01','to':'2026-02-10'}]}]}));calls=[]
   def ar(q,a,b,p):calls.append((a,b,p));return [],0
   with patch.object(refresh,'ROOT',root),patch.object(refresh,'arxiv_page',ar),patch.object(sys,'argv',['refresh','--mode','recover']):refresh.main()
   st=json.loads((root/'data/status.json').read_text());self.assertEqual(len(calls),2);self.assertEqual(st['cursors']['arxiv_recovery'],[])
