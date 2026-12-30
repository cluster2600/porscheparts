from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 for browser_name,bundle in [('chromium','chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell'),('webkit','webkit-2405/pw_run.sh')]:
    browser=getattr(pw,browser_name).launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright'/bundle),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'] if browser_name=='chromium' else [])
    page=browser.new_page(viewport={'width':1500,'height':1040},offline=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(Path('Vehicle.html').resolve().as_uri())
    assert not errors,errors
    assert page.evaluate('()=>!!gl && gl.getError()===gl.NO_ERROR && objects.length===car.info.mesh_count')
    for mode in ['Exterior','Cutaway','Drivetrain','Suspension','Electrical','Cockpit','Engine bay','Intake']:
        page.locator('#views button',has_text=mode).click()
        assert page.evaluate("()=>gl.getError()===gl.NO_ERROR && parseInt($('count').textContent)>5")
        if browser_name=='chromium':
            page.screenshot(path='vehicle-'+mode.split()[0]+'.png')
    assert page.is_checked('#intake') and page.is_visible('#route')
    fitted=page.evaluate("()=>parseInt($('count').textContent)")
    page.uncheck('#intake')
    assert page.is_disabled('#route') and 'Original' in page.inner_text('#sceneTitle')
    assert page.evaluate("()=>parseInt($('count').textContent)")==fitted-7
    page.check('#intake')
    page.check('#route')
    assert 'Carbon bridge' in page.inner_text('#sceneTitle')
    page.click('#side')
    assert page.evaluate('()=>flat&&Math.abs(az+Math.PI)<.001')
    page.click('#reset')
    assert page.evaluate("()=>parseInt($('count').textContent)===objects.filter(o=>['Engine','Intake','Bay'].includes(o.kind)).length")
    page.check('#ghost')
    assert page.evaluate('()=>gl.getError()===gl.NO_ERROR')
    page.uncheck('#intake')
    assert not page.is_checked('#route')
    page.check('#intake')
    page.locator('#views button',has_text='Engine bay').click()
    assert page.evaluate('()=>gl.getUniform(gl.getParameter(gl.CURRENT_PROGRAM),uniform.section)')
    page.check('#ghost')
    assert not page.evaluate('()=>gl.getUniform(gl.getParameter(gl.CURRENT_PROGRAM),uniform.section)')
    page.locator('#views button',has_text='Exterior').click()
    page.click('#expand')
    assert page.get_attribute('#expand','aria-pressed')=='true'
    page.click('#wheelFocus')
    assert page.evaluate('()=>focusWheel && objects.filter(o=>o.spin).length===44 && objects.filter(o=>o.name==="BrakeCaliper").every(o=>!o.spin)')
    if browser_name=='chromium':
        page.locator('#view').screenshot(path='vehicle-Wheel.png')
    page.click('#back')
    if browser_name=='chromium':
        page.locator('#view').screenshot(path='vehicle-Rear.png')
    for option in page.locator('#finishes button').all():
        option.click()
        assert page.inner_text('#tone')==option.get_attribute('title')
    page.click('#lamps')
    page.click('#orbit')
    assert page.evaluate("()=>!focusWheel&&gl.getError()===gl.NO_ERROR&&$('lamps').checked")
    page.click('#expand')
    page.click('#lock')
    assert page.inner_text('#rack')=='60'
    page.click('#bump')
    assert page.inner_text('#right')=='80'
    page.click('#neutral')
    assert page.inner_text('#rack')=='0'
    for key in ('top','side','under','orbit','ghost'):
        page.click('#'+key)
    page.select_option('#plug','X4/3')
    assert '10 contacts' in page.inner_text('#location')
    assert page.evaluate("()=>mode==='Electrical' && gl.getError()===gl.NO_ERROR")
    page.click('#play')
    page.wait_for_function("()=>+$('frame').value>1")
    page.click('#play')
    page.locator('#views button',has_text='Cockpit').click()
    page.select_option('#rate','0.1')
    page.click('#drive')
    page.wait_for_function("()=>+$('sample').value>1")
    page.click('#drive')
    page.evaluate("()=>{$('sample').value=444;displayRoad()}")
    assert page.evaluate("()=>dialSpeed===255 && Math.abs(dialRpm-car.drive[444].rpm)<.01 && Math.abs(rotorPhase-2*Math.PI*(car.drive[444].distance_m%car.info.road_inputs.circ_m)/car.info.road_inputs.circ_m)<1e-8")
    assert '255.0' in page.inner_text('#roadpanel') and page.locator('#roadpanel b').count()==15
    assert page.evaluate("()=>car.drive.filter(r=>r.gear && r.reservoir_central_C && r.k16_proxy_rpm).length===400")
    page.evaluate("()=>{$('sample').value=car.drive.findIndex(r=>r.gear===0);displayRoad()}")
    assert 'Shift' in page.inner_text('#roadpanel') and page.locator('#roadpanel b').last.inner_text()=='—'
    assert page.evaluate('()=>dialRpm>3000 && dialRpm<6250 && gl.getError()===gl.NO_ERROR')
    page.locator('#views button',has_text='Exterior').click()
    for width in [960,390,320]:
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate('()=>document.documentElement.scrollWidth<=innerWidth'),width
    page.set_viewport_size({'width':1280,'height':900})
    for fragment,view in [('bridge','Intake'),('bay','Engine bay'),('scoops','Intake')]:
        page.goto(Path('Vehicle.html').resolve().as_uri()+'#'+fragment)
        page.reload()
        assert page.evaluate("()=>mode")==view and page.is_checked('#route')==(fragment=='bridge')
        assert page.evaluate("()=>gl.getError()===gl.NO_ERROR")
    page.select_option('#plug','X60')
    assert page.locator('#contacts a').count()==21
    assert 'untraced' in page.locator('#contacts a').nth(10).get_attribute('title')
    page.locator('#contacts a').nth(3).click()
    page.wait_for_selector('#wireRows tr')
    assert page.input_value('#wireQuery')=='X60 #4' and 'P0236' in page.inner_text('#wireRows')
    assert page.locator('#wireRows tr').count()==2
    assert not errors,errors
    print(browser_name,'passed eight views, direct links, intake comparison, carbon bridge, deck section, five finishes, lights, zoom, wheels, pose, connector, instruments, road replay and 320–1500 px layouts')
    browser.close()
