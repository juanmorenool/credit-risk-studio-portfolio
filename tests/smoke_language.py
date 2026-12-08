"""Optional Chromium test of live English/Spanish transitions and state."""
import os
from pathlib import Path
import sys

from playwright.sync_api import TimeoutError as BrowserTimeout, expect, sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_core import alternate
from creditstudio.comparison import Policy, compare
from creditstudio.data import AS_OF, demo
from creditstudio.model import MODELS, score
from creditstudio.products import PRODUCTS

URL = os.environ.get('CREDIT_STUDIO_URL', 'http://127.0.0.1:8534')
OUT = Path(__file__).resolve().parents[1] / 'docs/screens'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1500,'height':1350},accept_downloads=True)
    page.goto(URL, wait_until='domcontentloaded')

    def choose(container_label, option):
        if container_label == 'Language / Idioma':
            page.locator('[data-testid=stMain]').evaluate("(el) => el.scrollTo({top:0,behavior:'instant'})")
            header = page.locator('.st-key-studio-header')
            header.get_by_text({'English': 'EN', 'Español': 'ES'}[option], exact=True).click()
        else:
            control = page.locator('[data-testid="stSelectbox"]').filter(has_text=container_label).get_by_role('combobox')
            wanted = page.get_by_role('option', name=option, exact=True)
            if not wanted.is_visible():
                control.click()
            try:
                wanted.wait_for(timeout=2500)
            except BrowserTimeout:
                # A server rerender can close an open native menu.
                if not wanted.is_visible():
                    control.click()
            wanted.click(timeout=10000)

    def download(label):
        page.get_by_role('button',name=label,exact=True).wait_for()
        with page.expect_download() as info:
            page.get_by_role('button',name=label,exact=True).click()
        return info.value.suggested_filename, Path(info.value.path()).read_bytes()

    page.get_by_role('heading',name='Where did delinquency build?').wait_for()
    page.get_by_text('Policy comparison',exact=True).click()
    page.get_by_role('heading',name='Which policy trades off less?').wait_for()
    default_note=page.locator('.studio-strip').get_by_text('+408',exact=True)
    default_note.wait_for()
    page.get_by_text('Policy controls',exact=True).click()
    a=page.get_by_role('slider',name='A: maximum base PD (%)')
    thumb=page.locator('[data-testid="stSlider"]').filter(has_text='A: maximum base PD (%)').get_by_test_id('stSliderThumbValue')
    before=thumb.inner_text()
    a.focus()
    a.press('ArrowRight')
    default_note.wait_for(state='hidden')
    edited=thumb.inner_text()
    assert edited!=before, (before,edited)
    choose('Shared probability model','Gradient boosting')
    history, applications = demo()
    scored, *_ = score(PRODUCTS['personal'], history, applications, AS_OF)
    benchmark, *_ = compare(scored, MODELS[1], .55, 1.6, .10,
                            Policy(int(edited)/100), Policy(.18,'High debt burden',.12))
    change = benchmark.approvals.iloc[1] - benchmark.approvals.iloc[0]
    page.locator('.studio-strip').get_by_text(f'{change:+,}',exact=True).wait_for()
    page.get_by_text('Policy detail and exports',exact=True).click()
    expected=download('Download policy comparison')
    choose('Language / Idioma','Español')
    page.get_by_role('heading',name='¿Qué cambia entre las dos políticas?').wait_for()
    translated_slider=page.get_by_role('slider', name='A: PD base máxima (%)')
    if not translated_slider.is_visible():
        page.get_by_text('Parámetros de las políticas',exact=True).click()
    expect(translated_slider).to_have_value(edited, timeout=10000)
    if not page.get_by_role('button',name='Descargar comparación de políticas',exact=True).is_visible():
        page.get_by_text('Tablas y descargas de políticas',exact=True).click()
    actual=download('Descargar comparación de políticas')
    assert actual==expected, (expected,actual, page.locator('[data-testid="stSelectbox"]').filter(has_text='Modelo para ambas políticas').get_by_role('combobox').get_attribute('value'))
    page.get_by_text('Parámetros de las políticas',exact=True).click()

    page.get_by_text('Validación de modelos',exact=True).click()
    page.get_by_role('heading',name='¿Qué modelo justifica su uso?').wait_for()
    page.get_by_role('heading',name='La calibración afecta la decisión').wait_for()
    page.locator('.st-key-studio-header').get_by_role('button',name='Datos').click()
    page.get_by_text('Cargar datos del producto',exact=True).click()
    page.get_by_text('Carga ambos CSV',exact=False).wait_for()
    choose('Producto','Tarjetas de crédito')
    _,h,a=alternate('card')
    files=page.locator('[data-testid="stFileUploader"] input[type=file]')
    for i,(name,frame) in enumerate([('history',h),('applications',a)]):
        files.nth(i).set_input_files({'name':f'card_{name}.csv','mimeType':'text/csv','buffer':frame.to_csv(index=False).encode()})
    page.get_by_role('heading',name='¿Qué modelo justifica su uso?').wait_for()
    page.keyboard.press('Escape')
    spanish=download('Descargar diagnóstico de calibración')
    choose('Language / Idioma','English')
    try:
        page.get_by_role('heading',name='Which model earns its place?').wait_for(timeout=9000)
    except Exception:
        print('SWITCH BODY',page.locator('body').inner_text())
        print('FIELDS',page.locator('input').evaluate_all('(es)=>es.map(e=>[e.type,e.value,e.getAttribute("aria-label")])'))
        raise
    page.get_by_text('PORTFOLIO PROJECT / CREDIT CARDS / COLOMBIA',exact=True).wait_for()
    page.locator('.st-key-studio-header').get_by_role('button',name='Data').click()
    assert page.locator('[data-testid="stSelectbox"]').filter(has_text='Product').get_by_role('combobox').input_value()=='Credit cards'
    page.keyboard.press('Escape')
    assert download('Download calibration diagnostics')==spanish
    assert page.locator('[data-testid="stException"]').count()==0
    page = browser.new_page(viewport={'width':1500,'height':1100})
    page.goto(URL, wait_until='domcontentloaded')
    page.get_by_role('heading',name='Where did delinquency build?').wait_for()
    choose('Language / Idioma','Español')
    page.get_by_text('Comparación de políticas',exact=True).click()
    page.locator('.studio-strip').get_by_text('+408', exact=True).wait_for()
    page.evaluate('document.fonts.ready')
    page.locator('.studio-card').first.wait_for()
    page.evaluate('document.activeElement.blur()')
    page.screenshot(path=str(OUT/'07-Comparacion-Espanol.png'),animations='disabled')
    page.get_by_text('Simulador de aprobación',exact=True).click()
    page.locator('.st-key-lab-controls').wait_for()
    page.locator('[data-testid="stVegaLiteChart"] :is(svg.marks,canvas)').first.wait_for()
    page.evaluate('document.activeElement.blur()')
    page.screenshot(path=str(OUT/'10-Laboratorio-Espanol.png'),animations='disabled')
    print('Chromium bilingual: translated views, non-default threshold/model, data uploads and identical CSV bytes on both languages.')
