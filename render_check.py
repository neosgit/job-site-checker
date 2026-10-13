import os, csv, re
from playwright.sync_api import sync_playwright

os.chdir(os.path.dirname(os.path.abspath(__file__)))
dead_phrases = r'(no longer available|no longer accepting|has been filled|(position|job) has been closed|has expired|job not found|page not found|no longer exists|couldn\'t find|can\'t find the page|error 404|not available anymore|this position is no longer|(job|posting) is no longer|the page you (are|were) looking for (does not|cannot|doesn\'t) exist|no jobs? (were )?found|(job opening|posting) is (no longer|not available)|may have been taken down|we\'re sorry)'

results = []
with open('report.csv', 'r') as f:
    urls = [row['apply_url'] for row in csv.DictReader(f) if row['verdict'] == 'OK_UNVERIFIED']

with sync_playwright() as p:
    browser = p.chromium.launch()
    for url in urls:
        page = browser.new_page(ignore_https_errors=True)
        try:
            resp = page.goto(url, wait_until='domcontentloaded', timeout=45000)
            if resp and resp.status in [404, 410]:
                results.append((url, 'DEAD', f'HTTP {resp.status}'))
                page.close(); continue
            try: page.wait_for_load_state('networkidle', timeout=20000)
            except: pass
            page.wait_for_timeout(10000)
            
            text = page.evaluate('document.body.innerText')
            m = re.search(dead_phrases, text, re.I)
            if m:
                snip = text[max(0, m.start()-20):m.end()+20].replace('\n', ' ')
                results.append((url, 'DEAD', snip[:70]))
            elif len(text) >= 300 and re.search(r'(apply|application|job id|description|responsibilities|qualifications)', text, re.I):
                results.append((url, 'LIVE', 'OK'))
            else:
                page.reload(wait_until='domcontentloaded', timeout=15000)
                page.wait_for_timeout(15000)
                text = page.evaluate('document.body.innerText')
                results.append((url, 'UNCERTAIN', 'Thin render'))
        except Exception as e:
            results.append((url, 'UNCERTAIN', 'Timeout/Error'))
        finally:
            page.close()
    browser.close()

with open('render_results.tsv', 'w', newline='') as f:
    writer = csv.writer(f, delimiter='\t')
    writer.writerow(['url', 'verdict', 'evidence'])
    writer.writerows(results)
