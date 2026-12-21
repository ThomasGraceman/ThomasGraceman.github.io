import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from catalog import *
from refresh import parse_arxiv,parse_dblp,parse_openalex
class CatalogueTests(unittest.TestCase):
 def test_seed(self):
  c=build_catalog();ids={p['id'] for p in c['papers']};self.assertGreaterEqual(len(ids),26);self.assertEqual(len(ids),len(c['papers']));self.assertTrue(all(e['from'] in ids and e['to'] in ids and e['from']!=e['to'] for e in c['edges']))
 def test_identity(self):
  a=make(id='original',title='Test paper',year=2020,ids={'arxiv':'2001.00001'},sources=['Seed'],claims=[{'bound':'O(n)'}]);b=make(id='arxiv:2001.00001',title='Test paper',year=2020,ids={'arxiv':'2001.00001','openalex':'w1'},sources=['arXiv'],abstract='We give an O(n) algorithm.');c=combine([a,b]);self.assertEqual(len(c),1);self.assertEqual(c[0]['id'],'original');self.assertEqual(c[0]['claims'][0]['bound'],'O(n)');self.assertIn('openalex:w1',identities(c[0]));self.assertEqual(len(c[0]['candidates']),1)
 def test_arxiv(self):
  raw=b'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><opensearch:totalResults>1</opensearch:totalResults><entry><id>http://arxiv.org/abs/2501.12345v2</id><title>Dynamic Graph Algorithms</title><published>2025-01-03T00:00:00Z</published><summary>We give an O(n) algorithm. https://github.com/example/example</summary><author><name>A Author</name></author></entry></feed>''';p,n=parse_arxiv(raw);self.assertEqual(n,1);self.assertEqual(p[0]['id'],'arxiv:2501.12345');self.assertIn('Dynamic graphs',p[0]['topics']);self.assertEqual(p[0]['repos'],['https://github.com/example/example']);self.assertEqual(p[0]['claims'],[])
 def test_dblp(self):
  p,n=parse_dblp({'result':{'hits':{'@total':'1','hit':[{'info':{'title':'Shortest paths.','key':'conf/soda/X25','authors':{'author':{'text':'A Author'}},'year':'2025','venue':'SODA','url':'https://dblp.org/rec/conf/soda/X25','ee':'https://doi.org/10.1000/a','doi':'10.1000/a'}}]}}});self.assertEqual(n,1);self.assertEqual(p[0]['ids']['doi'],'10.1000/a');self.assertEqual(p[0]['authors'],['A Author'])
 def test_openalex(self):
  p=parse_openalex({'id':'https://openalex.org/W123','title':'Lean theorem proving','publication_year':2025,'abstract_inverted_index':{'Lean':[0],'4':[1]},'primary_location':{'landing_page_url':'https://arxiv.org/abs/2501.12345'},'referenced_works':['https://openalex.org/W456'],'cited_by_count':2});self.assertEqual(p['id'],'openalex:w123');self.assertEqual(p['ids']['arxiv'],'2501.12345');self.assertEqual(p['refs'],['openalex:w456']);self.assertEqual(p['lean'],'Mention detected');self.assertEqual(p['citationCount'],2)
if __name__=='__main__':unittest.main()
