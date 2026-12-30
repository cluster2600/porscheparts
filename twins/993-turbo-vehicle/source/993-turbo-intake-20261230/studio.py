from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
    bundle='chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell'
    browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright'/bundle),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page=browser.new_page(viewport={'width':1430,'height':1060},offline=True)
    page.on('pageerror',lambda e: print(e))
    page.goto(Path('Vehicle.html').resolve().as_uri())
    page.set_viewport_size({'width':2048,'height':1170})
    page.add_style_tag(content='.hud{display:none!important}main{max-width:none!important;width:100%!important;margin:0!important}.layout{display:block!important}.stage canvas{width:100%!important;height:1010px!important}')
    for name,action in [('Studio',"az=.78;el=.186;zoom=.99"),('Profile',"$('back').click();az=-.84;el=.255;zoom=.95;document.querySelectorAll('#finishes button')[2].click()"),
                        ('Instruments',"choose('Cockpit');$('sample').value=444;displayRoad()"),
                        ('Intake',"choose('Intake');zoom=1.09"),
                        ('Ducts',"$('route').click();az=-1.57;el=.52;zoom=1.04"),
                        ('SideBridge',"$('side').click();az=-3.06;el=.07;zoom=1.21"),
                        ('Bay',"choose('Engine bay');az=-1.38;el=.74;zoom=1.03")]:
        page.evaluate('()=>{'+action+';draw()}')
        page.locator('#view').screenshot(path=name+'.png')
        assert page.evaluate('()=>gl.getError()===gl.NO_ERROR')
    browser.close()
