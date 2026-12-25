import json, sys, tempfile, unittest, zipfile
from pathlib import Path
SKILL = Path(__file__).resolve().parents[1] / 'skills/trip-expense-hwp'
sys.path.insert(0, str(SKILL / 'scripts'))
try:
    import fill_trip_hwpx as f
    from PIL import Image
except ImportError:
    f = None


@unittest.skipIf(f is None, 'lxml, Pillow 필요')
class TripForm(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.spec = json.loads((SKILL / 'examples/trip.sample.json').read_text(encoding='utf-8'))
        for leg, color in (('outbound', 'red'), ('inbound', 'blue')):
            Image.new('RGB', (300, 500), color).save(self.dir / self.spec[leg]['path'])

    def fill(self, **changes):
        out = self.dir / 'out.hwpx'
        return f.fill({**self.spec, **changes}, out, self.dir), out

    def test_two_receipts_go_to_their_own_slots(self):
        result, out = self.fill()
        with zipfile.ZipFile(out) as z:
            for leg in ('outbound', 'inbound'):
                self.assertEqual(z.read(result['images'][leg]), (self.dir / self.spec[leg]['path']).read_bytes())
            self.assertNotIn('BinData/image1.bmp', z.namelist())
            section = z.read('Contents/section0.xml').decode()
        self.assertIn('가상기획부 출장비', section)
        self.assertIn('2026. 4. 21.(화)', section)
        self.assertNotIn('출장 테스트', section)

    def test_missing_receipt_leaves_slot_empty(self):
        result, out = self.fill(inbound=None)
        self.assertEqual(result['empty_receipts'], ['inbound'])
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.read('Contents/section0.xml').count(b'<hp:pic '), 1)

    def test_wrong_input_stops_before_writing(self):
        for bad in ({'purpose': ''}, {'cardlast4': '1234'}, {'companion': '아니오'}, {'end_date': '2026-04-01'}):
            with self.subTest(bad), self.assertRaises(ValueError):
                self.fill(**bad)
        self.assertFalse((self.dir / 'out.hwpx').exists())

    def test_does_not_overwrite(self):
        self.fill()
        with self.assertRaises(FileExistsError):
            self.fill()

    def test_template_has_no_author_trace(self):
        with zipfile.ZipFile(f.TEMPLATE) as z:
            hpf = z.read('Contents/content.hpf').decode()
        self.assertIn('name="lastsaveby" content="text"><', hpf)
