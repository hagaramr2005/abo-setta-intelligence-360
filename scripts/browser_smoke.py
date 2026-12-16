"""Optional real-browser acceptance test. Run against an explicitly started DEMO instance."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

PAGES = ('executive','sales','finance','customers','suppliers','inventory','forecast','actions','quality','etl','warehouse','reports')

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--base',default='http://127.0.0.1:8765');parser.add_argument('--output',default='runtime/browser-smoke');parser.add_argument('--executable');args=parser.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=args.executable)
        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(args.base);expect(page.locator('.demo-banner')).to_be_visible(timeout=15000)
        expect(page.locator('.kpi').first).to_be_visible();page.screenshot(path=out/'executive.png')
        page.locator('[data-action=copilot]').click();expect(page.locator('#copilot-result dl')).to_be_visible()
        page.locator('[data-filter=branch]').select_option('b1');expect(page.locator('.filter-count')).to_have_text('1');page.wait_for_function("!document.querySelector('.data-view')?.matches('[aria-busy=true]')")
        page.locator('[data-action=clear]').click();expect(page.locator('.filter-count')).to_have_count(0);page.wait_for_function("!document.querySelector('.data-view')?.matches('[aria-busy=true]')")
        page.locator('[data-kpi]').first.click();expect(page.locator('#drawer')).to_be_visible();page.locator('[data-action=close-drawer]').click()
        for key in PAGES:
            with page.expect_response(lambda r: f'/api/view/{key}' in r.url and r.status==200) if key != 'executive' else _noop():
                page.locator(f'[data-page={key}]').click()
            expect(page.locator('.demo-banner')).to_be_visible();expect(page.locator('.kpi').first).to_be_visible()
        page.locator('[data-page=sales]').click();page.wait_for_function("!document.querySelector('.data-view')?.matches('[aria-busy=true]')")
        search=page.locator('#table-invoices input[type=search]');search.fill('DEMO-0001');expect(page.locator('#table-invoices tbody')).to_contain_text('DEMO-0001');search.fill('')
        with page.expect_download() as downloaded: page.locator('#table-invoices a[download]').click()
        assert 'DEMO-' in downloaded.value.suggested_filename
        page.locator('[data-action=language]').click();expect(page.locator('html')).to_have_attribute('dir','rtl');page.screenshot(path=out/'arabic.png')
        page.set_viewport_size({'width':768,'height':1024});page.screenshot(path=out/'tablet.png')
        page.set_viewport_size({'width':390,'height':844});page.locator('[data-action=menu]').first.click();expect(page.locator('.sidebar')).to_have_class('sidebar show');page.screenshot(path=out/'mobile.png')
        page.emulate_media(media='print');expect(page.locator('.demo-banner')).to_be_visible();page.pdf(path=out/'print-demo.pdf')
        browser.close()
    assert not errors, errors
    print('Browser smoke checks completed.')

from contextlib import nullcontext as _noop
if __name__=='__main__': main()
