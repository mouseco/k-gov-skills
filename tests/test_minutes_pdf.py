import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/gov-meeting-minutes/scripts'))
import render_minutes_pdf as m

class PageNumbers(unittest.TestCase):
    def test_page_numbers_come_from_the_real_page_count(self):
        out=m.render_html({'title':'가상 회의'})
        self.assertIn('counter(page) " / " counter(pages)',out)
        for fixed in ('1 / 2','2 / 2'): self.assertNotIn(fixed,out)
