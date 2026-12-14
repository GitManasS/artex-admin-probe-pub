from playwright.sync_api import sync_playwright
import os, json, time, traceback
OUT='admin_probe_results'; os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def log(*a): print(*a,flush=True)
def body(pg):
    try: return pg.inner_text('body')
    except Exception: return ''
def dump(pg,name):
    try: open(f'{OUT}/{name}.txt','w').write(body(pg))
    except Exception as e: log('txt',name,e)
    try: open(f'{OUT}/{name}.html','w').write(pg.content())
    except Exception as e: log('html',name,e)
    try: pg.screenshot(path=f'{OUT}/{name}.png',full_page=True)
    except Exception as e: log('shot',name,e)
    log('DUMP',name,'URL',pg.url,'TEXT',body(pg)[:1200].replace('\n',' | '))
def click_any(pg,sels):
    for sel in sels:
        loc=pg.locator(sel)
        if loc.count()>0:
            try: loc.first.click(); return sel
            except Exception: pass
    return None
def fill_first(pg,sels,val):
    for sel in sels:
        loc=pg.locator(sel)
        if loc.count()>0:
            try: loc.first.fill(val); return sel
            except Exception as e: log('fill err',sel,str(e)[:100])
    return None
ID_URL='https://accounts.google.com/signin/v2/identifier?flowName=GlifWebSignIn&flowEntry=ServiceLogin&service=admin&continue=https%3A%2F%2Fadmin.google.com%2F'
PLAIN_ID='https://accounts.google.com/signin/v2/identifier?flowName=GlifWebSignIn&flowEntry=ServiceLogin'

def admin_signin(b,tag,email,password,start_url):
    ctx=b.new_context(viewport={'width':1400,'height':1000},user_agent=UA,locale='en-US')
    pg=ctx.new_page()
    try:
        pg.goto(start_url,wait_until='domcontentloaded',timeout=90000); pg.wait_for_timeout(6000)
        dump(pg,f'{tag}_0_identifier')
        s=fill_first(pg,['input[name=identifier]:visible','input#identifierId:visible'],email)
        log(tag,'email fill',s)
        click_any(pg,['#identifierNext button','#identifierNext','button:has-text("Next")','div[role=button]:has-text("Next")'])
        pg.wait_for_timeout(9000)
        dump(pg,f'{tag}_1_password_page')
        s=fill_first(pg,['input[name=Passwd]:visible','input[type=password]:visible'],password)
        log(tag,'pw fill',s)
        click_any(pg,['#passwordNext button','#passwordNext','button:has-text("Next")','div[role=button]:has-text("Next")'])
        pg.wait_for_timeout(12000)
        dump(pg,f'{tag}_2_after_password')
        # try another way / challenge inspection
        if 'admin.google.com' in pg.url and 'accounts.google.com' not in pg.url:
            log(tag,'REACHED ADMIN CONSOLE?',pg.url)
            try:
                pg.goto('https://admin.google.com/ac/users',wait_until='domcontentloaded',timeout=60000); pg.wait_for_timeout(10000)
                dump(pg,f'{tag}_3_users')
            except Exception as e: log(tag,'users err',repr(e))
        else:
            click_any(pg,['text=Try another way','button:has-text("Try another way")','div[role=button]:has-text("Try another way")','text=Try another'])
            pg.wait_for_timeout(6000)
            dump(pg,f'{tag}_3_challenge_alt')
    except Exception as e:
        log(tag,'ERR',repr(e),traceback.format_exc()[:400])
        try: dump(pg,f'{tag}_ERR')
        except Exception: pass
    ctx.close()

def forgot_flow(b,tag,email):
    ctx=b.new_context(viewport={'width':1400,'height':1000},user_agent=UA,locale='en-US')
    pg=ctx.new_page()
    try:
        pg.goto(PLAIN_ID,wait_until='domcontentloaded',timeout=90000); pg.wait_for_timeout(5000)
        fill_first(pg,['input[name=identifier]:visible','input#identifierId:visible'],email)
        click_any(pg,['#identifierNext button','#identifierNext','button:has-text("Next")','div[role=button]:has-text("Next")'])
        pg.wait_for_timeout(9000)
        dump(pg,f'{tag}_0_pw')
        click_any(pg,['a:has-text("Forgot password?")','button:has-text("Forgot password?")','text=Forgot password?','a:has-text("Forgot password")'])
        pg.wait_for_timeout(10000)
        dump(pg,f'{tag}_1_forgot')
        click_any(pg,['text=Try another way','button:has-text("Try another way")','div[role=button]:has-text("Try another way")','text=Try another'])
        pg.wait_for_timeout(7000)
        dump(pg,f'{tag}_2_alt')
    except Exception as e:
        log(tag,'ERR',repr(e),traceback.format_exc()[:300])
        try: dump(pg,f'{tag}_ERR')
        except Exception: pass
    ctx.close()

with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled'])
    # A1: hello@ admin sign-in with app password (no spaces)
    admin_signin(b,'A1_hello_admin_nospace','hello@infyulabs.com','vfsqwelkqbyszlnwb',ID_URL)
    # A2: hello@ admin sign-in with app password as stored (spaces)
    admin_signin(b,'A2_hello_admin_spaces','hello@infyulabs.com','vfsq welk qbys lnwb',ID_URL)
    # B1: manas@ admin sign-in with app password (no spaces)
    admin_signin(b,'B1_manas_admin_nospace','manas@infyulabs.com','nvdujgokxpniljyw',ID_URL)
    # B2: manas@ admin sign-in with HRMS app password (reuse test)
    admin_signin(b,'B2_manas_hrmspw','manas@infyulabs.com','HrmsManas!2026#Artex',ID_URL)
    # C1: consumer control at admin sign-in
    admin_signin(b,'C1_consumer_admin','guptamanas1912@gmail.com','blpg yocz bzcz orbz',ID_URL)
    # D1/D2: forgot-password flows for the two Workspace mailboxes
    forgot_flow(b,'D1_hello_forgot','hello@infyulabs.com')
    forgot_flow(b,'D2_manas_forgot','manas@infyulabs.com')
    b.close()
log('DONE')