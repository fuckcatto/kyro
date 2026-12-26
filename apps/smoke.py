"""Offline interface smoke test. Run with playwright and Chromium installed."""
import threading, os
from playwright.sync_api import sync_playwright
import app
from test_native_achievements import FakeClient
rows=FakeClient().list()
rows[0].update(hidden=True,name='Secret')
app.state.update(games=[dict(id='620',name='Test game',minutes=45,installed=True)],achievements={'620':rows})
srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel=os.getenv('BROWSER_CHANNEL','chrome'))
    p=browser.new_page()
    errors=[]
    p.on('pageerror',lambda err:errors.append(str(err)))
    p.set_default_timeout(3000)
    def mock(route):
        action=route.request.url.split('/')[-1]
        if action=='state':return route.continue_()
        route.fulfill(json=rows if action=='achievements' else {})
    p.route('**/api/*',mock)
    p.route('https://**',lambda r:r.abort())
    p.goto(f'http://127.0.0.1:{srv.server_port}/')
    p.get_by_text('Open game',exact=True).click()
    p.get_by_text('Select visible').click()
    assert p.get_by_text('3 selected').is_visible()
    assert 'Secret' not in p.locator('body').inner_text()
    p.get_by_text('Clear',exact=True).click()
    p.get_by_placeholder('Search achievements…').fill('Hidden')
    p.get_by_text('Select visible').click()
    assert p.get_by_text('1 selected').is_visible()
    p.keyboard.press('Control+k')
    p.get_by_placeholder('Search by name or App ID…').fill('620')
    p.get_by_text('1 of 1 games').wait_for()
    for width in (680,1220):
        p.set_viewport_size(dict(width=width,height=780))
        for page in p.evaluate('Object.keys(pages)'):
            p.evaluate('(id)=>nav(id)',page)
            assert p.evaluate("document.querySelector('main').scrollWidth<=document.querySelector('main').clientWidth+1"),(width,page)
    assert not errors,errors
    browser.close()
srv.shutdown()
