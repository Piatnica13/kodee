"""Capture pages independently, then exercise the catalogue through visible controls."""
import argparse
import json
from pathlib import Path
import traceback

from playwright.sync_api import sync_playwright, expect

METRICS = """() => {
 const rect = e => {const r=e.getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}};
 const grid=document.querySelector('#productGrid, #Contener3');
 const text=document.querySelector('#text1');
 const container=document.querySelector('#Con1Text');
 return {
  title:document.title, h1:[...document.querySelectorAll('h1')].map(e=>e.textContent.trim()),
  width:innerWidth, scrollWidth:document.documentElement.scrollWidth,
  grid:grid?{columns:getComputedStyle(grid).gridTemplateColumns,rect:rect(grid),
   cards:[...grid.children].map(rect)}:null,
  hero:text?{text:rect(text),container:rect(container),padding:getComputedStyle(text).padding,
   textInset:rect(text).x-rect(container).x+parseFloat(getComputedStyle(text).paddingLeft)}:null,
  links:[...document.querySelectorAll('#productGrid a,.catalog-nav a,.product-contact a,.con3a')].slice(0,8)
   .map(e=>({text:e.textContent.trim(),color:getComputedStyle(e).color,rect:rect(e)})),
  fonts:[...document.fonts].map(f=>({family:f.family,status:f.status})),
  brokenImages:[...document.images].filter(e=>e.complete&&!e.naturalWidth).map(e=>e.src),
  resources:performance.getEntriesByType('resource').map(e=>({url:e.name,bytes:e.transferSize,duration:e.duration})),
  performance:window.previewVitals||{}
 };
}"""


