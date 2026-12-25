import csv, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/alio/scripts'))
import alio_compare as a
import build_card as card

ITEM = {'id': '1-A', 'path': '보수 > 평균'}


def raw(n, name, values, kind='기타공공기관', unit='천원'):
    return {'apbaId': f'C{n}', 'apbaNa': name, 'apbaTypeNm': kind, 'jidtDptmNa': '가상부', 'itmsUnitNm': unit,
            'subFlag': 'N', **{f'yy{i}': v for i, v in enumerate(values)}}


ROWS = [raw(1, '가상공단', ['9', '30', '1', '1', '1', '1'], '준정부기관(위탁집행형)'),
        raw(2, '가상재단', ['9', '50', '1', '1', '1', '1']),
        raw(3, '나라재단', ['9', '50', '1', '1', '1', '1']),
        raw(4, '빈기관', ['9', '-', '1', '1', '1', '1']),
        raw(5, '영기관', ['9', '0', '1', '1', '1', '1'])]


class Alio(unittest.TestCase):
    def table(self, rows=ROWS):
        with patch.object(a, 'load_latest_year', return_value=2026), patch.object(a, 'load_rows', return_value=rows):
            return a.load_table('1-A')

    def run_compare(self, *args, rows=ROWS):
        return a.compare(self.table(rows), ITEM, a.build_parser().parse_args(['compare', '1-A', *args]))

    def test_uses_last_year_and_shares_tied_rank(self):
        r = self.run_compare('--org', '가상공단')
        self.assertEqual(r['year'], 2025)
        self.assertEqual([(x['name'], x['rank']) for x in r['rows']],
                         [('가상재단', 1), ('나라재단', 1), ('가상공단', 3), ('영기관', 4), ('빈기관', None)])
        self.assertEqual(r['selected'][0]['values']['2026'], '9')

    def test_steps_back_when_last_year_is_empty(self):
        rows = [raw(1, '가', ['0', '0', '7', '1', '1', '1']), raw(2, '나', ['-', '-', '8', '1', '1', '1'])]
        self.assertEqual(self.run_compare(rows=rows)['year'], 2024)

    def test_current_year_is_always_flagged(self):
        self.assertIn('확정치가 아닐', self.run_compare('--org', '가상공단')['notes'][0])
        with self.assertRaises(a.AlioError):
            self.run_compare('--year', '2019')

    def test_exclude_zero_and_type_filter(self):
        r = self.run_compare('--exclude-zero')
        self.assertEqual((r['ranked'], r['zero'], r['median']), (3, 1, '50'))
        self.assertEqual(self.run_compare('--type', '준정부기관')['institutions'], 1)

    def test_ambiguous_org_is_not_guessed(self):
        with self.assertRaisesRegex(a.AlioError, '여러 곳'):
            self.run_compare('--org', '가상')

    def test_missing_institutions_and_mixed_units_stop(self):
        page = {'page': {'totalPage': 1, 'totalCount': 2}, 'result': ROWS[:1]}
        with patch.object(a, 'fetch_data', return_value=page), self.assertRaisesRegex(a.AlioError, '1곳만'):
            a.load_rows('1-A')
        with self.assertRaisesRegex(a.AlioError, '단위'):
            self.table([ROWS[0], raw(9, '다', ['1'] * 6, unit='명')])

    def test_all_pages_are_collected(self):
        pages = [{'page': {'totalPage': 2, 'totalCount': 5}, 'result': ROWS[:3]}, {'page': {'totalPage': 2, 'totalCount': 5}, 'result': ROWS[3:]}]
        with patch.object(a, 'fetch_data', side_effect=pages):
            self.assertEqual(len(a.load_rows('1-A')), 5)

    def test_several_different_rows_per_institution_stop(self):
        page = {'page': {'totalPage': 1, 'totalCount': 1}, 'result': [ROWS[0], {**ROWS[0], 'yy1': '77'}]}
        with patch.object(a, 'fetch_data', return_value=page), self.assertRaisesRegex(a.AlioError, '여러 줄'):
            a.load_rows('1-A')

    def test_item_query_accepts_several_words(self):
        self.assertEqual(a.build_parser().parse_args(['items', '1인당', '보수액']).query, ['1인당', '보수액'])

    def test_item_search_needs_one_match(self):
        items = [ITEM, {'id': '1-B', 'path': '보수 > 초임'}]
        self.assertEqual(a.pick_item(items, '보수 초임')['id'], '1-B')
        with self.assertRaisesRegex(a.AlioError, '2개'):
            a.pick_item(items, '보수')

    def test_cache_is_reused_only_on_the_same_day(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(a, 'CACHE_DIR', Path(tmp)):
            self.assertEqual(a.cached('x', False, lambda: 1), 1)
            self.assertEqual(a.cached('x', False, lambda: 2), 1)
            self.assertEqual(a.cached('x', True, lambda: 3), 3)
            (Path(tmp) / 'x.json').write_text('{"fetched":"2000-01-01","data":9}', encoding='utf-8')
            self.assertEqual(a.cached('x', False, lambda: 4), 4)

    def test_csv_has_every_institution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'o.csv'
            a.write_csv(self.run_compare(), path)
            with path.open(encoding='utf-8-sig', newline='') as handle:
                self.assertEqual(len(list(csv.reader(handle))), 6)

    def test_card_uses_compared_year_and_escapes_names(self):
        pay = self.table([raw(1, '가</script>', ['9', '30', '1', '1', '1', '20']), raw(2, '나', ['9', '-', '1', '1', '1', '1'])])
        data = card.build_data([pay, pay, {**pay, 'unit': '%'}], ['나'], '2026-12-26')
        self.assertEqual((data['year'], data['oldYear'], data['defaults']), (2025, 2021, ['나', '']))
        self.assertEqual(data['metrics'][0]['rows'], [['가</script>', '기타공공기관', 20, 30], ['나', '기타공공기관', 1, None]])
        html = card.build_html(data)
        self.assertNotIn('가</script>', html)
        self.assertNotIn('__', html.split('const DATA = ')[1][:200])
        with self.assertRaisesRegex(a.AlioError, '단위'):
            card.build_data([pay, pay, pay], [], '2026-12-26')
