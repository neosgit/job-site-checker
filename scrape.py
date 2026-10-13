import os, re, csv
from curl_cffi import requests

os.chdir(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE", "https://opensourcedbajobs.com")

print("Fetching sitemaps using curl_cffi chrome impersonation...")
session = requests.Session(impersonate="chrome")
jobs = []

try:
    r = session.get(f"{SITE}/wp-sitemap.xml", timeout=30)
    
    # Safely extract all loc tags, then filter for job listings
    all_urls = re.findall(r'<loc>(.*?)</loc>', r.text)
    job_sitemaps = [u for u in all_urls if 'wp-sitemap-posts-job_listing' in u]
    
    for sm in job_sitemaps:
        print(f"Reading {sm}...")
        sm_r = session.get(sm, timeout=30)
        urls = re.findall(r'<loc>(.*?)</loc>', sm_r.text)
        
        for url in urls:
            job_r = session.get(url, timeout=30)
            html = job_r.text
            
            title_match = re.search(r'<title>(.*?)</title>', html, re.I)
            title = title_match.group(1).split(' - ')[0] if title_match else "Unknown Title"
            
            # Find the apply button
            btn_match = re.search(r'class="[^"]*btn-apply[^"]*"[^>]*href="([^"]+)"', html, re.I)
            if not btn_match:
                btn_match = re.search(r'href="([^"]+)"[^>]*class="[^"]*btn-apply[^"]*"', html, re.I)
                
            if btn_match:
                apply_url = btn_match.group(1).replace('&amp;', '&').replace('&#038;', '&')
                jtype = "external" if "job-external" in html else "internal"
                jobs.append([url, jtype, title, apply_url])
            else:
                jobs.append([url, "NO_APPLY_FOUND", title, "NONE"])
                
except Exception as e:
    print(f"Scrape error: {e}")

with open("jobs_apply.tsv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, delimiter='\t')
    writer.writerow(["job_url", "type", "title", "apply_url"])
    writer.writerows(jobs)

print(f"Scraped {len(jobs)} jobs successfully.")
