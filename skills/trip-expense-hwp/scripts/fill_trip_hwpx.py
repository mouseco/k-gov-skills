"""공개 양식(templates/trip_form_public.hwpx)에 출장 정보와 왕복 영수증을 채운다.

사용: python fill_trip_hwpx.py --spec spec.json --output 완성.hwpx
필요: lxml, Pillow. 기존 파일은 덮어쓰지 않는다. 입력 예시는 examples/trip.sample.json.
"""
import argparse
import copy
import datetime as dt
import hashlib
import io
import json
import zipfile
from pathlib import Path

from lxml import etree as ET
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'templates' / 'trip_form_public.hwpx'
NS = {'hp': 'http://www.hancom.co.kr/hwpml/2011/paragraph',
      'hc': 'http://www.hancom.co.kr/hwpml/2011/core',
      'opf': 'http://www.idpf.org/2007/opf/'}

REQUIRED = ('kind', 'date', 'place', 'traveler', 'purpose', 'department')
DEFAULTS = {
    'end_date': '', 'budget_item': '국내여비', 'card_last4': '', 'companion': False,
    'personal_card_transport': False, 'personal_card_lodging': False,
    'personal_vehicle': False, 'company_vehicle': False,
    'meal_deduction': False, 'provided_meal_count': 0, 'related_document_no': '',
    'ticket_cancelled': False, 'cancel_amount': '', 'cancel_fee_self_paid': False,
    'outbound': None, 'inbound': None,
}
# (열, 행) 주소. 양식을 바꾸면 여기만 고친다.
CELLS = {
    'date': (2, 0), 'place': (6, 0), 'traveler': (2, 1), 'companion': (6, 1),
    'purpose': (2, 2), 'budget_item': (6, 2), 'card_last4': (2, 3),
    'personal_card_transport': (4, 4), 'personal_card_lodging': (4, 5),
    'personal_vehicle': (4, 6), 'company_vehicle': (4, 7),
    'meal_deduction': (3, 8), 'provided_meal_count': (6, 8), 'related_document_no': (8, 8),
    'ticket_cancelled': (3, 9), 'cancel_amount': (6, 9), 'cancel_fee_self_paid': (8, 9),
}
SLOTS = {'outbound': ((1, 10), (1, 11), '①'), 'inbound': ((5, 10), (5, 11), '②')}
MIME = {'PNG': ('png', 'image/png'), 'JPEG': ('jpg', 'image/jpeg')}


def show_date(value):
    d = dt.date.fromisoformat(value)
    return f"{d.year}. {d.month}. {d.day}.({'월화수목금토일'[d.weekday()]})"


def check_spec(spec):
    missing = [k for k in REQUIRED if not spec.get(k)]
    if missing:
        raise ValueError('필수 입력 없음: ' + ', '.join(missing))
    unknown = sorted(set(spec) - set(REQUIRED) - set(DEFAULTS))
    if unknown:
        raise ValueError('모르는 입력: ' + ', '.join(unknown))
    if spec['kind'] not in ('domestic', 'training'):
        raise ValueError('kind는 domestic 또는 training')
    data = {**DEFAULTS, **spec}
    for key, default in DEFAULTS.items():
        if isinstance(default, bool) and not isinstance(data[key], bool):
            raise ValueError(f'{key}는 true 또는 false')
    if data['end_date'] and data['end_date'] < data['date']:
        raise ValueError('end_date가 date보다 빠름')
    return data


def cell_texts(data):
    ox = lambda v: 'O' if v else 'X'
    dates = [show_date(data['date'])]
    if data['end_date'] and data['end_date'] != data['date']:
        dates.append('~ ' + show_date(data['end_date']))
    yes, no = ('O', '  ') if data['companion'] else ('  ', 'O')
    values = {k: [str(data[k])] for k in ('place', 'traveler', 'purpose', 'budget_item', 'card_last4')}
    values.update({k: [ox(data[k])] for k in CELLS if isinstance(DEFAULTS.get(k), bool)})
    values.update({
        'date': dates,
        'companion': [f'① 해당({yes}) ② 해당 없음({no})', '☞ 임원(  ), 본부장・부서장(  )'],
        'provided_meal_count': [f"{data['provided_meal_count']}회"],
        'related_document_no': [data['related_document_no'] or '-'],
        'cancel_amount': [str(data['cancel_amount'] or '-')],
    })
    return values


