"""Optional actual browser smoke test: run with local Chromium and Playwright."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_core import alternate

URL=os.environ.get("CREDIT_STUDIO_URL","http://127.0.0.1:8527")
OUT=Path(__file__).resolve().parents[1]/"docs/screens"
OUT.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1500,"height":1460},device_scale_factor=1,accept_downloads=True)
    page.goto(URL,wait_until="domcontentloaded")
    page.get_by_role("heading",name="Where did delinquency build?").wait_for(timeout=25000)
    page.locator('[data-testid="stVegaLiteChart"] :is(svg.marks,canvas)').first.wait_for(timeout=15000)
    page.locator('[data-testid="stMain"]').evaluate("(el) => el.scrollTo(0, 0)")
    page.locator(".studio-strip").wait_for()
    page.evaluate("document.fonts.ready")
    assert page.evaluate('Array.from(document.fonts).some(f=>f.family==="Manrope" && f.status==="loaded")')
    page.evaluate("document.activeElement.blur()")
    page.screenshot(path=str(OUT/"01-Portfolio.png"),clip={"x":0,"y":0,"width":1500,"height":1100},animations="disabled")
    page.get_by_text("Approval lab",exact=True).click()
    page.get_by_role("heading",name="What would we approve?").wait_for()
    page.get_by_text("1,411 approvals",exact=False).wait_for()
    pane=page.locator(".st-key-lab-controls")
    assert pane.get_by_role("slider",name="Maximum base PD (%)").is_visible()
    assert pane.bounding_box()["x"] < page.locator(".studio-strip").bounding_box()["x"]
    page.locator('[data-testid="stVegaLiteChart"] :is(svg.marks,canvas)').first.wait_for()
    page.locator('[data-testid="stSelectbox"]').filter(has_text="Optional segment cap").get_by_role("combobox").wait_for()
    page.locator('[data-testid="stMain"]').evaluate("(el) => el.scrollTo(0, 0)")
    page.evaluate("document.activeElement.blur()")
    page.screenshot(path=str(OUT/"02-Approval-lab.png"),clip={"x":0,"y":0,"width":1500,"height":1100},animations="disabled")
    slider=page.get_by_role('slider',name='Maximum base PD (%)')
    slider.focus()
    slider.press("ArrowRight")
    page.get_by_text("1,411 approvals",exact=False).wait_for(state="hidden")
    page.locator('[data-testid="stSelectbox"]').filter(has_text="Optional segment cap").get_by_role("combobox").click()
    page.get_by_role("option",name="High debt burden").click()
    page.get_by_text("Compared with the same policy",exact=False).wait_for()
    with page.expect_download() as info:
        page.get_by_role("button",name="Download policy results").click()
    assert info.value.suggested_filename=="policy_results.csv"
    page.get_by_text("Policy comparison",exact=True).click()
    page.get_by_role("heading",name="Which policy trades off less?").wait_for()
    page.locator(".studio-strip").get_by_text("+408",exact=True).wait_for()
    policy_strip=page.locator(".studio-strip").filter(has_text="Policy B vs A / summary")
    cards=page.locator(".st-key-compare-evidence .studio-card")
    cards.last.wait_for()
    assert policy_strip.bounding_box()["y"] < cards.first.bounding_box()["y"]
    assert cards.count()==2
    page.locator('[data-testid="stMain"]').evaluate("(el) => el.scrollTo(0, 0)")
    page.evaluate("document.activeElement.blur()")
    page.screenshot(path=str(OUT/"03-Policy-comparison.png"),clip={"x":0,"y":0,"width":1500,"height":1100},animations="disabled")
    page.get_by_text("Policy detail and exports",exact=True).click()
    with page.expect_download() as d:
        page.get_by_role("button",name="Download policy comparison").click()
    assert d.value.suggested_filename=="policy_comparison.csv"
    page.get_by_text("Policy detail and exports",exact=True).click()
    page.get_by_text("Approvals that change",exact=True).click()
    page.get_by_role("heading",name="Incremental approvals").evaluate(
        "(el) => {const main=document.querySelector('[data-testid=stMain]'); main.scrollTop += el.getBoundingClientRect().top - 120}")
    page.locator("[data-testid=stMetricLabel]").get_by_text("B-only loss-only hurdle",exact=True).wait_for()
    page.get_by_text("14.0% of the B-only exposure",exact=False).wait_for()
    page.screenshot(path=str(OUT/"04-Incremental-approvals.png"),animations="disabled")
    page.get_by_text("Approvals that change",exact=True).click()
    page.get_by_text("PD sensitivity",exact=True).click()
    widget=page.get_by_role("slider",name="Assumed base PD odds uplift")
    widget.focus()
    widget.press("ArrowRight")
    page.get_by_text("Policy A approvals at 1.50×",exact=True).wait_for()
    widget.press("ArrowLeft")
    page.get_by_text("Policy B approvals at 1.25×",exact=True).wait_for()
    page.get_by_role("heading",name="PD sensitivity, not refitting").evaluate(
        "(el) => {const main=document.querySelector('[data-testid=stMain]'); main.scrollTop += el.getBoundingClientRect().top - 120}")
    page.screenshot(path=str(OUT/"05-PD-sensitivity.png"),animations="disabled")
    with page.expect_download() as sd:
        page.get_by_role("button",name="Download PD sensitivity").click()
    assert sd.value.suggested_filename=="pd_sensitivity.csv"
    page.get_by_text("Model validation",exact=True).click()
    page.get_by_role("heading",name="Which model earns its place?").wait_for()
    page.get_by_text("Observed default rose from 17.9%",exact=False).wait_for()
    page.get_by_role("heading",name="Incremental approvals").wait_for(state="hidden")
    page.get_by_text("Points split each test sample",exact=False).wait_for()
    page.locator('[data-testid="stVegaLiteChart"] :is(svg.marks,canvas)').first.wait_for()
    page.locator('[data-testid="stMain"]').evaluate("(el) => el.scrollTo(0, 0)")
    page.evaluate("document.activeElement.blur()")
    page.screenshot(path=str(OUT/"06-Model-validation.png"),clip={"x":0,"y":0,"width":1500,"height":1100},animations="disabled")
    page.locator(".st-key-studio-header").get_by_role("button",name="Data").click()
    page.get_by_text("Load product data",exact=True).click()
    page.get_by_text("Upload both CSVs",exact=False).wait_for()
    for key,title in [("card","Credit cards"),("sme","SME term loans")]:
        select=page.locator('[data-testid="stSelectbox"]').filter(has_text="Product").get_by_role("combobox")
        select.click()
        page.get_by_role("option",name=title,exact=True).click()
        _,history,applications=alternate(key)
        uploader=page.locator('[data-testid="stFileUploader"] input[type=file]')
        for i,(name,frame) in enumerate([("history",history),("applications",applications)]):
            uploader.nth(i).set_input_files({"name":f"{key}_{name}.csv","mimeType":"text/csv","buffer":frame.to_csv(index=False).encode()})
        page.get_by_role("heading",name="Which model earns its place?").wait_for()
        page.get_by_text(f"PORTFOLIO PROJECT / {title.upper()} / COLOMBIA",exact=True).wait_for()
        assert page.locator('[data-testid="stException"]').count()==0
    assert page.get_by_text("2 of 2 attached",exact=False).is_visible()
    page.screenshot(path=str(OUT/"08-Data-panel.png"),animations="disabled")
    for width in [430,375]:
        phone=browser.new_page(viewport={"width":width,"height":1550 if width==375 else 900},is_mobile=True,has_touch=True)
        phone.goto(URL,wait_until="domcontentloaded")
        phone.get_by_role("heading",name="Where did delinquency build?").wait_for()
        assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Viewport overflow at {width}px"
        chrome=phone.locator(".st-key-studio-header")
        chrome.get_by_role("button",name="Data").wait_for()
        phone.locator(".studio-strip").wait_for()
        phone.locator('[data-testid="stVegaLiteChart"] :is(svg.marks,canvas)').first.wait_for()
        phone.evaluate("document.fonts.ready")
        phone.wait_for_function("document.querySelector('.st-key-studio-header').getBoundingClientRect().height < 195")
        assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        if width==375:
            phone.screenshot(path=str(OUT/"09-Portfolio-mobile.png"),animations="disabled")
        chrome.get_by_role("button",name="Data").click()
        phone.get_by_text("Load product data",exact=True).click()
        phone.locator("[data-testid=stFileUploader]").first.wait_for()
        assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        phone.close()
    assert page.locator('[data-testid="stException"]').count()==0
    print("Browser OK: 4 views, policy slider, segment cap, loss bridge, incremental membership, adjustable PD sensitivity, CSV exports, card and SME input-to-model flows, 2 phone widths.")
