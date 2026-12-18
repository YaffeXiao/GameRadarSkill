from datetime import datetime
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import updates as u


class Updates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'releases.json'

    def run_at(self, day, hour, tag='v0.0.10', elapsed=0.3):
        now = datetime(2026, 12, day, hour, tzinfo=u.CN).timestamp()
        with patch('updates.time.time', return_value=now), patch(
                'updates.time.monotonic', side_effect=[0,elapsed]), patch(
                'updates.latest', return_value=tag) as request:
            result = u.check(path=self.path, local='0.0.4')
            return result,request.called

    def test_daily_china_time(self):
        self.assertTrue(self.run_at(17,1)[0]['newer'])
        self.assertEqual(self.run_at(17,9),(None,False))
        self.assertEqual(self.run_at(17,13),(None,True))
        self.assertTrue(self.run_at(18,1)[0])
        self.assertEqual(self.run_at(18,14,'v0.0.11')[0]['latest'],'v0.0.11')

    def test_timeout_and_slow(self):
        self.assertEqual(self.run_at(17,1,elapsed=1.6),(None,True))
        self.assertEqual(self.run_at(17,18),(None,False))
        self.assertTrue(self.run_at(18,1,elapsed=1.1)[0])
        self.assertEqual(self.run_at(18,18),(None,False))

    def test_no_notice(self):
        self.path.write_text('corrupted')
        self.assertEqual(self.run_at(17,1,'v0.0.4'),(None,True))
        self.assertEqual(self.run_at(17,14,'v0.0.3'),(None,True))
        self.assertGreater(u.version('v0.0.4'),u.version('0.0.4-dev'))

    def test_manual(self):
        with patch('updates.latest',return_value='v0.0.4'):
            self.assertFalse(u.check(True,self.path,'0.0.4')['newer'])
            self.assertFalse(self.path.exists())

    def test_api_errors(self):
        with patch('updates.subprocess.run',side_effect=subprocess.TimeoutExpired('curl',1)):
            self.assertIsNone(u.check(path=self.path))
        with patch('updates.subprocess.run') as api:
            for url in ['https://example.org/tag/v9.0.0', u.RELEASES+'tag/v1.2.3/path',
                        u.RELEASES+'tag/v1.2.3-dev', u.RELEASES+'tag/v1.2.3-rc1']:
                api.return_value.stdout = url.encode()
                self.assertIsNone(u.check(True,self.path))
            api.return_value.stdout = (u.RELEASES+'tag/v1.2.3').encode()
            self.assertEqual(u.latest(1.5),'v1.2.3')
