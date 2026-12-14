from playwright.sync_api import sync_playwright
import os, json, time, traceback
OUT=os.environ.get('PROBE_OUT','admin_probe2_results'); os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
EXTRA=os.environ.get('PROBE_FLAGS','').split(',') if os.environ.get('PROBE_FLAGS') else []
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
    log('DUMP',name,'URL',pg.url,'TEXT',body(pg)[:1500].replace('\n',' | '))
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
def wait_input(pg,secs=30):
    for _ in range(secs//2):
        if pg.locator('input[type=email]:visible,input[name=identifier]:visible,input#identifierId:visible,input[type=password]:visible,input[name=Passwd]:visible').count()>0:
            return True
        pg.wait_for_timeout(2000)
    return False
EMAIL_SELS=['input[type=email]:visible','input[name=identifier]:visible','input#identifierId:visible','input[type=text]:visible']
PW_SELS=['input[type=password]:visible','input[name=Passwd]:visible']
NEXT_SELS=['#identifierNext button','#identifierNext','button:has-text("Next")','div[role=button]:has-text("Next")','#passwordNext button','#passwordNext']

def admin_flow(b,tag,email,password):
    ctx=b.new_context(viewport={'width':1400,'height':1000},user_agent=UA,locale='en-US')
    pg=ctx.new_page()
    try:
        pg.goto('https://admin.google.com/',wait_until='domcontentloaded',timeout=90000); pg.wait_for_timeout(8000)
        log(tag,'admin.google.com landing',pg.url)
        ok=wait_input(pg,30)
        dump(pg,f'{tag}_0_admin_landing')
        s=fill_first(pg,EMAIL_SELS,email); log(tag,'email fill',s,'input_ready',ok)
        click_any(pg,NEXT_SELS)
        pg.wait_for_timeout(10000)
        wait_input(pg,20)
        dump(pg,f'{tag}_1_password_page')
        s=fill_first(pg,PW_SELS,password); log(tag,'pw fill',s)
        click_any(pg,NEXT_SELS)
        pg.wait_for_timeout(15000)
        dump(pg,f'{tag}_2_after_password')
        # challenge alt
        click_any(pg,['text=Try another way','button:has-text("Try another way")','div[role=button]:has-text("Try another way")','text=Try another'])
        pg.wait_for_timeout(6000)
        dump(pg,f'{tag}_3_challenge_alt')
        if 'admin.google.com' in pg.url and 'accounts.google.com' not in pg.url:
            log(tag,'REACHED ADMIN',pg.url)
            try:
                pg.goto('https://admin.google.com/ac/users',wait_until='domcontentloaded',timeout=60000); pg.wait_for_timeout(10000)
                dump(pg,f'{tag}_4_users')
            except Exception as e: log(tag,'users err',repr(e))
    except Exception as e:
        log(tag,'ERR',repr(e),traceback.format_exc()[:300])
        try: dump(pg,f'{tag}_ERR')
        except Exception: pass
    ctx.close()

def forgot_flow(b,tag,email):
    ctx=b.new_context(viewport={'width':1400,'height':1000},user_agent=UA,locale='en-US')
    pg=ctx.new_page()
    try:
        pg.goto('https://accounts.google.com/signin/v2/identifier?flowName=GlifWebSignIn&flowEntry=ServiceLogin',wait_until='domcontentloaded',timeout=90000); pg.wait_for_timeout(8000)
        ok=wait_input(pg,30)
        dump(pg,f'{tag}_0_identifier')
        fill_first(pg,EMAIL_SELS,email)
        click_any(pg,NEXT_SELS)
        pg.wait_for_timeout(10000)
        wait_input(pg,20)
        dump(pg,f'{tag}_1_pw')
        click_any(pg,['a:has-text("Forgot password?")','button:has-text("Forgot password?")','text=Forgot password?','a:has-text("Forgot password")'])
        pg.wait_for_timeout(10000)
        dump(pg,f'{tag}_2_forgot')
        click_any(pg,['text=Try another way','button:has-text("Try another way")','div[role=button]:has-text("Try another way")','text=Try another'])
        pg.wait_for_timeout(7000)
        dump(pg,f'{tag}_3_alt')
    except Exception as e:
        log(tag,'ERR',repr(e),traceback.format_exc()[:300])
        try: dump(pg,f'{tag}_ERR')
        except Exception: pass
    ctx.close()

with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled']+EXTRA)
    admin_flow(b,'A_hello_admin','hello@infyulabs.com','vfsqwelkqbyszlnwb')
    admin_flow(b,'B_manas_admin','manas@infyulabs.com','nvdujgokxpniljyw')
    admin_flow(b,'C_manas_hrmspw','manas@infyulabs.com','HrmsManas!2026#Artex')
    admin_flow(b,'D_consumer_admin','guptamanas1912@gmail.com','blpg yocz bzcz orbz')
    forgot_flow(b,'E_hello_forgot','hello@infyulabs.com')
    forgot_flow(b,'F_manas_forgot','manas@infyulabs.com')
    b.close()
log('DONE')