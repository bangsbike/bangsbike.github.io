"""자전거마다 페이지를 만듭니다: bike/<자전거 번호>/index.html, bike/index.html, sitemap.xml
data/products.json(휠로그가 올림)과 spec.json 을 읽기만 합니다. 실행: python3 tools/pages.py"""
import datetime, html, json, re, shutil
from pathlib import Path

R = Path(__file__).resolve().parent.parent
SITE = 'https://bangsbike.com'
TEL = '070-8064-8271'
e = lambda v: html.escape(str(v), quote=True)
load = lambda f, d: json.loads((R / f).read_text(encoding='utf-8')) if (R / f).exists() else d

more = load('spec.json', {})
ITEMS = []
for i in load('data/products.json', {}).get('items') or []:
    if not isinstance(i, dict) or not i.get('name'): continue
    if not re.fullmatch(r'[\w-]{4,40}', str(i.get('id', ''))): continue
    if not re.fullmatch(r'data/photos/[\w.-]+\.(jpe?g|png|webp)', str(i.get('photo') or ''), re.I): continue
    if re.search('아동|어린이|주니어|유아', str(i.get('type') or '')): continue
    ITEMS.append(i)
if not ITEMS: raise SystemExit('자전거 목록이 비어 있어 아무것도 바꾸지 않았습니다.')


def title(i):
    b, n = str(i.get('brand') or '').strip(), str(i['name']).strip()
    return n if not b or n.startswith(b) else f'{b} {n}'

def year(i):
    y = str(i.get('year') or '')
    return y + '년식' if re.fullmatch(r'\d{4}', y) else ''

def inch(i):
    v = str(i.get('inch') or '').strip()[:12]
    return v + '인치' if re.fullmatch(r'\d+(\.\d+)?', v) else v

def colors(i): return ', '.join(str(c) for c in (i.get('colors') or []) if c)

def spec(i):
    s = i.get('spec') or more.get(i['id']) or []
    return [(str(r[0] or '').strip(), str(r[1]).strip()) for r in s if isinstance(r, list) and len(r) > 1 and str(r[1] or '').strip()][:40]

def pic(i):
    f = 'img/ph/' + Path(i['photo']).stem + '.webp'
    return '/' + (f if (R / f).exists() else i['photo'])

def price(i):
    p = i.get('price')
    return f'{p:,}원' + ('부터' if i.get('price_from') else '') if isinstance(p, int) and p > 0 else '가격 문의'

KIND = {'MTB': 'MTB(산악자전거)', '로드': '로드자전거', '미니벨로': '미니벨로(작은 바퀴 자전거)', '하이브리드': '하이브리드 자전거', '시티형': '시티형 자전거(생활자전거)'}
full = lambda i: ' '.join(x for x in (title(i), year(i)) if x)

