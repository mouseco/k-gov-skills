import io,sys,unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/html-deck/scripts'))
import browser

class Launch(unittest.TestCase):
    def run_with(self, available, error="Executable doesn't exist at /x"):
        calls=[]
        def launch(channel='bundled', **options):
            calls.append((channel,options))
            if channel not in available: raise RuntimeError(error)
            return channel
        with redirect_stderr(io.StringIO()):
            return browser.launch(SimpleNamespace(chromium=SimpleNamespace(launch=launch)),args=['--x']),calls
    def test_order(self):
        self.assertEqual(self.run_with({'bundled','chrome'})[0],'bundled')
        self.assertEqual(self.run_with({'chrome','msedge'})[0],'chrome')
        found,calls=self.run_with({'msedge'});self.assertEqual(found,'msedge');self.assertEqual(calls[-1][1],{'args':['--x']})
    def test_no_browser_and_other_errors(self):
        with self.assertRaises(SystemExit): self.run_with(set())
        with self.assertRaisesRegex(RuntimeError,'crashed'): self.run_with({'chrome'},error='browser crashed')
