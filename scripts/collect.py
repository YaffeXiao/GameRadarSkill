"""Read-only public storefront samples. Python 3.9+, curl. No account needed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from html import unescape
import json
import re
import subprocess
import preferences as prefs

TZ = timezone(timedelta(hours=8))
URL = {
    'steam': 'https://store.steampowered.com/api/featuredcategories?cc=cn&l=schinese',
    'steam-free': 'https://store.steampowered.com/search/?specials=1&maxprice=free&cc=cn&l=schinese',
    'epic': 'https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=zh-CN&country=CN&allowCountries=CN',
    'gog': 'https://catalog.gog.com/v1/catalog?limit=48&order=desc:trending&discounted=eq:true&productType=in:game&countryCode=CN&currencyCode=CNY&locale=zh-Hans',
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


def teaser_images(item, items):
    """Keep attribution and flag assets shared by multiple promotion cards."""
    def links(card):
        for image in card.get('keyImages') or []:
            url = image.get('url') or ''
            if re.match(r'^https://cdn[0-9]*[.]epicgames[.]com/', url):
                yield image.get('type'), url

    shared = {url for other in items if other is not item for _, url in links(other)}
    return [dict(type=kind, url=url, shared=url in shared) for kind, url in links(item)
            if kind in ('OfferImageWide', 'OfferImageTall', 'VaultClosed', 'DieselStoreFrontWide')]


def epic_preview(data, now):
    """Separate upcoming slots from redeemable games. Signals are not proof."""
    reasons = []
    if now.month == 12 or (now.month == 1 and now.day <= 10):
        reasons.append('年末核查窗口')
    slots = []
    if data:
        items = json.loads(data)['data']['Catalog']['searchStore']['elements']
        for item in items:
            title = item.get('title') or ''
            hidden = bool(re.search(r'mystery game|神秘游戏|神秘遊戲', title, re.I))
            promo = item.get('promotions') or {}
            for key in ('promotionalOffers', 'upcomingPromotionalOffers'):
                for group in promo.get(key, []):
                    for window in group.get('promotionalOffers', []):
                        try:
                            start, end = (datetime.fromisoformat(window[k].replace('Z', '+00:00'))
                                          for k in ('startDate', 'endDate'))
                            if not start < end or end <= now:
                                continue
                        except (KeyError, ValueError, TypeError, AttributeError):
                            continue
                        discount = window.get('discountSetting') or {}
                        if not hidden and (discount.get('discountType') != 'PERCENTAGE'
                                           or discount.get('discountPercentage') != 0):
                            continue
                        if hidden:
                            reasons.append('神秘游戏卡')
                        if re.search(r'holiday sale|假日特卖|圣诞连送', title, re.I):
                            reasons.append('节日活动卡')
                        if timedelta(hours=23) <= end-start <= timedelta(hours=25):
                            reasons.append('约24小时的赠送窗口')
                        if start > now:
                            slots.append(dict(label=title, hidden=hidden,
                                              images=teaser_images(item, items) if hidden else [],
                                              start_cn=start.astimezone(TZ).isoformat(timespec='minutes'),
                                              end_cn=end.astimezone(TZ).isoformat(timespec='minutes')))
    return dict(signals=list(dict.fromkeys(reasons)), upcoming=sorted(slots, key=lambda x: x['start_cn']),
                source_url=URL['epic'], check_page='https://store.epicgames.com/zh-CN/free-games')


def epic(data):
    now = datetime.now(TZ)
    for x in json.loads(data)['data']['Catalog']['searchStore']['elements']:
        title = x.get('title') or ''
        if not title or re.search(r'mystery game|神秘游戏|神秘遊戲', title, re.I):
            continue
        price = (x.get('price') or {}).get('totalPrice') or {}
        original = price.get('originalPrice')
        if price.get('currencyCode') != 'CNY' or price.get('discountPrice') != 0:
            continue
        if type(original) not in (int, float) or original < 0:
            continue
        # Vaulted giveaway cards can report zero for both prices.
        if original == 0 and not any(
                (c.get('path') or '').split('/')[0] == 'freegames'
                for c in x.get('categories') or []):
            continue
        slug = next((m['pageSlug'] for m in x.get('offerMappings') or []
                     if m.get('pageSlug')), x.get('productSlug'))
        url = 'https://store.epicgames.com/zh-CN/' + (
            'p/'+slug if slug and slug != '[]' else 'free-games')
        for group in (x.get('promotions') or {}).get('promotionalOffers') or []:
            for window in group.get('promotionalOffers') or []:
                try:
                    start, end = (datetime.fromisoformat(window[k].replace('Z', '+00:00'))
                                  for k in ('startDate', 'endDate'))
                    if not start <= now < end:
                        continue
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue
                extra = dict(start_cn=start.astimezone(TZ).isoformat(timespec='minutes'),
                             base_game=x.get('offerType')=='BASE_GAME' or (
                                 x.get('offerType')=='OTHERS' and any(
                                     c.get('path')=='games' for c in x.get('categories') or [])))
                if original > 0:
                    row = offer(title, url, original/100, 0, end=end, note=x.get('offerType', ''))
                    if row:
                        yield dict(row, **extra)
                    continue
                setting = window.get('discountSetting') or {}
                if setting.get('discountType') == 'PERCENTAGE' and setting.get('discountPercentage') == 0:
                    yield dict(**extra, title=title, url=url, currency='CNY', original=None, price=0,
                               off_pct=None, kind='零元待核验',
                               end_cn=end.astimezone(TZ).isoformat(timespec='minutes'),
                               note='活动卡未提供原价，核对官方商品页的版本和永久领取资格')


def gog(data):
    for game in json.loads(data)['products']:
        price = game.get('price') or {}
        old, new = price.get('baseMoney') or {}, price.get('finalMoney') or {}
        if game.get('productType') != 'game' or old.get('currency') != 'CNY' or new.get('currency') != 'CNY':
            continue
        link = game.get('storeLink', '')
        if link.startswith('https://www.gog.com/'):
            genres = '、'.join(g['name'] for g in game.get('genres', []))
            yield offer(game['title'], link, float(old['amount']), float(new['amount']), note=genres)


def ubi(data):
    for card in data.split('<a class="thumb-link"')[1:]:
        link = re.search(r'href="(/cn/[^"]+)"', card)
        name = re.search(r'title="前往产品：([^"]+)"', card)
        prices = re.findall(r'class="price-(?:sales|item)[^"]*">\s*&yen;([\d,.]+)', card)
        meta = re.search(r'data-tc100="([^"]+)"', card)
        if name and link and len(prices) >= 2:
            now, old = [float(n.replace(',', '')) for n in prices[:2]]
            edition = json.loads(unescape(meta[1])).get('edition','') if meta else ''
            if 'data-freeplay="true"' in card:
                if now == 0:
                    continue
                edition += ' · 含限时试玩，非赠送'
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


PARSERS = {'steam': steam, 'steam-free': steam_free, 'epic': epic,
           'gog': gog, 'ubi': ubi, 'xbox': xbox}
SOURCES = {'steam': ['steam', 'steam-free'], 'epic': ['epic'], 'psn': [],
           'gog': ['gog'], 'ubisoft': ['ubi'], 'xbox': ['xbox']}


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
        extra = {'epic_preview': epic_preview(data, datetime.now(TZ))} if key == 'epic' else {}
        return dict(source=key, **extra, status='样本' if rows else '未提取到候选，需网页复查',
                    items=list(rows.values()))
    except Exception as err:
        extra = {'epic_preview': epic_preview(None, datetime.now(TZ))} if key == 'epic' else {}
        return dict(source=key, **extra, status='需网页复查', error=str(err)[:220], items=[])


def select_sources(settings):
    keys = dict.fromkeys(k for p in settings['platforms'] for k in SOURCES[p])
    if settings['mode'] == 'deals':
        for key in ('steam-free', 'epic'):
            keys.pop(key, None)
    if settings['mode'] == 'free':
        keys.pop('steam', None)
    return list(keys)


def matches(row, settings):
    if not row['price']:
        return settings['mode'] != 'deals'
    cap = settings['max_'+row['currency'].lower()]
    return (settings['mode'] != 'free' and row['off_pct'] >= settings['min_off']
            and (cap is None or row['price'] <= cap))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', choices=list(URL), nargs='+', help='Raw sources, overrides platforms')
    parser.add_argument('--defaults', action='store_true', help='Ignore saved preferences this time')
    parser.add_argument('--no-update-check', action='store_true', help='Skip public GitHub version check')
    prefs.options(parser)
    args = parser.parse_args()
    if args.sources and args.platforms:
        parser.error('请只指定 --sources 或 --platforms')
    try:
        settings = prefs.validate({**({} if args.defaults else prefs.read()), **prefs.overrides(args)})
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    keys = args.sources or select_sources(settings)
    if args.sources:
        settings['platforms'] = [p for p, sources in SOURCES.items() if set(keys).intersection(sources)]
    update = None
    with ThreadPoolExecutor(max_workers=6) as pool:
        if not args.no_update_check and not prefs.disabled_updates():
            import updates
            update = pool.submit(updates.check)
        samples = list(pool.map(fetch, keys))
    for sample in samples:
        if sample['source'] == 'epic' and not sample.get('error'):
            try:
                import forecast
                sample['forecast'] = forecast.prepare(sample)
            except Exception as exc:
                sample['forecast_error'] = str(exc)[:200]
        if sample['items']:
            sample['items'] = [r for r in sample['items'] if matches(r, settings)]
            if not sample['items']:
                sample['status'] = '当前样本没有符合筛选的条目'
    notice = update.result() if update else None
    print(json.dumps(dict(**({'update_available': notice} if notice else {}), time_cn=datetime.now(TZ).isoformat(timespec='minutes'),
                          settings=settings, web_check=settings['platforms'], samples=samples),
                     ensure_ascii=False, indent=2))
