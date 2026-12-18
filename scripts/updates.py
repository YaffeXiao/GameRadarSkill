"""Optional, bounded check against the project's public stable releases."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

REPO = 'YaffeXiao/GameRadarSkill'
RELEASES = f'https://github.com/{REPO}/releases/'
CACHE = Path.home()/'.cache/gameradarskill/releases.json'
MANIFEST = Path(__file__).resolve().parents[1]/'SKILL.md'
HOUR = 3600
CN = timezone(timedelta(hours=8))
LIMIT = 1.5


def version(value):
    match = re.fullmatch(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(-dev)?', value)
    if not match:
        raise ValueError('invalid tag')
    return (*map(int, match.groups()[:3]), not match[4])


def latest(timeout):
    raw = subprocess.run(
        ['curl', '-q', '-fsS', '--connect-timeout', str(min(1, timeout)),
         '--max-time', str(timeout), '-o', os.devnull, '-w', '%{redirect_url}',
         RELEASES+'latest'], timeout=timeout, check=True, capture_output=True)
    prefix = RELEASES+'tag/'
    redirect = raw.stdout.decode().strip()
    tag = redirect.removeprefix(prefix)
    if not redirect.startswith(prefix) or not version(tag)[3]:
        raise ValueError('unexpected release URL')
    return tag


def read_cache(path):
    try:
        state = json.loads(path.read_text())
        if (isinstance(state, dict) and all(isinstance(state.get(k,0), (int,float))
                                           for k in ['retry','notified'])):
            return state
    except (OSError, ValueError):
        pass
    return {}


def save(path, state):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as handle:
        json.dump(state, handle)
    os.replace(handle.name, path)


def check(manual=False, path=CACHE, local=None):
    try:
        local = local or re.search(r'(?m)^  version: "([^"]+)"', MANIFEST.read_text(encoding='utf8'))[1]
        current = version(local)
        state = read_cache(path)
        now = time.time()
        if not manual and 0 < state.get('retry',0)-now <= 24*HOUR:
            return None
        started = time.monotonic()
        try:
            tag = latest(6 if manual else LIMIT)
            elapsed = time.monotonic()-started
            if elapsed > LIMIT and not manual:
                raise TimeoutError()
            newer = version(tag) > current
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
            if not manual:
                save(path, dict(state, retry=now+24*HOUR))
            return None
        info = dict(current=local, latest=tag, newer=newer, latency_ms=round(elapsed*1000),
                    url=f'https://github.com/{REPO}/releases/tag/{tag}')
        if manual:
            return info
        state['retry'] = now+(24 if elapsed >= 1 else 12)*HOUR
        today = datetime.fromtimestamp(now, CN).date()
        last = datetime.fromtimestamp(state.get('notified',0), CN).date()
        notify = newer and (state.get('tag') != tag or last < today)
        if notify:
            state.update(tag=tag, notified=now)
        save(path,state)
        return info if notify else None
    except Exception:
        # Optional metadata must never interrupt a storefront query.
        return None


if __name__ == '__main__':
    print(json.dumps(check(manual=True) or {'status':'无法确认最新版本，请稍后再试'}, ensure_ascii=False))
