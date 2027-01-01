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
    assert page.evaluate("()=>mode==='Parts'&&design===initial&&part.id==='CoolingFan'")
    assert not page.is_visible('#roadStudy')
    assert page.locator('#part option').count()==50 and page.locator('#rows button').count()==50
    if page.is_visible('#flat'):
        assert 'G3550' in page.inner_text('#rows')
        assert page.evaluate("()=>el>1&&part.paths.length>=114")
    assert page.evaluate("""()=>car.catalog.every(r=>{
      const mask=+Object.keys(builds).find(k=>builds[k]===r.model)
      return r.paths.length>0&&r.paths.length===r.boxes.length&&r.paths.every(p=>objects.some(o=>(o.mask&mask)&&o.path===p))
    })""")
    if browser_name=='chromium':page.screenshot(path='Parts.png',clip={'x':0,'y':0,'width':1500,'height':945})
    page.select_option('#mesh',index=1)
    assert page.evaluate("()=>objects.filter(show).length===1 && parseInt($('count').textContent)===1")
    page.select_option('#mesh',index=0)
    checked=page.evaluate("""()=>{
      const ids=new Set()
      for(const button of document.querySelectorAll('#rows button')){
        const id=button.dataset.id
        button.click()
        const visible=objects.filter(show)
        if(id!==part.id || !part.active || !visible.length || visible.length!==part.paths.length || parseInt($('count').textContent)!==visible.length || ![...centre,...span].every(Number.isFinite) || !part.paths.every(p=>visible.some(o=>o.path===p)) || !$('behavior').textContent || !$('limit').textContent)throw Error(id)
        ids.add(id)
      }
      return ids.size
    }""")
    assert checked==50
    print(browser_name,checked,'groups with all meshes and active builds',flush=True)
    page.select_option('#part','MagnesiumWheels')
    assert page.evaluate("()=>design===4&&part.id==='MagnesiumWheels'")
    page.select_option('#part','Wheels')
    assert page.evaluate("()=>design===2&&part.id==='Wheels'")
    page.click('#alt')
    assert page.evaluate("()=>design===4&&part.id==='MagnesiumWheels'")
    assert 'Dual mass reference' in page.inner_text('#rows')
    page.locator('#rows [data-id="CoolingFan"]').click()
    assert page.evaluate("()=>design===4&&part.id==='CoolingFan'")
    if page.is_visible('#flat'):
        page.click('#flat')
        assert page.evaluate("()=>design===8&&part.model==='GTFlatFan'&&el>1&&objects.filter(show).length===part.paths.length")
    page.click('#standard')
    assert page.evaluate("()=>mode==='Exterior'&&design===1&&!$('tools').offsetWidth&&!$('inspect').offsetWidth")
    assert not page.is_visible('#windows') and not page.is_visible('#bridge') and not page.is_visible('#cooling')
    assert page.evaluate("()=>[...document.querySelectorAll('a')].filter(a=>a.href.startsWith('file:')).every(a=>a.href.length>10)")
    for url in page.evaluate("()=>[...document.links].map(a=>a.getAttribute('href')).filter(a=>!a.startsWith('http'))"):
        assert Path(url).is_file(),url
    assert page.locator('#decisions a').count()==9
    assert '-149 A' in page.inner_text('#margins') and '-45 A' in page.inner_text('#margins')
    page.select_option('#output','240')
    assert '16 A' in page.inner_text('#margins')
    page.select_option('#speed','6500')
    page.select_option('#torque','890')
    assert '712.1 N·m' in page.inner_text('#temperatures')
    if page.is_visible('#flat'):
        page.click('#flat')
        assert not page.is_visible('#contacts')
        assert page.is_visible('#windows') and page.is_visible('#bridge') and page.is_visible('#cooling')
        assert page.evaluate("""()=>{
            const intake=objects.filter(o=>o.kind==='Intake')
            return intake.length>=8 && intake.every(o=>o.mask===8) &&
              ['QuarterGlass','QuarterBright','QuarterShadow','QuarterRubber','CarbonSocket','CarbonBridge','RevealLip'].every(name=>intake.some(o=>o.name===name)) &&
              intake.some(o=>o.material===10) && intake.some(o=>o.material===9)
        }""")
        for view in ['Exterior','Panels','Windows','Bridge','Engine']:
            page.get_by_role('button',name=view,exact=True).click()
            assert page.is_visible('#intakeReport') and page.get_attribute('#intakeReport','href')=='rear_intake.md'
            assert page.evaluate("""()=>{
                const shown=objects.filter(show),body=shown.some(o=>o.path==='/Turbo/Exterior/body')
                const uniformValue=key=>gl.getUniform(gl.getParameter(gl.CURRENT_PROGRAM),uniform[key])
                return objects.filter(o=>o.kind==='Intake').every(show) &&
                  body===['Exterior','Panels','Windows'].includes(mode) && !!uniformValue('modified')===body &&
                  !uniformValue('windowPass')&&gl.getParameter(gl.DEPTH_WRITEMASK)&&!gl.isEnabled(gl.BLEND)&&
                  gl.getError()===gl.NO_ERROR && parseInt($('count').textContent)===shown.length
            }"""),view
            if view in ('Windows','Bridge'):
                print(browser_name,'GTFlatFan',view,page.evaluate("()=>objects.filter(show).length"),'meshes',flush=True)
                if browser_name=='chromium':
                    page.evaluate('window.scrollTo(0,0)')
                    page.screenshot(path=view+'.png',clip={'x':0,'y':0,'width':1500,'height':940})
            if view in ('Exterior','Panels','Windows','Bridge','Engine'):
                assert page.evaluate("()=>objects.filter(show).some(o=>o.path==='/Turbo/GT/Components/CoolingFan/WindowFeeds')")
            if view=='Windows':
                page.select_option('#side','left')
                assert page.evaluate("()=>camera()[2][1]>0 && az>2")
                page.select_option('#side','right')
                assert page.evaluate("()=>camera()[2][1]<0 && az<1")
            if view=='Bridge':
                assert page.evaluate("""()=>{
                    const paths=objects.filter(show).map(o=>o.path)
                    return ['/Turbo/Engine/Induction0/CleanerBody','/Turbo/Intake/CarbonBridge',
                      '/Turbo/GT/Components/CoolingFan/WindowFeeds','/Turbo/GT/Components/CoolingFan/FanGuide','/Turbo/GT/Components/ChargeCooling/LeftGuide',
                      '/Turbo/GT/Components/ChargeCooling/RightGuide','/Turbo/Trim/RearMetalGrille','/Turbo/Trim/RearPaintLip'].every(p=>paths.includes(p)) &&
                      paths.some(p=>p.includes('/G3550_P02/')) && !paths.some(p=>p.startsWith('/Turbo/Exterior/'))
                }""")
                assert 'isolated from the rear grille' in page.inner_text('#note')
                assert 'unpowered' in page.inner_text('#limit')
                page.select_option('#angle','top')
                assert page.evaluate('()=>el>1.5')
                page.select_option('#angle','cleaner')
                page.uncheck('#context')
                assert 'teal transition' in page.inner_text('#note')
                assert page.evaluate("()=>objects.filter(show).some(o=>o.name==='CarbonDrop')&&!objects.filter(show).some(o=>o.name==='QuarterGlass')")
                assert page.evaluate("()=>objects.filter(show).every(o=>o.kind==='Intake'||o.path.includes('/Engine/Induction0/'))")
                if browser_name=='chromium':page.screenshot(path='Cleaner.png',clip={'x':0,'y':0,'width':1500,'height':940})
                page.check('#context')
                page.select_option('#angle','rear')
        page.click('#cooling')
        assert page.is_visible('#coolingLayer') and not page.is_visible('#angle')
        assert page.is_visible('#roadStudy') and page.get_attribute('#roadStudy a','href')=='cooling.md'
        def check_road_speed(kmh):
            assert page.evaluate("""speed=>{
                const row=car.roadAir[speed/10],input=$('roadSpeed')
                return car.roadAir.length===31 && +input.value===speed && +input.min===0 && +input.max===300 && +input.step===10 &&
                  row.kmh===speed && $('roadKmh').textContent===speed+' km/h' &&
                  $('roadQ').textContent===row.q_Pa.toFixed(1)+' Pa' &&
                  ['adverse','equal','favourable'].every(k=>$(k).textContent===row[k+'_L_s'].toFixed(1)+' L/s' &&
                    $(k).classList.contains('reverse')===(row[k+'_L_s']<0))
            }""",kmh),kmh
        check_road_speed(0)
        page.evaluate("""()=>{const input=$('roadSpeed');input.value=200;input.dispatchEvent(new Event('input',{bubbles:true}))}""")
        check_road_speed(200)
        if browser_name=='chromium':
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path='RoadAir.png',clip={'x':0,'y':0,'width':1500,'height':1020})
        page.locator('#roadSpeed').press('End')
        check_road_speed(300)
        page.click('#roadReset')
        check_road_speed(0)
        print(browser_name,'road speed 0, 200, 300 km/h and reset passed',flush=True)
        for layer,shot in [('guides','Cooling'),('grille','Grille'),('throats','CoolingThroats')]:
            page.select_option('#coolingLayer',layer)
            assert page.evaluate("""layer=>{
                const shown=objects.filter(show),paths=new Set(shown.map(o=>o.path))
                return shown.every(o=>!['Exterior','Intake'].includes(o.kind)) &&
                  [...grillePaths].every(p=>paths.has(p)===(layer==='grille')) &&
                  [...guidePaths].every(p=>paths.has(p)===(layer!=='throats')) &&
                  ['LeftFins','RightFins'].every(n=>paths.has('/Turbo/Engine/Charge0/'+n)) &&
                  paths.has('/Turbo/GT/Components/CoolingFan/G3550_P02/Spinner') &&
                  (layer!=='throats'||el>1.5) &&
                  gl.getError()===gl.NO_ERROR && parseInt($('count').textContent)===shown.length
            }""",layer),layer
            assert 'combustion air filter' in page.inner_text('#note')
            assert 'unverified' in page.inner_text('#limit') and 'unpowered' in page.inner_text('#limit')
            print(browser_name,'GTFlatFan',layer,page.evaluate("()=>objects.filter(show).length"),'cooling meshes',flush=True)
            if browser_name=='chromium':
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=shot+'.png',clip={'x':0,'y':0,'width':1500,'height':940})
        page.select_option('#coolingLayer','feeds')
        assert page.evaluate("""()=>{
            const paths=new Set(objects.filter(show).map(o=>o.path))
            return paths.has('/Turbo/GT/Components/CoolingFan/WindowFeeds') &&
              paths.has('/Turbo/GT/Components/CoolingFan/G3550_P02/Spinner') &&
              paths.has('/Turbo/Intake/QuarterGlass') && !paths.has('/Turbo/Intake/CarbonBridge') &&
              !paths.has('/Turbo/Intake/CarbonSocket') && !paths.has('/Turbo/Trim/RearMetalGrille') &&
              parseInt($('count').textContent)===paths.size && gl.getError()===gl.NO_ERROR
        }""")
        assert 'stays isolated' in page.inner_text('#note') and 'split' in page.inner_text('#limit')
        if browser_name=='chromium':page.screenshot(path='WindowFeeds.png',clip={'x':0,'y':0,'width':1500,'height':940})
        page.select_option('#coolingLayer','guides')
        page.click('#gt')
        assert page.evaluate("()=>design===2 && mode==='Engine' && !objects.filter(show).some(o=>guidePaths.has(o.path))")
        assert not page.is_visible('#cooling') and not page.is_visible('#coolingLayer') and not page.is_visible('#roadStudy')
        page.click('#flat')
        page.click('#windows')
        page.click('#alt')
        assert page.evaluate("()=>design===4 && mode==='Exterior' && !objects.filter(show).some(o=>o.kind==='Intake')")
        assert not page.is_visible('#windows') and not page.is_visible('#bridge') and not page.is_visible('#cooling')
        page.click('#flat')
        page.click('#bridge')
        page.click('#gt')
        assert page.evaluate("()=>design===2 && mode==='Engine' && !objects.filter(show).some(o=>o.kind==='Intake')")
        page.click('#flat')
        page.get_by_role('button',name='Engine',exact=True).click()
        assert page.evaluate("()=>objects.filter(show).filter(o=>o.path.includes('/CoolingFan/G3550_P02/')).length>=114")
        assert page.is_visible('#fanReport') and page.get_attribute('#fanReport','href')=='flat_fan.md'
        assert page.is_visible('#fanWarning')==page.evaluate("()=>car.fanTieConflict!==false")
        assert 'Support ties intersect pistons. Keep unpowered.' in page.text_content('#fanWarning')
        assert page.evaluate("()=>car.catalog.filter(r=>r.model==='GTFlatFan'&&['CoolingFan','ChargeCooling','Alternator'].includes(r.id)).every(r=>r.paths.every(p=>objects.filter(show).some(o=>o.path===p)))")
        print(browser_name,'GTFlatFan',page.evaluate("()=>objects.filter(show).length"),'engine meshes including fan, charge and generator',flush=True)
        if browser_name=='chromium':page.screenshot(path='FlatEngine.png',clip={'x':0,'y':0,'width':1500,'height':850})
        page.click('#fanFit')
        assert '241 of 241' in page.inner_text('#limit')
        assert page.evaluate("()=>objects.filter(show).filter(o=>o.name.startsWith('TieBlade')).length===4")
        page.locator('#frame').press('End')
        if browser_name=='chromium':page.screenshot(path='FanFit.png',clip={'x':0,'y':0,'width':1500,'height':840})
        page.locator('#frame').press('Home')
        page.get_by_role('button',name='Induction',exact=True).click()
        assert 'central distributor is removed' in page.inner_text('#note')
        if browser_name=='chromium':page.screenshot(path='FlatInduction.png',clip={'x':0,'y':0,'width':1500,'height':850})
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
            assert page.evaluate("()=>!!gl.getUniform(gl.getParameter(gl.CURRENT_PROGRAM),uniform.zones)===(mode==='Panels'&&design!==1)")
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
    page.click('#flat' if page.is_visible('#flat') else '#gt')
    page.click('#inspect')
    page.select_option('#part','CoolingFan')
    page.evaluate("window.scrollTo(0,0)")
    assert page.evaluate('()=>document.documentElement.scrollWidth<=innerWidth && gl.getError()===gl.NO_ERROR')
    if browser_name=='chromium':page.screenshot(path='PartsMobile.png')
    assert page.evaluate("""()=>{
        touches.set(1,{clientX:0,clientY:0});touches.set(2,{clientX:100,clientY:0})
        c.onpointermove({pointerId:2,clientX:150,clientY:0})
        c.onpointerup({pointerId:1});c.onpointercancel({pointerId:2})
        return zoom===1.5&&touches.size===0
    }""")
    page.click('#reset')
    assert page.evaluate("()=>zoom===1")
    for view in ['windows','bridge','cooling']:
        page.evaluate("view=>location.hash=view",view)
        page.wait_for_function("view=>mode.toLowerCase()===view",arg=view)
        assert page.is_visible('#roadStudy')==(view=='cooling')
        if view=='cooling':
            page.locator('#roadSpeed').press('End')
            check_road_speed(300)
            assert page.evaluate("()=>$('roadStudy').scrollWidth<=$('roadStudy').clientWidth && document.documentElement.scrollWidth<=innerWidth")
            page.click('#roadReset')
            check_road_speed(0)
        assert page.evaluate('()=>document.documentElement.scrollWidth<=innerWidth && gl.getError()===gl.NO_ERROR')
    assert not errors,errors
    print(browser_name,'mobile inspector passed',flush=True)
    browser.close()
