"""Read-only public storefront samples. Python 3.9+, curl. No account needed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from html import unescape
import json
import re
import subprocess

TZ = timezone(timedelta(hours=8))
URL = {
    'steam': 'https://store.steampowered.com/api/featuredcategories?cc=cn&l=schinese',
    'steam-free': 'https://store.steampowered.com/search/?specials=1&maxprice=free&cc=cn&l=schinese',
    'epic': 'https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=zh-CN&country=CN&allowCountries=CN',
    'ubi': 'https://store.ubisoft.com/cn/deals',
    'xbox': 'https://www.xbox.com/zh-HK/games/browse/DynamicChannel.GameDeals',
}


def offer(name, url, old, now, currency='CNY', end=None, note=''):
    if end and end <= datetime.now(TZ):
        return
    if old > now >= 0:
        return dict(title=name, url=url, currency=currency, original=old, price=now,
                    off_pct=round(100*(old-now)/old, 2),
                    kind='零元待核验' if now == 0 else '折扣候选',
                    end_cn=end.astimezone(TZ).isoformat(timespec='minutes') if end else None,
                    note=note)


def steam(data):
    for x in json.loads(data)['specials']['items']:
        if x['type'] == 0 and x['currency'] == 'CNY' and x['discounted']:
            end = x.get('discount_expiration')
            yield offer(x['name'], f"https://store.steampowered.com/app/{x['id']}/?cc=cn",
                        x['original_price']/100, x['final_price']/100,
                        end=datetime.fromtimestamp(end, TZ) if end else None)


def steam_free(data):
    if 'search_results' not in data:
        raise ValueError('缺少搜索结果区')
    for link, card in re.findall(r'<a\s+href="(https://store\.steampowered\.com/app/\d+/)[^"]*"([^>]*search_result_row.*?)</a>', data, re.S):
        title = re.search(r'class="title">([^<]+)', card)
        old = re.search(r'discount_original_price">¥([\d,.]+)', card)
        if title and old and 'data-discount="100"' in card and 'data-price-final="0"' in card:
            yield offer(unescape(title[1]), link+'?cc=cn', float(old[1].replace(',', '')), 0,
                        note='检查是否为 DLC、试玩或需本体')


def epic(data):
    def dt(s):
        return datetime.fromisoformat(s.replace('Z', '+00:00'))
    for x in json.loads(data)['data']['Catalog']['searchStore']['elements']:
        p = x['price']['totalPrice']
        if p['currencyCode'] != 'CNY' or p['discountPrice'] != 0 or not p['originalPrice']:
            continue
        for group in (x.get('promotions') or {}).get('promotionalOffers', []):
            for window in group['promotionalOffers']:
                if dt(window['startDate']) <= datetime.now(TZ) < dt(window['endDate']):
                    slug = next((m['pageSlug'] for m in x.get('offerMappings') or [] if m.get('pageSlug')), x.get('productSlug'))
                    url = 'https://store.epicgames.com/zh-CN/' + ('p/'+slug if slug else 'free-games')
                    yield offer(x['title'], url, p['originalPrice']/100, 0,
                                end=dt(window['endDate']), note=x.get('offerType', ''))


def ubi(data):
    for card in data.split('<a class="thumb-link"')[1:]:
        link = re.search(r'href="(/cn/[^"]+)"', card)
        name = re.search(r'title="前往产品：([^"]+)"', card)
        prices = re.findall(r'class="price-(?:sales|item)[^"]*">\s*&yen;([\d,.]+)', card)
        meta = re.search(r'data-tc100="([^"]+)"', card)
        if name and link and len(prices) >= 2:
            now, old = [float(n.replace(',', '')) for n in prices[:2]]
            edition = json.loads(unescape(meta[1])).get('edition','') if meta else ''
            yield offer(unescape(name[1]), 'https://store.ubisoft.com'+link[1], old, now, note=edition)


def xbox(data):
    items = json.JSONDecoder().raw_decode(data.split('"productSummaries":',1)[1])[0]
    for x in items.values():
        for p in x['specificPrices'].get('purchaseable', []):
            if p['currency'] != 'HKD' or p['eligibilityInfo']['eligibility'] != 'None':
                continue
            date = p.get('endDateUtc')
            end = datetime.strptime(date, '%m/%d/%Y %H:%M:%S').replace(tzinfo=timezone.utc) if date else None
            yield offer(x['title'], 'https://www.xbox.com/zh-HK/games/store/_/'+x['productId'],
                        p['msrp'], p['listPrice'], 'HKD', end,
                        x['productKind']+' '+','.join(x['availableOn']))


PARSERS = dict(zip(URL, (steam, steam_free, epic, ubi, xbox)))


def fetch(key):
    try:
        result = subprocess.run(['curl','-q','-fsSL','--proto','=https','--max-time','18',
                                 '--max-redirs','3','-w','\n%{url_effective}',URL[key]],
                                capture_output=True, timeout=21)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors='replace')[:200])
        data, final = result.stdout.decode().rsplit('\n', 1)
        if final != URL[key]:
            raise ValueError('跳转需核对 '+final)
        rows = {r['url']:r for r in PARSERS[key](data) if r}
        return dict(source=key, status='样本' if rows else '未提取到候选，需网页复查',
                    items=list(rows.values()))
    except Exception as err:
        return dict(source=key, status='需网页复查', error=str(err)[:220], items=[])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', choices=list(URL), nargs='+', default=list(URL))
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=5) as pool:
        print(json.dumps(dict(time_cn=datetime.now(TZ).isoformat(timespec='minutes'),
                              samples=list(pool.map(fetch, args.sources))), ensure_ascii=False, indent=2))
