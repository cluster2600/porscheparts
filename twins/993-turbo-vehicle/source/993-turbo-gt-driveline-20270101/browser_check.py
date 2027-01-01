from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 for browser_name in ('chromium','webkit'):
    browser=getattr(pw,browser_name).launch(args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'] if browser_name=='chromium' else [])
    page=browser.new_page(viewport={'width':1500,'height':1040},offline=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(Path('index.html').resolve().as_uri(),timeout=60000)
    assert not errors,errors
    assert page.evaluate("()=>!!gl&&gl.getError()===gl.NO_ERROR&&objects.length>800")
    assert page.locator('#rows .line').count()==73
    assert page.locator('#rows .tag').count()==50
    assert '22 standard and 0 GT' in page.text_content('#swept')
    assert page.evaluate("()=>mode==='AWD'&&design===2")
    assert page.locator('#decisions a').count()==9
    assert '3,398' in page.inner_text('#loadTable') and '1,359' in page.inner_text('#loadTable')
    assert '14.23 kW' in page.inner_text('#thermal') and '100 N·m below' in page.inner_text('#headroom')
    if browser_name=='chromium':page.locator('#driveStudy').screenshot(path='Loads.png')
    page.select_option('#ratios','Guard_1_to_4_concept')
    assert '3,115' in page.inner_text('#loadTable')
    page.select_option('#gear','6')
    assert '668' in page.inner_text('#loadTable')
    page.select_option('#gear','1')
    page.select_option('#ratios','G64.51')
    page.select_option('#share','0')
    assert '7,140' in page.inner_text('#loadTable')
    page.select_option('#bias','75pct')
    assert '8,779' in page.inner_text('#loadTable')
    page.select_option('#share','.05')
    page.select_option('#bias','equal')
    page.select_option('#factor','712')
    assert '4,448' in page.inner_text('#loadTable')
    assert '588 N·m above' in page.inner_text('#headroom')
    assert len(page.locator('#conflicts option').all())==22
    page.select_option('#group','Engine')
    assert page.locator('#rows .line').count()==7
    page.select_option('#group','')
    page.fill('#query','throttle')
    assert 0<page.locator('#rows .line').count()<73
    page.fill('#query','')
    assert '712.1' in page.inner_text('#result')
    page.locator('#kg').press('End')
    assert '433.3' in page.inner_text('#result')
    page.click('#clear')
    assert '505.1' in page.inner_text('#result')
    page.evaluate('window.scrollTo(0,0)')
    for car in ['standard','gt']:
        page.click('#'+car)
        assert page.is_visible('#contacts')==(car=='gt')
        for mode in ['Exterior','Panels','Cutaway','Engine','Section','Cranktrain','Induction','Cabin','Frunk','Clutch','AWD']+(['Routing'] if car=='gt' else []):
            page.get_by_role('button',name=mode,exact=True).click()
            count=page.evaluate("()=>objects.filter(show).length")
            assert count>5 and page.evaluate("()=>gl.getError()===gl.NO_ERROR && parseInt($('count').textContent)===objects.filter(show).length"),mode
            print(browser_name,car,mode,count,flush=True)
            assert page.evaluate("()=>!!gl.getUniform(gl.getParameter(gl.CURRENT_PROGRAM),uniform.zones)===(mode==='Panels'&&design===2)")
            if browser_name=='chromium' and (car=='gt' or mode=='Exterior'):
                page.locator('header').scroll_into_view_if_needed()
                page.screenshot(path=('Standard' if car=='standard' else mode)+'.png',clip={'x':0,'y':0,'width':1500,'height':850})
            if mode=='Cranktrain':
                page.click('#play')
                page.wait_for_function("()=>+$('frame').value>0")
                page.click('#play')
                page.locator('#frame').press('End')
                assert '720° /' in page.inner_text('#pose')
                page.locator('#frame').press('Home')
    page.select_option('#conflicts',index=1)
    assert 'Intended connection' in page.inner_text('#note')
    page.select_option('#conflicts',index=8)
    assert 'mm between' in page.inner_text('#note')
    assert page.evaluate('()=>objects.filter(show).length===37')
    page.click('#standard')
    assert page.evaluate("()=>mode==='Induction'&&design===1")
    page.set_viewport_size({'width':390,'height':844})
    page.get_by_role('button',name='Exterior',exact=True).click()
    page.click('#gt')
    page.locator('#view').press('ArrowLeft')
    page.click('#reset')
    assert page.evaluate('()=>document.documentElement.scrollWidth<=innerWidth && gl.getError()===gl.NO_ERROR')
    assert not errors,errors
    browser.close()
