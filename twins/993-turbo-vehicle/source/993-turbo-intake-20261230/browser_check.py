from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 for engine,exe in [('chromium','chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell'),('webkit','webkit-2405/pw_run.sh')]:
    browser=getattr(pw,engine).launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright'/exe),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'] if engine=='chromium' else [])
    tab=browser.new_page(viewport={'width':1440,'height':985},offline=True)
    errors=[]
    tab.on('pageerror',lambda err:errors.append(str(err)))
    tab.set_default_timeout(35000)
    tab.goto(Path('index.html').resolve().as_uri())
    assert not errors and not tab.is_visible('#no3d')
    assert '540.0' in tab.inner_text('#operating') and '125.5' in tab.inner_text('#speed')
    assert tab.locator('#results tr').count()==6 and '28.776' in tab.inner_text('#results')
    assert tab.evaluate('()=>g.getError()===g.NO_ERROR')
    if engine=='chromium':
        tab.screenshot(path='Preview.png')
    assert tab.locator('#modes button').count()==22
    for panel in ('assembly','case','heads','valves','cams','turbo','rotors','air','cooling','fuel','output','mounts','hardware','assist','panels','aux','tail','layout','rack','electrical','oil'):
        tab.click('#v'+panel)
        assert tab.evaluate("()=>[...enabled].every(k=>meshes.some(m=>m.kind===k))")
        assert tab.evaluate('()=>g.getError()===g.NO_ERROR')
        if engine=='chromium' and panel in ('assembly','valves','oil','tail','layout','rack','assist','electrical'):
            tab.locator('#viewport').screenshot(path=panel+'.png')
    tab.click('#oilOverlay')
    assert tab.evaluate("()=>enabled.has('CamL') && enabled.has('K16')")
    def slide(key,v):
        tab.locator('#'+key).evaluate("(elem,v)=>{elem.value=v;elem.dispatchEvent(new Event('input'))}",v)
    for t in (20,82,83,109,110,125):
        slide('temp',t)
        assert tab.evaluate("()=>visible('Cooling')")==(t>=83)
        assert tab.evaluate("()=>visible('Bypass')")==(t<83)
        assert ('Fan threshold reached' in tab.inner_text('#coolState'))==(t>=110)
    for p in (0,2.9,3,5.2,5.3,8.9,9,10):
        slide('pressure',p)
        for k,u in [('Jets',3),('Relief',5.3),('Safety',9)]:
            assert tab.evaluate("k=>visible(k)",k)==(p>=u)
    slide('temp',90);slide('pressure',4)
    tab.click('#comparison summary')
    assert tab.evaluate("()=>[...document.images].length==5 && [...document.images].every(i=>i.naturalWidth===300)")
    if engine=='chromium':
        tab.locator('#dry').screenshot(path='circuit.png')
    assert tab.locator('#register button').count()==55
    tab.fill('#query','993 105 419 52')
    assert 'Exhaust valves' in tab.inner_text('#register') and '99310541952' in tab.inner_text('#catalogue')
    assert tab.locator('#mesh option').count()==tab.evaluate('data.objects.length+1')
    tab.click('#catalogue button')
    assert tab.evaluate("()=>focusNames.has('ValveHeadE1')")
    tab.click('#register button')
    assert tab.evaluate("()=>enabled.size===6 && enabled.has('ValveE6') && focusNames.size===6")
    tab.fill('#query','')
    tab.fill('#query','999 707 320 40')
    assert 'Two oil return seals' in tab.inner_text('#catalogue')
    tab.click('#catalogue button')
    assert 'Estimated position' in tab.inner_text('#qual')
    tab.click('#host')
    assert tab.evaluate("()=>focusNames.has('PET166') && focusNames.has('ShellR')")
    tab.click('#host')
    assert tab.evaluate("()=>focusNames.size===1")
    tab.click('#review')
    assert '180 rows' in tab.inner_text('#matchPET')
    tab.fill('#query','PET304')
    tab.click('#catalogue button')
    tab.click('#host')
    assert tab.evaluate("()=>focusNames.has('AirDeflectors')")
    if engine=='chromium':tab.locator('#viewport').screenshot(path='guides.png')
    tab.fill('#query','')
    for key,target in [('1960','AssistReservoir'),('2127','RecoveryPump'),('1699','Headers'),('712','PET712')]:
        tab.click('[data-example="'+key+'"]')
        assert tab.evaluate("k=>focusNames.has(k)",target)
        if key=='1699':assert tab.evaluate("()=>['TurbineL','TurbineR','HotFlanges','PET1786'].every(k=>focusNames.has(k))")
        if engine=='chromium':tab.locator('#viewport').screenshot(path='detail'+key+'.png')
    tab.select_option('#mesh','PET1795')
    tab.click('#host')
    assert tab.evaluate("()=>focusNames.has('WastegatesL') && focusNames.has('WastegatesR')")
    tab.select_option('#scope','recent')
    assert '17 rows' in tab.inner_text('#matchPET')
    tab.select_option('#scope','vehicle')
    assert '3 rows' in tab.inner_text('#matchPET')
    tab.click('#catalogue button')
    assert tab.evaluate("()=>enabled.has('Vehicle') && focusNames.has('RackPorts')")
    tab.select_option('#scope','option')
    assert '7 rows' in tab.inner_text('#matchPET')
    assert tab.locator('#placedPart option').count()==16
    for key in tab.locator('#placedPart option').evaluate_all('opts=>opts.slice(1).map(o=>o.value)'):
        tab.select_option('#placedPart',key)
        assert tab.evaluate("k=>focusNames.has(k) && pressed('host') && !document.getElementById('host').hidden && meshes.some(m=>m.name===k) && centre.every((v,i)=>Math.abs(v-(data.objects.find(m=>m.name===k).bounds[0][i]+data.objects.find(m=>m.name===k).bounds[1][i])/2)<.001)",key)
        if engine=='chromium' and key in ('PET931','PET1768','PET1954','PET2176','PET1110','PET1132'):
            tab.locator('#viewport').screenshot(path=key+'.png')
    assert tab.locator('#route option').count()==47
    tab.select_option('#route','Cleaner to clutch vent')
    tab.click('#host')
    assert tab.evaluate("()=>focusNames.has('CleanerBody') && focusNames.has('ClutchVent')")
    if engine=='chromium':tab.locator('#viewport').screenshot(path='cleaner.png')
    assert tab.evaluate("""()=>{
        for (const r of data.routes) {
            $('route').value=r.name
            $('route').dispatchEvent(new Event('change'))
            if(reviewItem.route!==r || !focusNames.has(r.mesh) || !centre.every(Number.isFinite))return false
            $('host').click()
            if(![...focusNames].every(k=>meshes.some(m=>m.name===k)) || g.getError()!==g.NO_ERROR)return false
        }
        return true
    }""")
    print(engine,'46 route selections, supports and vehicle / equipment partitions passed')
    assert tab.locator('#pins button').count()==88
    assert tab.locator('#wire option').count()==55
    assert tab.locator('#wireRows tr').count()==1115
    assert 'X60 · 21 contacts' in tab.inner_text('#areaRows')
    assert tab.evaluate("""()=>{
        for(const btn of $('plan').querySelectorAll('button')){
            btn.click()
            if(!btn.id.endsWith(gridCell(data.locations[+$('location').value])))return false
        }
        for(const r of data.locations){
            locate(r)
            if(!$('areaRows').firstChild.textContent.startsWith(r.name))return false
        }
        locate(data.locations.find(r=>r.name==='X60'))
        return true
    }""")
    if engine=='chromium':tab.locator('#locator').screenshot(path='locations.png')
    print(engine,'vehicle grid and all connector and component entries passed')
    assert tab.locator('#smallGaps button').count()==6
    assert tab.evaluate("""()=>{
        for(const btn of $('smallGaps').children){
            btn.click()
            if(!reviewItem.pair||focusNames.size!==2||!centre.every(Number.isFinite)||g.getError()!==g.NO_ERROR)return false
        }
        return true
    }""")
    tab.fill('#wireQuery','X3')
    assert tab.locator('#wireRows tr').count()==10
    tab.fill('#wireQuery','X60 #4')
    assert tab.locator('#wireRows tr').count()==2 and 'BoostCycleValve' in tab.inner_text('#wireRows')
    tab.fill('#wireQuery','X4/3')
    assert 'No recorded terminal' in tab.inner_text('#pinTrace')
    tab.fill('#wireQuery','K11')
    assert 'Rear shift valve' in tab.inner_text('#wireRows') and 'Condenser blower' in tab.inner_text('#wireRows')
    tab.fill('#wireQuery','Oil pressure sender')
    assert tab.locator('#wireRows button').first.inner_text()=='Oil pressure'
    tab.click('#clearPin')
    tab.click('#pin57')
    assert 'X60 / 4' in tab.inner_text('#pinTrace') and 'BoostCycleValve / 2' in tab.inner_text('#pinTrace')
    assert tab.locator('#issues p').count()==14
    tab.click('#pin34')
    assert tab.locator('#wireRows tr').count()==3
    assert tab.locator('#wireRows button').all_text_contents()==['Charge temperature','Throttle position','Cylinder head temperature']
    tab.click('#pin7')
    assert tab.locator('#wireRows tr').count()==0
    tab.click('#pin31')
    assert 'Cylinder 6' in tab.inner_text('#wireRows')
    tab.click('#wireRows button')
    assert tab.input_value('#wire')=='Injector 6'
    tab.click('#clearPin')
    tab.fill('#wireQuery','F22')
    assert 'rating unresolved' in tab.inner_text('#wireRows')
    tab.click('#clearPin')
    if engine=='chromium':tab.locator('#electrics').screenshot(path='connectors.png')
    assert tab.evaluate("""()=>{
        for(const r of data.wires){
            showWire(r)
            if($('wire').value!==r.name||reviewItem.route!==r||!focusNames.has(r.mesh))return false
            $('host').click()
            if(!r.context.split(' ').every(k=>focusNames.has(k))||g.getError()!==g.NO_ERROR)return false
        }
        return true
    }""")
    print(engine,'88 DME pin selectors, circuit filter and all 54 wiring views with context passed')
    tab.select_option('#scope','')
    assert tab.evaluate("""()=>{
        const isolated=new Set()
        for(const [name,a] of byMesh){
          isolate({...a,id:statusName[a.status],plates:a.plate})
          if(focusNames.size!==1 || !focusNames.has(name) || !centre.every(Number.isFinite)
             || ![...enabled].every(visible) || !(modes.part[2]>0) || g.getError()!==g.NO_ERROR)return false
          isolated.add(name)
        }
        return isolated.size===145
    }""")
    print(engine,'isolated all 145 reviewed groups')
    tab.select_option('#mesh','CoolingBlades')
    assert tab.evaluate("()=>focusNames.has('CoolingBlades')")
    tab.fill('#query','')
    tab.click('#next')
    assert '41–80' in tab.inner_text('#page')
    tab.click('#prev')
    assert '1–40' in tab.inner_text('#page')
    for i in ['CS-001','IC-001','CT-001','CY-001','CR-001','PS-001','SN-007','TR-002']:
        tab.fill('#query',i)
        tab.click('#register button')
        assert tab.evaluate("()=>g.getError()===g.NO_ERROR && focusNames.size && centre.every(Number.isFinite)")
    tab.fill('#query','')
    slide('sweep',800)
    assert '—' in tab.inner_text('#turboStats') and '—' in tab.inner_text('#heatStats')
    slide('sweep',5750)
    assert tab.input_value('#rpm')=='5750' and '103227' in tab.inner_text('#turboStats')
    assert '51.1' in tab.inner_text('#oilStats')
    slide('sweep',6250)
    assert '133.7' in tab.inner_text('#heatStats')
    tab.select_option('#scenario','high')
    assert '178.3' in tab.inner_text('#heatStats')
    tab.select_option('#scenario','low')
    assert '105.0' in tab.inner_text('#heatStats')
    tab.select_option('#scenario','central')
    if engine=='chromium':tab.locator('#bench').screenshot(path='sweep.png')
    tab.click('#vcams')
    slide('angle',360)
    assert '-180.0°' in tab.inner_text('#camRead')
    assert '1.11' in tab.inner_text('#lift') and '1.27' in tab.inner_text('#lift')
    tab.click('#vcrank')
    print(engine,'22 views, scan projections, cam angle, thermostat, bypass, fan, jets, relief and safety boundaries passed')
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
        tab.click('#vassembly')
    tab.click('#vassembly')
    for width in [390,320,768,1280]:
        tab.set_viewport_size({'width':width,'height':844})
        tab.wait_for_function('()=>Math.abs(C.width-C.clientWidth*devicePixelRatio)<2')
        assert tab.evaluate("()=>document.body.scrollWidth<=window.innerWidth"),width
        assert tab.evaluate("()=>[...document.querySelectorAll('#order button')].every(b=>b.scrollWidth<=b.clientWidth+1)"),width
        if width==390 and engine=='webkit':
            tab.screenshot(path='mobile.png')
    assert not errors,errors
    print(engine,'register isolation, PET links, 24 placements and 46 hose routes, intake dial target, three-case selector, offline controls, chart, motion, WebGL and 320–1440 px layouts passed')
    browser.close()
