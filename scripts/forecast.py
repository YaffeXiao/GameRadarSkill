"""Epic CN PC prediction ledger. Run without arguments for statistics."""
import argparse
import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
import signals

TZ = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()/'.local/share/gameradarskill'
WEIGHT = dict(image=2, community=1, leak=3, publisher=3, analogy=0)


def key(s):
    return ''.join(c for c in unicodedata.normalize('NFKC', s).casefold() if c.isalnum())


def connect(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder/'epic.sqlite')
    db.executescript("""
        CREATE TABLE IF NOT EXISTS slots(start TEXT PRIMARY KEY, end TEXT, label TEXT, image TEXT);
        CREATE TABLE IF NOT EXISTS picks(start TEXT PRIMARY KEY, created TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS results(start TEXT, title TEXT, url TEXT, PRIMARY KEY(start,title));
    """)
    return db


def rank(entries, reused=False):
    groups = {}
    for e in entries:
        kind, name = e['kind'], e['game'].strip()
        url = urlsplit(e['url'])
        if (not key(name) or kind not in WEIGHT or url.scheme != 'https' or not url.hostname
                or url.path in ('','/') or not e['reason'].strip() or not e['origin'].strip()):
            raise ValueError('候选需要英文商店名、依据、原始来源标识和 HTTPS 原文链接')
        if kind == 'image' and reused:
            continue
        group = groups.setdefault(key(name), dict(game=name, evidence=[]))
        group['evidence'].append(e)
    for group in groups.values():
        origins, urls, kinds = set(), set(), set()
        score = 0
        for e in sorted(group['evidence'], key=lambda x: -WEIGHT[x['kind']]):
            u = e['url'].split('?')[0].split('#')[0].rstrip('/')
            origin = e['origin'].strip().casefold()
            if origin in origins or u in urls or e['kind'] in kinds:
                continue
            origins.add(origin)
            urls.add(u)
            kinds.add(e['kind'])
            score += WEIGHT[e['kind']]
        level = '娱乐猜测' if not score else '低'
        if score >= 3 and len(kinds-{'analogy'}) >= 2:
            level = '高' if score >= 5 and kinds & {'leak','publisher'} else '中'
        group.update(points=score, confidence=level)
    return sorted(groups.values(), key=lambda x: -x['points'])[:3]


def record(db, start, entries, now):
    row = db.execute('SELECT image FROM slots WHERE start=?', (start,)).fetchone()
    if not row or now >= datetime.fromisoformat(start):
        raise ValueError('轮次不存在或已揭晓，禁止补录预测')
    image = json.loads(row[0])
    picks = rank(entries, image.get('reused') or not image.get('sha256'))
    if not picks:
        raise ValueError('没有可用于记录的候选')
    with db:
        db.execute('INSERT INTO picks VALUES (?,?,?)', (start, now.isoformat(), json.dumps(picks)))
    return picks


def stats(db):
    done = first = any_hit = pending = 0
    records = []
    for start, created, data in db.execute('SELECT * FROM picks ORDER BY start'):
        picks = json.loads(data)
        results = list(db.execute('SELECT title,url FROM results WHERE start=?', (start,)))
        hit = None
        if results:
            done += 1
            known = {key(t) for t, _ in results}
            hit = next((i for i,x in enumerate(picks,1) if key(x['game']) in known), 0)
            first += hit == 1
            any_hit += bool(hit)
        else:
            pending += 1
        records.append(dict(start=start, created=created, picks=picks, results=results, hit_rank=hit))
    return dict(settled=done, pending=pending, top1=first, top3=any_hit,
                top1_pct=round(100*first/done,1) if done else None,
                top3_pct=round(100*any_hit/done,1) if done else None, recent=records[-5:])


def prepare(sample, folder=HOME, now=None):
    now = now or datetime.now(TZ)
    db = connect(folder)
    with db:
        for x in sample['items']:
            start = x.get('start_cn')
            if start and x.get('base_game') and x['url'].startswith('https://store.epicgames.com/zh-CN/p/'):
                db.execute('INSERT OR IGNORE INTO results VALUES (?,?,?)', (start,x['title'],x['url']))
    output = dict(stats=stats(db))
    slots = sample['epic_preview']['upcoming']
    if not slots or not slots[0]['hidden']:
        return output
    slot = slots[0]
    start = slot['start_cn']
    when = datetime.fromisoformat(start)
    if now >= when:
        return output
    research = signals.research(slot, folder, when, next((x['title'] for x in sample['items']), ''))
    art = research['image']
    saved = db.execute('SELECT image FROM slots WHERE start=?', (start,)).fetchone()
    if saved and art.get('error'):
        cached = json.loads(saved[0])
        if cached.get('sha256') and Path(cached['preview']).is_file():
            art = research['image'] = dict(cached, cached=True, refresh_error=art['error'])
    prior = [json.loads(x[0]) for x in db.execute('SELECT image FROM slots WHERE start<?',(start,))]
    history = json.loads((ROOT/'references/history.json').read_text())
    archived = history.get('previous_teaser', {})
    art['reused'] = bool(art.get('shared') or
                         (archived.get('start') != start and art.get('url') in archived.get('urls',[])) or any(
        (art.get('url') and art['url']==x.get('url')) or
        (art.get('sha256') and art['sha256']==x.get('sha256')) or
        (art.get('dhash') and x.get('dhash') and sum(a!=b for a,b in zip(art['dhash'],x['dhash'])) <= 3)
        for x in prior))
    with db:
        db.execute('INSERT OR REPLACE INTO slots VALUES(?,?,?,?)',
                   (start, slot['end_cn'],slot['label'],json.dumps(art)))
    match = re.search(r'Mystery Game\s+(\d+)', slot['label'], re.I)
    n = int(match[1]) if match else 0
    same = {y:games[n-1] for y,games in history['seasons'].items() if 0<n<=len(games)}
    existing = db.execute('SELECT data FROM picks WHERE start=?',(start,)).fetchone()
    output.update(locked=json.loads(existing[0]) if existing else [], start=start, history=same, history_source=history['source'], **research)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', action='store_true')
    parser.add_argument('--record', help='Exact start_cn from collect.py')
    parser.add_argument('--evidence', type=Path)
    args = parser.parse_args()
    db = connect(HOME)
    try:
        if args.record:
            if not args.evidence:
                parser.error('missing --evidence')
            entries = json.loads(args.evidence.read_text(encoding='utf8'))
            record(db, args.record, entries, datetime.now(TZ))
        report = stats(db)
        if args.history:
            report['archive'] = json.loads((ROOT/'references/history.json').read_text())
            report['observed'] = list(db.execute('SELECT start,title,url FROM results ORDER BY start'))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, sqlite3.IntegrityError) as exc:
        parser.error(str(exc))
