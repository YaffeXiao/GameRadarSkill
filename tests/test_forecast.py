import json
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import forecast as f
import signals


def clue(name, kind, origin):
    return dict(game=name, kind=kind, origin=origin, url='https://example.org/'+origin,
                reason='fixture')


class Forecast(unittest.TestCase):
    def test_dedup(self):
        a = clue('A','leak','author')
        b = dict(clue('A','community','author'),url='https://example.org/repost')
        self.assertEqual(f.rank([a,b])[0]['points'],3)
        self.assertEqual(f.rank([a,clue('A','image','art')])[0]['confidence'],'高')
        self.assertEqual(f.rank([a,clue('A','image','art')],True)[0]['confidence'],'低')
        self.assertEqual(f.rank([clue('B','analogy','media')])[0]['confidence'],'娱乐猜测')
        with self.assertRaises(ValueError):
            f.rank([dict(b,url='')])

    def test_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            db = f.connect(home)
            t = datetime(2026,12,19,tzinfo=f.TZ)
            start = t.isoformat(timespec='minutes')
            slot = dict(start_cn=start,end_cn='2026-12-20T00:00+08:00',label='Mystery Game 3',hidden=True)
            sample = dict(items=[],epic_preview=dict(upcoming=[slot]))
            with patch('signals.research',return_value={'image':dict(sha256='same')}):
                data = f.prepare(sample,home,t-timedelta(hours=1))
                self.assertEqual(data['history']['2023'],'Melvor Idle')
            entries = [clue('Wrong','leak','person'),clue('Hit!','community','poster')]
            with self.assertRaises(ValueError):
                f.record(db,start,entries,t)
            f.record(db,start,entries,t-timedelta(hours=1))
            with self.assertRaises(sqlite3.IntegrityError):
                f.record(db,start,entries,t-timedelta(minutes=1))
            self.assertIsNone(f.stats(db)['top3_pct'])
            item = dict(start_cn=start,title='HIT',base_game=False,url='https://store.epicgames.com/zh-CN/p/hit')
            sample = dict(items=[item],epic_preview=dict(upcoming=[]))
            self.assertEqual(f.prepare(sample,home,t)['stats']['pending'],1)
            item['base_game']=True
            for _ in range(2):
                result = f.prepare(sample,home,t)['stats']
                self.assertEqual((result['settled'],result['top1_pct'],result['top3_pct']), (1,0,100))
            slot['start_cn'] = '2026-12-20T00:00+08:00'
            with patch('signals.research',return_value={'image':dict(sha256='same')}):
                self.assertTrue(f.prepare(dict(items=[],epic_preview=dict(upcoming=[slot])),home,t)['image']['reused'])

    def test_sources(self):
        with patch('signals.read',side_effect=ValueError('403')):
            self.assertEqual(signals.channel('Dealabs')['status'],'需网页补查')
        rows = {'data':{'children':[{'data':dict(title='Mystery Game 3',permalink='/r/abc',created_utc=1,score=5)}]}}
        with patch('signals.read',return_value=json.dumps(rows).encode()):
            self.assertEqual(signals.channel('EpicGamesPC')['leads'][0]['metric'],5)
