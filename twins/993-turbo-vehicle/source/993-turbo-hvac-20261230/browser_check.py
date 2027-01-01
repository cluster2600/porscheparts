from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    for name in ('chromium','webkit'):
        browser=getattr(pw,name).launch()
        page=browser.new_page(viewport={'width':1360,'height':1080},offline=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(Path('index.html').resolve().as_uri())
        assert not errors,errors
        if name=='chromium':page.screenshot(path='Overview.png',full_page=True)
        for j in range(4):
            page.locator('#modes button').nth(j).click()
            for a in ['75','100','115','175','240']:
                page.select_option('#amps',a)
                assert page.locator('#results .track').count()==2
                assert ('NaN' not in page.locator('main').inner_text()) and not errors
            for k in range(page.locator('#parts button').count()):
                page.locator('#parts button').nth(k).click()
                assert page.locator('#section rect').count()>=1
            page.locator('#offset').press('ArrowRight')
        page.locator('#modes button').first.click()
        page.select_option('#amps','100')
        assert '13.6' in page.locator('#results').inner_text() and '33.3' in page.locator('#results').inner_text()
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
        print(name,'OK all 4 modes, 5 current levels, sections, narrow viewport')
        browser.close()
