import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from news import parse
class NewsTests(unittest.TestCase):
 def test_rss(self):
  a=parse(b'<rss><channel><item><title>New theorem</title><link>https://example.org/a</link><pubDate>Tue, 01 Dec 2026 09:00:00 GMT</pubDate></item></channel></rss>','test','Journalism')
  self.assertEqual(a[0]['date'],'2026-12-01T09:00:00+00:00')
 def test_atom(self):
  a=parse(b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Algorithm discovery</title><link href="https://example.org/b"/><published>2026-12-01T00:00:00Z</published></entry><entry><title>Office news</title><link href="https://example.org/c"/></entry></feed>','test','Lab announcement')
  self.assertEqual(len(a),1);self.assertEqual(a[0]['url'],'https://example.org/b')
 def test_unsafe_link(self):
  self.assertEqual(parse(b'<rss><channel><item><title>Paper</title><link>javascript:alert(1)</link></item></channel></rss>','test','Journalism'),[])