def put(cell, lines):
    """셀의 첫 문단 서식을 그대로 쓰면서 글만 바꾼다."""
    sub = cell.find('hp:subList', NS)
    paras = sub.findall('hp:p', NS)
    proto = copy.deepcopy(paras[0])
    for p in paras:
        sub.remove(p)
    for line in lines:
        p = copy.deepcopy(proto)
        runs = p.findall('hp:run', NS)
        for extra in runs[1:]:
            p.remove(extra)
        for child in list(runs[0]):
            runs[0].remove(child)
        ET.SubElement(runs[0], '{%s}t' % NS['hp']).text = line
        sub.append(p)


def put_picture(cell, image_id, size, index):
    """셀에 있던 그림 틀을 재사용해 비율을 지키며 칸 안에 맞춘다."""
    pic = copy.deepcopy(cell.find('.//hp:pic', NS))
    box = cell.find('hp:cellSz', NS)
    max_w, max_h = int(box.get('width')) - 1200, int(box.get('height')) - 1600
    ratio = min(max_w / size[0], max_h / size[1])
    w, h = round(size[0] * ratio), round(size[1] * ratio)
    pic.set('id', str(1800000000 + index))
    pic.set('instid', str(1800000000 + index))
    pic.set('zOrder', str(index))

    def setv(path, **attrs):
        pic.find(path, NS).attrib.update({k: str(v) for k, v in attrs.items()})
    setv('hp:offset', x=0, y=0)
    for name in ('orgSz', 'curSz', 'sz'):
        setv('hp:' + name, width=w, height=h)
    setv('hp:rotationInfo', centerX=w // 2, centerY=h // 2)
    for matrix in pic.find('hp:renderingInfo', NS):
        matrix.attrib.update(dict(e1='1', e2='0', e3='0', e4='0', e5='1', e6='0'))
    for n, (x, y) in enumerate(((0, 0), (w, 0), (w, h), (0, h))):
        setv(f'hp:imgRect/hc:pt{n}', x=x, y=y)
    setv('hp:imgClip', left=0, right=w, top=0, bottom=h)
    setv('hp:imgDim', dimwidth=w, dimheight=h)
    setv('hp:pos', treatAsChar=1, affectLSpacing=1, vertOffset=0, horzOffset=0, horzRelTo='PARA')
    setv('hc:img', binaryItemIDRef=image_id)
    pic.find('hp:shapeComment', NS).text = '영수증'
    put(cell, [''])
    run = cell.find('hp:subList/hp:p/hp:run', NS)
    for child in list(run):
        run.remove(child)
    run.append(pic)


def fill(spec, output, base_dir=Path('.')):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    data = check_spec(spec)
    with zipfile.ZipFile(TEMPLATE) as z:
        entries = {n: z.read(n) for n in z.namelist()}
    root = ET.fromstring(entries['Contents/section0.xml'])
    hpf = ET.fromstring(entries['Contents/content.hpf'])
    manifest = hpf.find('opf:manifest', NS)
    cells = {}
    for cell in root.iterfind('.//hp:tc', NS):
        a = cell.find('hp:cellAddr', NS)
        cells[int(a.get('colAddr')), int(a.get('rowAddr'))] = cell

    titles = [t for t in root.iterfind('.//hp:t', NS) if t.text and '00000부' in t.text]
    if len(titles) != 1:
        raise RuntimeError('양식 제목의 부서명 자리를 찾지 못함')
    titles[0].text = titles[0].text.replace('00000부', data['department'])
    expected = {CELLS[k]: lines for k, lines in cell_texts(data).items()}
    for addr, lines in expected.items():
        put(cells[addr], lines)

    # 견본 그림을 빼고 실제 영수증만 넣는다. 영수증이 없는 칸은 비운다.
    for item in list(manifest):
        if item.get('href', '').startswith('BinData/'):
            entries.pop(item.get('href'))
            manifest.remove(item)
    hashes = {}
    for index, (leg, (label_addr, image_addr, mark)) in enumerate(SLOTS.items(), 1):
        receipt = data[leg]
        if not receipt:
            expected[label_addr], expected[image_addr] = [mark], ['']
            put(cells[label_addr], [mark])
            put(cells[image_addr], [''])
            continue
        raw = (Path(base_dir) / receipt['path']).read_bytes()
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            if im.format not in MIME:
                raise ValueError(f"{receipt['path']}: PNG 또는 JPG만 가능")
            size, (ext, mime) = im.size, MIME[im.format]
        image_id = f'receipt{index}'
        name = f'BinData/{image_id}.{ext}'
        expected[label_addr] = [f"{mark} {receipt['label']}"]
        put(cells[label_addr], expected[label_addr])
        put_picture(cells[image_addr], image_id, size, index)
        ET.SubElement(manifest, '{%s}item' % NS['opf'], id=image_id, href=name,
                      **{'media-type': mime, 'isEmbeded': '1'})
        entries[name] = raw
        hashes[leg] = (name, hashlib.sha256(raw).hexdigest())

    for e in list(root.iter('{%s}linesegarray' % NS['hp'])):  # 한컴이 다시 계산한다
        e.getparent().remove(e)
    xml = dict(encoding='UTF-8', xml_declaration=True, standalone=True)
    entries['Contents/section0.xml'] = ET.tostring(root, **xml)
    entries['Contents/content.hpf'] = ET.tostring(hpf, **xml)
    entries['Preview/PrvText.txt'] = '\n'.join(root.xpath('.//hp:t/text()', namespaces=NS)).encode('utf-8')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w') as z:
        z.writestr('mimetype', entries.pop('mimetype'), compress_type=zipfile.ZIP_STORED)
        for name, content in entries.items():
            z.writestr(name, content, compress_type=zipfile.ZIP_DEFLATED)
    verify(output, expected, hashes)
    return {'output': str(output), 'verified_cells': len(expected),
            'images': {k: v[0] for k, v in hashes.items()},
            'empty_receipts': [k for k in SLOTS if not data[k]]}


def verify(path, expected, hashes):
    """저장한 파일을 다시 열어 글과 영수증이 제 칸에 들어갔는지 확인한다."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('Contents/section0.xml'))
        for name, digest in hashes.values():
            if hashlib.sha256(z.read(name)).hexdigest() != digest:
                raise RuntimeError('영수증 그림이 원본과 다름: ' + name)
    for (col, row), lines in expected.items():
        cell = root.xpath(f'.//hp:tc[hp:cellAddr[@colAddr="{col}" and @rowAddr="{row}"]]', namespaces=NS)[0]
        actual = [''.join(t.text or '' for t in p.iterfind('.//hp:t', NS))
                  for p in cell.iterfind('hp:subList/hp:p', NS)]
        if actual != lines:
            raise RuntimeError(f'칸 ({col}, {row}) 불일치: {actual} != {lines}')
    for leg, (name, _) in hashes.items():
        col, row = SLOTS[leg][1]
        refs = root.xpath(f'.//hp:tc[hp:cellAddr[@colAddr="{col}" and @rowAddr="{row}"]]//hc:img/@binaryItemIDRef', namespaces=NS)
        if refs != [Path(name).stem]:
            raise RuntimeError(f'{leg} 칸의 영수증 연결이 잘못됨: {refs}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--spec', required=True, help='입력 JSON. 영수증 상대경로는 이 파일 위치 기준')
    ap.add_argument('--output', required=True)
    a = ap.parse_args()
    spec_path = Path(a.spec)
    result = fill(json.loads(spec_path.read_text(encoding='utf-8')), a.output, spec_path.resolve().parent)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
