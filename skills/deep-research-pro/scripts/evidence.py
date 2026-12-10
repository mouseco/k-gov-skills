"""Offline evidence ledger and follow-up queue; never fetch URLs."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


def inspect(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    refs, urls, gaps = {}, set(), []
    for s in data['sources']:
        sid = s['id']; u = urlsplit(s['url']); quote = s['quote'].strip()
        if (not re.fullmatch(r'S[1-9]\d*', sid) or sid in refs or u.scheme not in ('http','https') or not u.hostname or not quote or not s['locator'].strip()):
            raise ValueError('invalid source identity or evidence')
        extract = (path.parent / s['extract']).resolve()
        if not extract.is_relative_to(path.parent.resolve()) or quote not in extract.read_text(encoding='utf-8-sig'):
            raise ValueError('unmatched or unavailable excerpt: '+sid)
        refs[sid] = s
        urls.add(urlunsplit((u.scheme,u.netloc.lower(),u.path or '/',u.query,'')))
    qs=data['questions']
    if not qs: raise ValueError('no research questions')
    for q in qs:
        state=q['status']; ids=q['evidence']; title=q['question'].strip()
        if not title or state not in ('open','partial','answered') or not isinstance(ids,list) or not set(ids)<=refs.keys() or (state!='open' and not ids):
            raise ValueError('invalid question or evidence: '+title)
        if 'discovered_from' in q or 'why' in q:
            origin=q.get('discovered_from')
            if not isinstance(origin,list) or not origin or not set(origin)<=refs.keys() or not q.get('why','').strip():
                raise ValueError('new question needs a verified lead and rationale: '+title)
        if state!='answered':
            if not (q.get('next','').strip() or q.get('stop_reason','').strip()): raise ValueError('missing follow-up or stop reason: '+title)
            gaps.append(q)
    return refs, urls, gaps, qs
