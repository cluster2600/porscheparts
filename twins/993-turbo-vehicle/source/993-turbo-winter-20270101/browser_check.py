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
        assert '17.4 min' in page.locator('#results').inner_text()
        assert '16.8 min' in page.locator('#cold').inner_text() and '14.1 min' in page.locator('#cold').inner_text()
        page.check('#hold')
        assert '34.7 min' in page.locator('#cold').inner_text()
        page.check('#frost')
        assert '34.7 min' not in page.locator('#cold').inner_text()
        page.uncheck('#hold')
        page.uncheck('#frost')
        page.locator('#switch').click()
        assert page.locator('#image').get_attribute('src')=='Placement.png'
        page.locator('#switch').click()
        assert page.locator('#image').get_attribute('src')=='Ducts.png'
        assert page.evaluate("document.querySelector('img').decode().then(()=>true)")
        page.select_option('#fan','VA11')
        assert '51.1 min' in page.locator('#results').inner_text()
        page.evaluate("""() => {
          const all=[...document.querySelectorAll('select')];
          function check(i){
            if(i<all.length){
              for(let k=0;k<all[i].options.length;k++){all[i].selectedIndex=k;check(i+1)}
            } else {
              update();
              if(document.querySelectorAll('#results tbody tr').length!==3 || document.querySelector('main').innerText.includes('NaN'))throw Error('Missing value')
            }
          }
          check(0);
        }""")
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
        print(name,'OK 4 cold modes and 72 combinations, renders, small viewport')
        browser.close()