HEAD = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#1d475f">
<meta property="og:type" content="website">
<meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="방스바이크">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{g}">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gothic+A1:wght@400;600;800&display=swap">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&text=%EB%B0%A9%EC%8A%A4%EB%B0%94%EC%9D%B4%ED%81%AC&display=swap">
<link rel="stylesheet" href="/bike/style.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<header class="top"><div class="w"><a class="name" href="/">방스바이크</a><a href="/bike/">자전거 전체</a><a class="t" href="tel:070-8064-8271">070-8064-8271</a></div></header>
<main class="w">
'''
FOOT = '''</main>
<footer><div class="w"><strong>방스바이크</strong><p>경기도 수원시 영통구 태장로 81, 101-1호 (빨간 「알톤스포츠 신영통점」 간판)<br><a href="tel:070-8064-8271">070-8064-8271</a></p><p><a href="/">홈페이지 처음으로</a> <a href="/bike/">자전거 전체</a> <a href="https://blog.naver.com/bangsbike">블로그</a> <a href="https://www.youtube.com/@bangsbike">유튜브</a></p></div></footer>
<nav class="bar" aria-label="바로 연락"><a class="b f" href="tel:070-8064-8271">전화하기</a><a class="b" href="/#visit">찾아오는 길</a></nav>
</body>
</html>
'''

def crumbs(*L):
    return {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': a, 'item': SITE + b} for n, (a, b) in enumerate(L, 1)]}

def ld(*g): return json.dumps({'@context': 'https://schema.org', '@graph': list(g)}, ensure_ascii=False).replace('<', '\\u003c')

def card(i):
    k = ', '.join(x for x in (inch(i), year(i), colors(i)) if x)
    return (f'<li{"" if i.get("stock") else " class=out"}><a href="/bike/{i["id"]}/"><span class="ph"><img src="{e(pic(i))}" alt="" loading="lazy" width="400" height="289">'
            f'{"" if i.get("stock") else "<b>품절</b>"}</span><strong>{e(title(i))}</strong><small>{e(k)}</small></a></li>')

def near(i):
    L = [x for x in ITEMS if x is not i and x.get('stock') and x.get('type') == i.get('type')]
    n = ITEMS.index(i)
    L.sort(key=lambda x: (x.get('brand') != i.get('brand'), (ITEMS.index(x) - n) % len(ITEMS)))
    return L[:4]

def page(i):
    t, y, c, S = title(i), year(i), colors(i), spec(i)
    kind = KIND.get(i.get('type'), str(i.get('type') or '자전거'))
    D = dict(S); wt = D.get('무게') or D.get('중량') or ''
    gear = next((v for k, v in S if k in ('변속시스템', '변속', '변속기')), '')
    d = f'{full(i)} {kind}. ' + (f'색상 {c}. ' if c else '') + (f'{gear}. ' if gear else '') + (f'무게 {wt}. ' if wt else '') + f'수원 영통 방스바이크에서 직접 보고 고르세요. {TEL}'
    u = f'{SITE}/bike/{i["id"]}/'
    g = [crumbs(('방스바이크', '/'), ('자전거 전체', '/bike/'), (full(i), f'/bike/{i["id"]}/'))]
    if isinstance(i.get('price'), int) and i['price'] > 0:
        g.append({'@type': 'Product', 'name': full(i), 'image': f'{SITE}/{i["photo"]}', 'brand': {'@type': 'Brand', 'name': i.get('brand') or ''},
                  'offers': {'@type': 'Offer', 'price': i['price'], 'priceCurrency': 'KRW', 'url': u, 'availability': 'https://schema.org/' + ('InStock' if i.get('stock') else 'OutOfStock'), 'seller': {'@id': SITE + '/#store'}}})
    info = [('종류', kind), ('바퀴', inch(i)), ('연식', y), ('색상', c), ('가격', price(i))]
    o = HEAD.format(t=e(f'{full(i)} | 수원 영통 방스바이크'), d=e(d), u=u, g=f'{SITE}/{e(i["photo"])}', ld=ld(*g))
    o += f'<p class="cr"><a href="/">방스바이크</a> &rsaquo; <a href="/bike/">자전거 전체</a></p>\n<article data-id="{i["id"]}">\n<div class="big"><img src="{e(pic(i))}" alt="{e(full(i))} {e(c)}" width="900" height="650" fetchpriority="high"></div>\n<div class="sum"><h1>{e(t)}</h1>\n'
    o += f'<p class="st{"" if i.get("stock") else " no"}">{"매장에 있어요" if i.get("stock") else "지금은 품절이에요"}</p>\n<dl>' + ''.join(f'<div><dt>{a}</dt><dd>{e(b)}</dd></div>' for a, b in info if b) + '</dl>\n'
    o += f'<div class="go"><a class="b f" href="tel:{TEL}">전화로 물어보기</a><a class="b" href="/#visit">찾아오는 길</a></div>\n<p class="n">온누리상품권으로 살 수 있어요. 매장에서 직접 보고 고르세요.</p></div>\n</article>\n'
    o += f'<section><h2>{e(t)} 스펙</h2>\n'
    if S: o += '<table>' + ''.join(f'<tr><th scope="row">{e(a)}</th><td>{e(b)}</td></tr>' if a else f'<tr><td colspan="2">{e(b)}</td></tr>' for a, b in S) + '</table>\n'
    else: o += f'<p>자세한 스펙은 준비하고 있어요. 궁금한 점은 <a href="tel:{TEL}">{TEL}</a>로 물어봐 주세요.</p>\n'
    o += '</section>\n<section><h2>사신 뒤에도 방스바이크에서</h2>\n<p>방스바이크는 판매와 수리를 같이 하는 매장이에요. 타시다가 불편한 곳이 생기면 가져오세요. 다른 매장에서 산 자전거도 예약 없이 봐 드려요.</p>\n<p>11월~2월은 오전 10시~오후 7시, 월요일은 쉬어요. 3월~10월은 오전 10시~오후 8시, 둘째·넷째 월요일은 쉬어요.</p></section>\n'
    N = near(i)
    if N: o += f'<section><h2>매장에 있는 다른 {e(i.get("type") or "자전거")}</h2>\n<ul class="ls">' + ''.join(map(card, N)) + '</ul></section>\n'
    return o + '<script src="/bike/live.js" defer></script>\n' + FOOT

def listing():
    T = [x for x in ('전기자전거', 'MTB', '로드', '미니벨로', '하이브리드', '시티형')]
    T += sorted({str(i.get('type') or '그 밖의 자전거') for i in ITEMS} - set(T))
    d = f'수원 영통 방스바이크에 있는 자전거 {len(ITEMS)}종. 전기자전거, MTB, 로드, 미니벨로를 사진과 스펙으로 비교해 보세요. {TEL}'
    o = HEAD.format(t='자전거 전체 | 수원 영통 방스바이크', d=e(d), u=SITE + '/bike/', g=SITE + '/img/share.jpg', ld=ld(crumbs(('방스바이크', '/'), ('자전거 전체', '/bike/'))))
    o += '<p class="cr"><a href="/">방스바이크</a></p>\n<h1>자전거 전체</h1>\n<p class="n">자전거를 누르면 사진과 스펙이 나와요.</p>\n'
    for k in T:
        L = sorted((i for i in ITEMS if str(i.get('type') or '그 밖의 자전거') == k), key=lambda i: not i.get('stock'))
        if L: o += f'<section><h2>{e(k)}</h2>\n<ul class="ls">' + '\n'.join(map(card, L)) + '</ul></section>\n'
    return o + FOOT

def main():
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()
    sm = (R / 'sitemap.xml').read_text(encoding='utf-8') if (R / 'sitemap.xml').exists() else ''
    was = dict(re.findall(r'<loc>([^<]+)</loc><lastmod>([^<]+)', sm))
    home = was.get(SITE + '/', today)
    out, U = {'bike/index.html': listing()}, [(SITE + '/', home)]
    for i in ITEMS: out[f'bike/{i["id"]}/index.html'] = page(i)
    n = 0
    for f, s in out.items():
        p, u = R / f, SITE + '/' + f[:-len('index.html')]
        same = p.exists() and p.read_text(encoding='utf-8') == s
        if not same: p.parent.mkdir(parents=True, exist_ok=True); p.write_text(s, encoding='utf-8'); n += 1
        U.append((u, was.get(u, today) if same else today))
    ids = {i['id'] for i in ITEMS}
    for p in (R / 'bike').iterdir():
        if p.is_dir() and p.name not in ids: shutil.rmtree(p); n += 1
    (R / 'bike/list.json').write_text(json.dumps(sorted(ids)) + '\n', encoding='utf-8')
    (R / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in U) + '</urlset>\n', encoding='utf-8')
    print(f'자전거 {len(ITEMS)}종, 바뀐 페이지 {n}개')

main()
