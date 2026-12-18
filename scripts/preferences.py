"""Local GameRadarSkill preferences. No network access."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile

PLATFORMS = ('steam', 'epic', 'gog', 'ubisoft', 'psn', 'xbox')
DEFAULTS = dict(platforms=list(PLATFORMS), mode='all', min_off=0, max_cny=None,
                max_hkd=None, prefer=[], exclude=[], per_platform=3)
PATH = Path.home() / '.config' / 'gameradarskill' / 'preferences.json'


def disabled_updates():
    return PATH.with_name('no-update-check').exists()


def validate(data):
    if not isinstance(data, dict) or data.keys() - DEFAULTS.keys():
        raise ValueError('未知偏好字段，请查看 --help')
    result = {**DEFAULTS, **data}
    for key in ('platforms', 'prefer', 'exclude'):
        values = result[key]
        if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
            raise ValueError(key+' 必须是文本数组')
    if not result['platforms'] or set(result['platforms']) - set(PLATFORMS):
        raise ValueError('平台无效')
    if result['mode'] not in ('all', 'free', 'deals'):
        raise ValueError('mode 无效')
    for key in ('min_off', 'max_cny', 'max_hkd'):
        n = result[key]
        if n is None and key != 'min_off':
            continue
        if type(n) not in (int, float) or not math.isfinite(n) or n < 0 or (key == 'min_off' and n > 100):
            raise ValueError(key+' 数值无效')
    if type(result['per_platform']) != int or not 1 <= result['per_platform'] <= 50:
        raise ValueError('per_platform 需为 1 到 50 的整数')
    return result


def read():
    return validate(json.loads(PATH.read_text(encoding='utf8')) if PATH.exists() else {})


def save(data):
    data = validate(data)
    PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=PATH.parent, encoding='utf8', delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(f.name, PATH)
    return data


def options(parser):
    parser.add_argument('--platforms', choices=PLATFORMS, nargs='+')
    parser.add_argument('--mode', choices=('all', 'deals', 'free'))
    parser.add_argument('--min-off', type=float)
    parser.add_argument('--max-cny', type=float)
    parser.add_argument('--max-hkd', type=float)
    parser.add_argument('--per-platform', type=int)
    parser.add_argument('--prefer', nargs='*')
    parser.add_argument('--exclude', nargs='*')


def overrides(args):
    return {k: v for k, v in vars(args).items() if k in DEFAULTS and v is not None}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('show', 'set', 'reset', 'updates-on', 'updates-off'))
    parser.add_argument('--clear', nargs='+', choices=list(DEFAULTS))
    options(parser)
    args = parser.parse_args()
    try:
        if args.action in ('updates-on', 'updates-off'):
            flag = PATH.with_name('no-update-check')
            if args.action == 'updates-off':
                flag.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                flag.touch(mode=0o600)
            else:
                flag.unlink(missing_ok=True)
            print(json.dumps(dict(update_check=not disabled_updates())))
            raise SystemExit(0)
        data = DEFAULTS if args.action == 'reset' else read()
        if args.action == 'set':
            data = save({**data, **{k: DEFAULTS[k] for k in args.clear or []}, **overrides(args)})
        elif args.action == 'reset':
            save(data)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
