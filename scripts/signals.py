"""Public promotion evidence. No credentials or user preferences sent."""
import hashlib
import io
import json
import re
import subprocess
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from html import unescape
from urllib.parse import quote
from xml.etree import ElementTree

FEEDS = {
    'EpicGamesPC': 'https://www.reddit.com/r/EpicGamesPC/new.json?limit=50',
    'FreeGameFindings': 'https://www.reddit.com/r/FreeGameFindings/new.json?limit=50',
    'B站': 'https://api.bilibili.com/x/web-interface/search/type?search_type=video&order=pubdate&keyword='+quote('Epic 神秘游戏'),
    'V2EX': 'https://www.v2ex.com/api/topics/latest.json',
    'Dealabs': 'https://www.dealabs.com/rss/tag/epic-games',
}


def read(url):
    result = subprocess.run(['curl', '-q', '-fsS', '--proto', '=https', '--max-time', '10',
                             '--location', '--max-redirs', '3', '--proto-redir', '=https',
                             '--max-filesize', '6000000', url], capture_output=True, timeout=13)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors='replace')[:140])
    return result.stdout


def channel(name):
    url = FEEDS[name]
    try:
        raw = read(url)
        if name == 'Dealabs':
            root = ElementTree.fromstring(raw)
            if root.tag != 'rss':
                raise ValueError('RSS unavailable')
            rows = [(e.findtext('title'), e.findtext('link'), e.findtext('pubDate'), None)
                    for e in root.findall('./channel/item')]
        elif name == 'B站':
            rows = [(unescape(re.sub('<[^>]+>', '', x['title'])),
                     'https://www.bilibili.com/video/'+x['bvid'], x['pubdate'], x.get('play'))
                    for x in json.loads(raw)['data']['result']]
        elif name == 'V2EX':
            rows = [(x['title'], x['url'], x['created'], x.get('replies')) for x in json.loads(raw)]
        else:
            rows = [(x['title'], 'https://www.reddit.com'+x['permalink'], x['created_utc'], x.get('score'))
                    for x in (v['data'] for v in json.loads(raw)['data']['children'])]
        hits = [dict(title=t, url=u, published=d, metric=m) for t,u,d,m in rows
                if u and u.startswith('https://') and re.search(
                    'mystery|神秘|连送|送什么|predictions?|jeu mystère|cadeau', t or '', re.I)]
        return dict(channel=name, url=url, status='ok',
                    leads=sorted(hits, key=lambda x: x['metric'] or 0, reverse=True)[:5])
    except Exception as exc:
        return dict(channel=name, url=url, status='需网页补查', error=str(exc)[:150])


def artwork(slot, folder):
    errors = []
    for kind in ('OfferImageWide', 'OfferImageTall', 'VaultClosed'):
        image = next((x for x in slot['images'] if x['type'] == kind), None)
        if not image or not re.fullmatch(r'https://cdn[0-9]*\.epicgames\.com/[^\s]+', image['url']):
            continue
        try:
            from PIL import Image
            raw = read(image['url'])
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                im = Image.open(io.BytesIO(raw), formats=['JPEG', 'PNG', 'WEBP'])
                if im.width*im.height > 16000000:
                    raise ValueError('image too large')
                im.thumbnail((800, 600))
                im = im.convert('RGB')
            digest = hashlib.sha256(raw).hexdigest()
            path = folder/(digest+'.png')
            im.save(path)
            palette = im.quantize(colors=6)
            rgb = palette.getpalette()
            colors = ['#'+bytes(rgb[j*3:j*3+3]).hex() for _,j in sorted(palette.getcolors(), reverse=True)]
            small = im.convert('L').resize((9,8))
            bits = ''.join('1' if small.getpixel((x,y)) > small.getpixel((x+1,y)) else '0'
                           for y in range(8) for x in range(8))
            return dict(**image, sha256=digest, dhash=bits, colors=colors, preview=str(path))
        except ImportError:
            return dict(error='Pillow unavailable', url=image['url'])
        except Exception as exc:
            errors.append(str(exc)[:140])
    return dict(error=errors or ['没有可用官方图片'])


def research(slot, folder, start, current):
    local = start.date()
    west = local-timedelta(days=1) if start.hour < 8 else local
    label = slot['label'].split(' - ')[0]
    queries = [f'site:{site} Epic "{label}" {west} {current} predictions'
               for site in ('reddit.com/r/EpicGamesPC','reddit.com/r/FreeGameFindings')]
    queries += [f'site:{site} Epic {local.year}年{local.month}月{local.day}日 神秘游戏 线索 猜测'
                for site in ('heybox.cn','tieba.baidu.com','bilibili.com','v2ex.com')]
    queries += [f'site:dealabs.com jeu mystère Epic {west} billbil-kun',
                f'site:x.com/billbil_kun Epic Games {west} mystery']
    with ThreadPoolExecutor(max_workers=6) as pool:
        art = pool.submit(artwork, slot, folder)
        channels = list(pool.map(channel, FEEDS))
    return dict(image=art.result(), feeds=channels, queries=queries)
