import os, csv, re
from playwright.sync_api import sync_playwright

os.chdir(os.path.dirname(os.path.abspath(__file__)))
dead_phrases = r'(no longer available|no longer accepting|has been filled|(position|job) has been closed|has expired|job not found|page not found|no longer exists|couldn\'t find|can\'t find the page|error 404|not available anymore|this position is no longer|(job|posting) is no longer|the page you (are|were) looking for (does not|cannot|doesn\'t) exist|no jobs? (were )?found|(job opening|posting) is (no longer|not available)|may have been taken down|we\'re sorry)'

results = []
with open('report.csv', 'r') as f:
    urls = [row['apply_url'] for row in csv.DictReader(f) if row['verdict'] in ['STALE', 'BLOCKED', 'ERROR', 'UNCLEAR']]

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
            has_apply_btn = page.evaluate("Array.from(document.querySelectorAll('a,button')).filter(e => e.offsetParent !== null && /apply/i.test(e.innerText)).length > 0")
            
            m = re.search(dead_phrases, text, re.I)
            if m and not has_apply_btn:
                snip = text[max(0, m.start()-10):m.end()+10].replace('\n', ' ')
                results.append((url, 'DEAD', f'{snip} (no apply btn)'))
            elif m and has_apply_btn:
                results.append((url, 'UNCERTAIN', 'Dead text but apply visible'))
            elif not m and (has_apply_btn or re.search(r'apply', text, re.I)):
                results.append((url, 'LIVE', 'Button visible'))
            else:
                results.append((url, 'UNCERTAIN', 'Thin render challenge'))
        except Exception as e:
            results.append((url, 'UNCERTAIN', 'Timeout/Error'))
        finally:
            page.close()
    browser.close()

with open('render_flagged.tsv', 'w', newline='') as f:
    writer = csv.writer(f, delimiter='\t')
    writer.writerow(['url', 'verdict', 'evidence'])
    writer.writerows(results)
