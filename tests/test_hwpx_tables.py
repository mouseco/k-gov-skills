import re,sys,tempfile,unittest,zipfile
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1]/'skills/hwpx-mouseco'
sys.path.insert(0,str(ROOT/'scripts'))
import create_hwpx_report as c

def report(**extra):
    return {'title':'가상 보고','authoring':{'date':'2026. 5. 2.','department':'가상부','team':'가상팀'},
        'items':[{'heading':'1. 결과','children':[{'marker':'□','text':'점검을 마침'},{'marker':'ㅇ','text':'예시 값임'}]}],**extra}
TABLE={'after_heading':'1. 결과','headers':['구분','내용','건수','담당','비고'],'col_ratios':[1,4,1,2,1],
    'align':['center','left','right','center','center'],'rows':[['문서','확인','12','총무팀',''],['보안','확인','3','정보팀','완료']],'note':'※ 가상 값임'}

class Tables(unittest.TestCase):
    def build(self, data, template):
        with tempfile.TemporaryDirectory() as d:
            out=c.build(data,Path(d)/'r.hwpx',template)
            with zipfile.ZipFile(out) as z:
                return etree.fromstring(z.read('Contents/section0.xml')),etree.fromstring(z.read('Contents/header.xml')),z.read('Contents/section0.xml').decode()
    def test_five_columns_in_every_template(self):
        templates=sorted((ROOT/'templates').glob('*.hwpx'));self.assertEqual(len(templates),3)
        for template in templates:
            with self.subTest(template.name):
                section,header,raw=self.build(report(tables=[TABLE]),template)
                self.assertNotIn('__TBL_',raw)
                table=next(t for t in section.iter('{*}tbl') if '정보팀' in ''.join(t.itertext()))
                rows=table.findall('{*}tr');self.assertEqual([len(r.findall('{*}tc')) for r in rows],[5,5,5,1])
                total=int(table.find('{*}sz').get('width'))
                for row in rows: self.assertEqual(sum(int(s.get('width')) for s in row.findall('{*}tc/{*}cellSz')),total)
                self.assertEqual(rows[3].find('{*}tc/{*}cellSpan').get('colSpan'),'5')
                align={p.get('id'):p.find('{*}align').get('horizontal') for p in header.iter('{*}paraPr')}
                body=[align[t.find('.//{*}p').get('paraPrIDRef')] for t in rows[1].findall('{*}tc')]
                self.assertEqual(body,['CENTER','LEFT','RIGHT','CENTER','CENTER'])
                fills=header.find('.//{*}borderFills');ids=[f.get('id') for f in fills]
                self.assertEqual(int(fills.get('itemCnt')),len(ids));self.assertEqual(len(ids),len(set(ids)))
                self.assertIn(rows[3].find('{*}tc').get('borderFillIDRef'),ids)
    def test_summary_box_can_be_omitted(self):
        template=next((ROOT/'templates').glob('*다중페이퍼.hwpx'))
        for data in (report(),report(summary='보이면 안 됨',summary_title='요약',show_summary=False)):
            _,_,raw=self.build(data,template)
            self.assertNotIn('중고딕, 13p',raw);self.assertNotIn('보이면 안 됨',raw)
        _,_,raw=self.build(report(summary='요약 문장임',summary_title='요약'),template);self.assertIn('요약 문장임',raw)
    def test_wrong_table_options_are_rejected(self):
        for bad in ({'col_ratios':[1,2]},{'align':['middle']*5}):
            with self.assertRaises(ValueError): c.validate_report_data(report(tables=[{**TABLE,**bad}]))