def run(args):
    out = Path(args.output) / args.label
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        except Exception:
            (out / 'launch-error.txt').write_text(traceback.format_exc())
            raise
        try:
            api = browser.new_context().request.get(args.base + '/api/products').json()
            coin = next(p['slug'] for p in api if p['category'] == 'Монеточка')
            pages = {'home':'/', 'shop':'/shop', 'samolet':'/product/samolet',
                     'engraving':'/product/' + coin}
            if args.label != 'reference':
                pages.update(pendants='/category/Кулон', coins='/category/Монеточка')
                if args.label not in ['before', 'reference']:
                    pages['bracelets']='/braslety-na-niti'
            if args.only:
                pages = {name:path for name,path in pages.items() if name in args.only.split(',')}
            for width in (390, 1440):
                for name, path in pages.items():
                    key = f'{name}-{width}'
                    context = browser.new_context(viewport={'width':width,'height':900}, reduced_motion='reduce')
                    # Do not count local QA as real visits or send analytics.
                    context.route('**/*', lambda route: route.abort() if any(host in route.request.url
                        for host in ['googletagmanager.com','google-analytics.com','mc.yandex.']) else route.continue_())
                    page = context.new_page()
                    errors, failed = [], []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.on('response', lambda response: failed.append([response.status,response.url]) if response.status>=400 else None)
                    page.add_init_script("""window.previewVitals={cls:0};
                      new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)window.previewVitals.cls+=e.value})).observe({type:'layout-shift',buffered:true});
                      new PerformanceObserver(l=>{window.previewVitals.lcp=l.getEntries().at(-1).startTime}).observe({type:'largest-contentful-paint',buffered:true});""")
                    try:
                        page.goto(args.base + path, wait_until='networkidle')
                        page.evaluate('document.fonts.ready')
                        page.screenshot(path=str(out / f'{key}-initial.png'), full_page=True)
                        results[key] = page.evaluate(METRICS)
                        if name in ('samolet', 'engraving'):
                            gallery = page.locator('#productImgsDiv')
                            box = gallery.bounding_box()
                            assert box and box['height'] > 100, 'Product gallery has collapsed'
                            results[key]['gallery'] = box
                            if width == 390:
                                menu_box = page.locator('#productMenuDiv').bounding_box()
                                assert menu_box['y'] >= box['y'] + box['height'], 'Gallery overlaps product options'
                                images = page.locator('.productFotos')
                                if images.count() > 1:
                                    page.locator('#profilGalochka2').click()
                                    expect(images.nth(1)).to_have_css('opacity', '1')
                                    expect(images.first).to_have_css('opacity', '0')
                                    page.screenshot(path=str(out / f'{key}-gallery-next.png'))
                        if name == 'shop':
                            page.locator('#productGrid').scroll_into_view_if_needed()
                            page.wait_for_timeout(1000)
                            page.screenshot(path=str(out / f'{key}-grid.png'))
                        links = page.locator('#productGrid a:visible,.catalog-nav a:visible,.product-contact a:visible,.con3a:visible')
                        if links.count():
                            link = links.first
                            link.hover()
                            results[key]['hoverColor'] = link.evaluate('e=>getComputedStyle(e).color')
                            # Reach a card by actual keyboard navigation.
                            page.goto(args.base + path, wait_until='networkidle')
                            for _ in range(100):
                                page.keyboard.press('Tab')
                                if page.evaluate("document.activeElement.matches('#productGrid a,.catalog-nav a,.product-contact a,.con3a')"):
                                    break
                            results[key]['keyboardFocus'] = page.evaluate("({tag:document.activeElement.tagName,href:document.activeElement.getAttribute('href'),outline:getComputedStyle(document.activeElement).outline,color:getComputedStyle(document.activeElement).color})")
                            assert page.evaluate("document.activeElement.matches('#productGrid a,.catalog-nav a,.product-contact a,.con3a')"), 'No relevant link reached with Tab'
                            page.screenshot(path=str(out / f'{key}-focus.png'))
                    except Exception:
                        results.setdefault(key,{})['error'] = traceback.format_exc()
                        page.screenshot(path=str(out / f'{key}-error.png'), full_page=True)
                    finally:
                        results.setdefault(key,{}).update(jsErrors=errors,httpErrors=failed)
                        context.close()
                        (out / 'measurements.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
                if args.only and 'shop' not in args.only.split(','):
                    continue
                # Independent context: a filter failure cannot destroy page captures.
                context = browser.new_context(viewport={'width':width,'height':900})
                context.route('**/*', lambda route: route.abort() if any(h in route.request.url for h in
                    ['googletagmanager.com','google-analytics.com','mc.yandex.']) else route.continue_())
                page = context.new_page()
                key = f'filter-{width}'
                try:
                    page.goto(args.base + '/shop', wait_until='networkidle')
                    page.screenshot(path=str(out / f'{key}-before.png'), full_page=True)
                    expect(page.locator('#productGrid > article:visible')).to_have_count(min(12,len(api)))
                    if len(api)>12:
                        page.locator('#shopBthMore').click()
                    expect(page.locator('#productGrid > article:visible')).to_have_count(len(api))
                    page.locator('#Divfiltr').click()
                    page.locator('#ShopDivIdКатегория').click()
                    checkbox = page.locator('input[data-value="Кулон"]')
                    expect(checkbox).not_to_be_checked()
                    page.locator('label.ShopFiltersItems',has_text='Кулон').click()
                    expect(checkbox).to_be_checked()
                    page.screenshot(path=str(out / f'{key}-selected.png'), full_page=True)
                    page.locator('#BockMenuDivBthShow').click()
                    expected = {'/product/'+p['slug'] for p in api if p['category']=='Кулон'}
                    expect(page.locator('#productGrid > article:visible')).to_have_count(min(12,len(expected)))
                    if len(expected)>12:
                        page.locator('#shopBthMore').click()
                    actual=set(page.locator('#productGrid > article:visible a').evaluate_all('els=>els.map(e=>e.getAttribute("href"))'))
                    assert actual == expected, {'missing':list(expected-actual),'extra':list(actual-expected)}
                    expect(checkbox).to_be_checked()
                    page.screenshot(path=str(out / f'{key}-applied.png'), full_page=True)
                    results[key]={'all':len(api),'pendants':len(actual),'passed':True}
                    page.locator('#Divfiltr').click()
                    page.locator('#BockMenuBthSbros').click()
                    expect(page.locator('#productGrid > article:visible')).to_have_count(min(12,len(api)))
                    expect(checkbox).not_to_be_checked()
                except Exception:
                    results[key]={'error':traceback.format_exc(),'passed':False}
                    page.screenshot(path=str(out / f'{key}-error.png'), full_page=True)
                finally:
                    context.close()
                    (out / 'measurements.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
            # Full crawlability with scripts disabled, preserving screenshot evidence.
            context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900})
            page=context.new_page()
            page.goto(args.base+'/shop')
            page.screenshot(path=str(out/'shop-390-no-js.png'),full_page=True)
            results['no-js']={'cards':page.locator('#productGrid > article').count()}
            if args.label != 'reference':
                assert results['no-js']['cards'] == len(api)
            context.close()
            (out/'measurements.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
        finally:
            browser.close()
    if any('error' in value or value.get('jsErrors') or value.get('httpErrors') for value in results.values()):
        raise SystemExit('Some checks failed; see measurements.json and error screenshots')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default='http://127.0.0.1:5000')
    parser.add_argument('--label',default='after')
    parser.add_argument('--output',default='artifacts/seo-mobile')
    parser.add_argument('--chrome',default='/usr/bin/google-chrome')
    parser.add_argument('--only',help='Comma-separated pages: home,shop,samolet,engraving,pendants,coins,bracelets')
    run(parser.parse_args())
