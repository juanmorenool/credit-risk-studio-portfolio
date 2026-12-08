"""Optional Chromium smoke: upload three new datasets and verify real exports."""
from io import BytesIO
import os
from pathlib import Path
import sys

import pandas as pd
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from creditstudio.data import AS_OF
from creditstudio.model import MODELS, score
from creditstudio.policy import apply_policy
from synthetic_cases import CASES, csv_roundtrip, frames


def upload(page, index, name, frame):
    page.locator('[data-testid="stFileUploader"] input[type=file]').nth(index).set_input_files(
        {'name': name, 'mimeType': 'text/csv', 'buffer': frame.to_csv(index=False).encode('utf-8')})


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'], args=['--no-sandbox'])
    for case in CASES:
        page = browser.new_page(viewport={'width': 1450, 'height': 1080}, accept_downloads=True)
        page.goto(os.environ['CREDIT_STUDIO_URL'], wait_until='domcontentloaded')
        page.get_by_text('Approval lab', exact=True).click()
        page.get_by_role('heading', name='What would we approve?').wait_for()
        page.locator('.st-key-studio-header').get_by_role('button', name='Data').click()
        page.get_by_text('Load product data', exact=True).click()
        page.get_by_text('Upload both CSVs', exact=False).wait_for()
        product, history, applicants = frames(case)
        if case.product != 'personal':
            page.locator('[data-testid=stSelectbox]').filter(has_text='Product').get_by_role('combobox').click()
            page.get_by_role('option', name=product.title, exact=True).click()
        upload(page, 0, f'{case.product}_history.csv', history)
        if case.product == 'card':
            upload(page, 1, 'card_missing_limit.csv', applicants.drop(columns='limit_cop'))
            page.get_by_text('Inputs not ready', exact=True).wait_for()
        upload(page, 1, f'{case.product}_applicants.csv', applicants)
        page.get_by_role('heading', name='What would we approve?').wait_for()
        page.keyboard.press('Escape')
        page.locator('.st-key-lab-controls').wait_for()
        download = page.get_by_role('button', name='Download policy results', exact=True)
        with page.expect_download() as saved:
            download.click()
        downloaded = pd.read_csv(BytesIO(Path(saved.value.path()).read_bytes()))
        scored, *_ = score(product, csv_roundtrip(history), csv_roundtrip(applicants), AS_OF)
        target = csv_roundtrip(apply_policy(scored, MODELS[0], .18, product.lgd, 1.6, .10))
        pd.testing.assert_frame_equal(downloaded, target)
        expect(page.locator('[data-testid=stException]')).to_have_count(0)
        print(f'{case.product}: seed {case.seed}; {len(history):,} historical, {len(downloaded):,} applicants; CSV reconciled.')
        page.close()
    print('Three independent synthetic inputs verified in Chromium. Malformed card CSV rejected and corrected in-place.')
