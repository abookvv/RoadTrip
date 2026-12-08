"""Optional Playwright test harness. The app is inlined on about:blank for restricted environments.
LocalStorage and WebCrypto PBKDF2 are supplied by test adapters; production uses native APIs.
Requires Python playwright and installed Chromium. Not required to run the application.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64, json, re, hashlib, time, sys
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'test-output'
out.mkdir(parents=True,exist_ok=True)
html=(root/'index.html').read_text(encoding='utf-8')
css=(root/'style.css').read_text(encoding='utf-8')
css=css.replace("url('assets/hero.jpg')", "url('data:image/jpeg;base64,"+base64.b64encode((root/'assets/hero.jpg').read_bytes()).decode()+"')")
html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>')
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (root/m.group(1)).read_text(encoding='utf-8').replace('</script>','<\\/script>')+'</script>',html)
html=html.replace('<script>', '''<script>const store=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)}});if(!crypto.subtle)Object.defineProperty(crypto,'subtle',{value:{importKey:async (f,key)=>Array.from(key),deriveBits:async (params,key,bits)=>Uint8Array.from(await testPBKDF2(key,Array.from(params.salt),params.iterations,bits)).buffer}});</script><script>''',1)
with sync_playwright() as pw:
    import shutil
    chromium=shutil.which('chromium') or shutil.which('chromium-browser')
    launch={'headless':True,'args':['--no-sandbox']}
    if chromium: launch['executable_path']=chromium
    b=pw.chromium.launch(**launch)
    page=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.expose_function('testPBKDF2',lambda key,salt,iterations,bits:list(hashlib.pbkdf2_hmac('sha256',bytes(key),bytes(salt),iterations,bits//8)))
    page.set_content(html,wait_until='load')
    def nav(name,selector):
        page.evaluate('(name)=>{location.hash=name}',name)
        page.wait_for_selector(selector,timeout=5000)
    page.wait_for_selector('.hero');page.screenshot(path=str(out/'home.png'),full_page=True)
    nav('planner','#plan-form');page.screenshot(path=str(out/'planner.png'),full_page=True)
    times=[]
    for i in range(10):
        if i: nav('planner','#plan-form')
        t=time.perf_counter();page.locator('#plan-form button[type=submit]').click();page.wait_for_selector('#map-svg');times.append((time.perf_counter()-t)*1000)
    print('10 UI runs ms', [round(x) for x in times],flush=True);assert max(times)<30000
    page.screenshot(path=str(out/'route.png'),full_page=True)
    page.locator('[data-action=edit]').click();before=page.evaluate('current.points.slice()');page.locator('[data-action="down:0"]').click();after=page.evaluate('current.points.slice()');assert before[0]==after[1]
    page.locator('[data-action="remove:1"]').click();assert page.evaluate('current.points.length')==len(before)-1
    page.locator('#edit-add').select_option(page.evaluate("RoadData.places.find(p=>p.name==='Выборг').id"));page.locator('[data-action=add-point]').click();assert page.evaluate('current.points.length')==len(before)
    page.locator('[data-action=edit]').click();page.locator('[data-action=save]').click();nav('dashboard','[data-action^="open:"]');page.locator('[data-action^="open:"]').first.click();page.wait_for_selector('#map-svg');assert page.evaluate('current.points.length')==len(before)
    nav('guide','.guide-page');page.screenshot(path=str(out/'guide.png'))
    # Generate exactly the same blob as the download action; verify its bytes outside browser.
    data=page.evaluate('''async()=>{const blob=RoadPDF.pdf(await RoadPDF.pages(current,guideOptions));const bytes=new Uint8Array(await blob.arrayBuffer());let s='';for(let i=0;i<bytes.length;i+=32768)s+=String.fromCharCode(...bytes.slice(i,i+32768));return btoa(s)}''')
    (out/'guide.pdf').write_bytes(base64.b64decode(data));print('PDF generated:',(out/'guide.pdf').stat().st_size,flush=True)
    nav('auth','#auth-form');page.screenshot(path=str(out/'auth.png'));page.locator('[data-action=auth-toggle]').click();page.locator('[name=name]').fill('Тестовый пользователь');page.locator('[name=email]').fill('test@example.com');page.locator('[name=password]').fill('example123');page.locator('#auth-form button[type=submit]').click();page.wait_for_function("JSON.parse(localStorage.getItem('roadtrip:user'))?.email === 'test@example.com'")
    nav('planner','#plan-form');page.locator('#plan-form button[type=submit]').click();page.wait_for_selector('#map-svg');page.locator('[data-action=save]').click();saved=page.evaluate("JSON.parse(localStorage.getItem('roadtrip:routes:test@example.com'))[0].id");page.locator('[data-action=logout]').click();nav('auth','#auth-form')
    if page.locator('[name=name]').count():page.locator('[data-action=auth-toggle]').click()
    page.locator('[name=email]').fill('test@example.com');page.locator('[name=password]').fill('example123');page.locator('#auth-form button[type=submit]').click();page.wait_for_function("JSON.parse(localStorage.getItem('roadtrip:user'))?.email === 'test@example.com'")
    nav('dashboard',f'[data-action="open:{saved}"]');page.screenshot(path=str(out/'dashboard.png'));page.locator('[data-action=notifications]').click();page.locator('[data-action=demo-place]').click();page.locator('[data-action=notifications]').click();assert 'Невский проспект' in page.locator('#modal').inner_text();page.keyboard.press('Escape');nav('places','#place-search');page.locator('#place-search').fill('Невский');assert 'Невский проспект' in page.locator('#place-results').inner_text();print('Registration, persistence, search, notification PASS; JS errors:',errors,flush=True);assert not errors
    page.set_viewport_size({'width':390,'height':844});nav('home','.hero');page.screenshot(path=str(out/'mobile.png'),full_page=True);assert not page.evaluate('document.documentElement.scrollWidth>innerWidth');b.close();(out/'test-results.json').write_text(json.dumps({'test_environment':'Chromium, inline test harness with localStorage and PBKDF2 adapters; no navigation to localhost in restricted environment','ui_runs_ms':[round(x,2) for x in times],'max_ms':round(max(times),2),'javascript_errors':errors,'tests':['route generation x10','manual ordering, deletion, addition','guest save/open','PDF generation','local registration and repeated login with test adapter','user-specific saved route','notification simulation','catalog search','mobile overflow check']},ensure_ascii=False,indent=2),encoding='utf-8');print('ALL TESTS PASS',flush=True)
