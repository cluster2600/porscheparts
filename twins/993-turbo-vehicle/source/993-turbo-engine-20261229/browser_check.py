from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 for engine,exe in [('chromium','chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell'),('webkit','webkit-2405/pw_run.sh')]:
    browser=getattr(pw,engine).launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright'/exe),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'] if engine=='chromium' else [])
    tab=browser.new_page(viewport={'width':1440,'height':985},offline=True)
    errors=[]
    tab.on('pageerror',lambda err:errors.append(str(err)))
    tab.set_default_timeout(5000)
    tab.goto(Path('index.html').resolve().as_uri())
    assert not errors and not tab.is_visible('#no3d')
    assert '540.0' in tab.inner_text('#operating') and '125.5' in tab.inner_text('#speed')
    assert tab.locator('#results tr').count()==6 and '28.776' in tab.inner_text('#results')
    assert tab.evaluate('()=>g.getError()===g.NO_ERROR')
    if engine=='chromium':
        tab.screenshot(path='Preview.png',full_page=True)
    tab.click('[data-rpm="5750"]')
    assert '300.0' in tab.inner_text('#operating')
    tab.check('#raw')
    assert tab.locator('#graph circle').count()==87
    tab.select_option('#gear','6')
    assert '259.1' in tab.inner_text('#speed'),tab.inner_text('#speed')
    tab.click('[data-rpm="6720"]')
    assert '—' in tab.inner_text('#operating') and '17.11' in tab.inner_text('#mean')
    tab.click('#cyl6')
    tab.click('#tdc')
    assert tab.input_value('#angle')=='120'
    assert 'No. 6 · Right · 0°' in tab.inner_text('#cylinder')
    tab.click('#overlap')
    assert tab.input_value('#angle')=='480' and 'both valves' in tab.inner_text('#valves')
    tab.click('#above')
    tab.click('#liners')
    assert tab.locator('.tag:visible').count()==6
    tab.click('#tag3')
    assert tab.inner_text('#cylinder').startswith('No. 3')
    tab.click('#solo')
    assert tab.locator('.tag:visible').count()==1
    tab.click('#end')
    tab.click('#play')
    tab.wait_for_function("document.getElementById('angle').value!='480'")
    tab.click('#play')
    assert tab.inner_text('#play')=='Play'
    tab.click('#solo')
    tab.click('#reset')
    tab.click('#tdc')
    tab.click('[data-rpm="2500"]')
    assert '450.0' in tab.inner_text('#operating')
    assert tab.evaluate('()=>g.getError()===g.NO_ERROR')
    if engine=='chromium':
        tab.locator('#viewport').screenshot(path='barrels.png')
    for width in [390,320,768,1280]:
        tab.set_viewport_size({'width':width,'height':844})
        tab.wait_for_function('()=>Math.abs(C.width-C.clientWidth*devicePixelRatio)<2')
        assert tab.evaluate("()=>document.body.scrollWidth<=window.innerWidth"),width
        assert tab.evaluate("()=>[...document.querySelectorAll('#order button')].every(b=>b.scrollWidth<=b.clientWidth+1)"),width
        if width==390 and engine=='webkit':
            tab.screenshot(path='mobile.png')
    assert not errors,errors
    print(engine,'offline controls, chart, motion, WebGL and 320–1440 px layouts passed')
    browser.close()
