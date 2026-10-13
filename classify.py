import os, csv, re, hashlib, requests

os.chdir(os.path.dirname(os.path.abspath(__file__)))

js_domains = ['myworkdayjobs.com', 'ultipro.com', 'paycomonline.net', 'dayforcehcm.com', 'successfactors', 'eightfold.ai', 'oraclecloud.com', 'taleo.net', 'workforcenow.adp.com']
dead_phrases = r'(no longer available|no longer accepting|has been filled|(position|job) has been closed|has expired|job not found|page not found|no longer exists|couldn\'t find|can\'t find the page|error 404|not available anymore|this position is no longer|(job|posting) is no longer|the page you (are|were) looking for (does not|cannot|doesn\'t) exist|no jobs? (were )?found|(job opening|posting) is (no longer|not available)|may have been taken down|we\'re sorry)'

def check_ats_api(url):
    if 'greenhouse.io' in url:
        m = re.search(r'greenhouse\.io/([^/]+)/jobs/([^/?]+)', url)
        if m: return requests.get(f"https://boards-api.greenhouse.io/v1/boards/{m.group(1)}/jobs/{m.group(2)}").status_code
    elif 'jobs.lever.co' in url:
        m = re.search(r'jobs\.lever\.co/([^/]+)/([^/?]+)', url)
        if m: return requests.get(f"https://api.lever.co/v0/postings/{m.group(1)}/{m.group(2)}?mode=json").status_code
    return None

with open('report.csv', 'w', newline='') as fout:
    writer = csv.writer(fout)
    writer.writerow(['apply_url', 'verdict', 'status', 'evidence'])
    
    with open('fetch_raw.tsv', 'r') as fin:
        for row in csv.DictReader(fin, delimiter='\t'):
            url, status, ex = row['apply_url'], row['status_code'], row['exit_code']
            if ex != '0' or status == '000':
                writer.writerow([url, 'ERROR', status, 'curl/cffi failed'])
                continue
            if status in ['401', '402', '403', '406', '429', '999']:
                writer.writerow([url, 'BLOCKED', status, 'bot protection'])
                continue
            if status in ['404', '410']:
                writer.writerow([url, 'STALE', status, 'HTTP 404/410'])
                continue
            if status.startswith('5'):
                writer.writerow([url, 'UNCLEAR', status, 'Server error'])
                continue
            
            api_status = check_ats_api(row['final_url'])
            if api_status in [404, 410]:
                writer.writerow([url, 'STALE', status, 'ATS API 404/410'])
                continue
            if api_status == 200:
                writer.writerow([url, 'OK', status, 'ATS API 200'])
                continue
            
            if any(d in url for d in js_domains):
                writer.writerow([url, 'OK_UNVERIFIED', status, 'JS-only domain'])
                continue
            
            h = hashlib.md5(url.encode()).hexdigest()
            try:
                with open(f"body_{h}.html", 'r', encoding='utf-8', errors='ignore') as bf:
                    body = bf.read()
                    text = re.sub(r'<script.*?>.*?</script>', '', body, flags=re.I|re.S)
                    text = re.sub(r'<style.*?>.*?</style>', '', text, flags=re.I|re.S)
                    text = re.sub(r'<[^>]+>', ' ', text)
                    if re.search(dead_phrases, text, re.I):
                        writer.writerow([url, 'STALE', status, 'Dead phrase in HTML'])
                        continue
            except:
                pass
                
            writer.writerow([url, 'OK', status, 'Pass'])
