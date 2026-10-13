import os, csv, json, collections
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))

jobs = []
with open('jobs_apply.tsv', 'r') as f:
    jobs = list(csv.DictReader(f, delimiter='\t'))

t1_res = {r['url']: r for r in csv.DictReader(open('render_results.tsv'), delimiter='\t')} if os.path.exists('render_results.tsv') else {}
t2_res = {r['url']: r for r in csv.DictReader(open('render_flagged.tsv'), delimiter='\t')} if os.path.exists('render_flagged.tsv') else {}
base = {r['apply_url']: r for r in csv.DictReader(open('report.csv'))} if os.path.exists('report.csv') else {}

final = []
dupes = collections.defaultdict(list)
for j in jobs:
    if j['apply_url'] != 'NONE': dupes[j['apply_url']].append(j['job_url'])

for j in jobs:
    url = j['apply_url']
    if url == 'NONE' or j['type'] == 'NO_APPLY_FOUND':
        final.append({**j, 'final_verdict': 'DEAD', 'evidence': 'NO_APPLY_FOUND'})
        continue
    
    init = base.get(url, {'verdict': 'ERROR', 'status': 'N/A'})
    v, ev = init['verdict'], init.get('evidence', '')
    
    if v == 'OK_UNVERIFIED':
        ren = t1_res.get(url, {})
        if ren.get('verdict') == 'LIVE': final.append({**j, 'final_verdict': 'LIVE', 'evidence': 'Render passed'})
        elif ren.get('verdict') == 'DEAD': final.append({**j, 'final_verdict': 'DEAD', 'evidence': ren.get('evidence')})
        else: final.append({**j, 'final_verdict': 'NEEDS_REVIEW', 'evidence': ren.get('evidence', 'Timeout')})
    elif v in ['STALE', 'BLOCKED', 'ERROR', 'UNCLEAR']:
        if init['status'] in ['404', '410']:
            final.append({**j, 'final_verdict': 'DEAD', 'evidence': f"HTTP {init['status']}"})
            continue
        ren = t2_res.get(url, {})
        if ren.get('verdict') == 'DEAD': final.append({**j, 'final_verdict': 'DEAD', 'evidence': ren.get('evidence')})
        elif ren.get('verdict') == 'LIVE': final.append({**j, 'final_verdict': 'LIVE', 'evidence': f"HTTP said {v}, browser live"})
        else: final.append({**j, 'final_verdict': 'NEEDS_REVIEW', 'evidence': ren.get('evidence', init['status'])})
    elif v == 'OK':
        final.append({**j, 'final_verdict': 'LIVE', 'evidence': ev})

# Diff logic
old_urls = set()
if os.path.exists('report_final.csv'):
    with open('report_final.csv', 'r') as f:
        old_urls = {r['job_url']: r['title'] for r in csv.DictReader(f)}

cur_urls = {j['job_url']: j['title'] for j in final}
added = {k: v for k,v in cur_urls.items() if k not in old_urls}
removed = {k: v for k,v in old_urls.items() if k not in cur_urls}

# Save final csv
with open('report_final.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['job_url', 'type', 'title', 'apply_url', 'final_verdict', 'evidence'])
    writer.writeheader()
    writer.writerows(final)

dead = [x for x in final if x['final_verdict'] == 'DEAD']
review = [x for x in final if x['final_verdict'] == 'NEEDS_REVIEW']
live = [x for x in final if x['final_verdict'] == 'LIVE']
dup_list = {k: v for k,v in dupes.items() if len(v) > 1}

with open('summary.json', 'w') as f:
    json.dump({'date': datetime.now().strftime("%Y-%m-%d"), 'total': len(final), 'dead': len(dead), 'needs_review': len(review), 'duplicate_urls': len(dup_list), 'duplicate_posts': sum(len(v) for v in dup_list.values()), 'live': len(live), 'added': len(added), 'removed': len(removed)}, f)

with open('report.md', 'w') as f:
    f.write(f"## Link Check Report - {datetime.now().strftime('%Y-%m-%d')}\n")
    f.write(f"| Result | Count |\n|---|---|\n| 🔴 Confirmed dead | **{len(dead)}** |\n| 🟡 Needs a manual look | **{len(review)}** |\n| 🟣 Duplicate apply links | **{len(dup_list)} URL(s) on {sum(len(v) for v in dup_list.values())} posts** |\n| 🟢 Verified live | {len(live)} |\n| **Total** | **{len(final)}** |\n\n")
    
    f.write("### 🔴 Confirmed dead — remove or repoint these in WordPress\n")
    if dead:
        for d in dead: f.write(f"- **{d['title']}**\n  - Post: {d['job_url']}\n  - Apply link: `{d['apply_url']}`\n  - Evidence: {d['evidence']}\n")
    else: f.write("None! 🎉\n")
    
    f.write("\n### 🟡 Needs a manual look — site blocked the checker, one click to be sure\n")
    f.write("These are **NOT confirmed dead**; the checker was blocked or timed out.\n")
    for r in review: f.write(f"- **{r['title']}**\n  - Post: {r['job_url']}\n  - Apply link: `{r['apply_url']}`\n  - Note: {r['evidence']}\n")
    
    f.write("\n### 🟣 Duplicate apply links\n")
    for u, posts in dup_list.items():
        f.write(f"- URL: `{u}`\n")
        for p in posts: f.write(f"  - Post: {p}\n")
        
    f.write("\n### 🟢 Everything else\n")
    f.write(f"All {len(live)} others verified live.\n")
    
    if old_urls:
        f.write("\n### 📈 Site changes since last run\n")
        f.write(f"**Added ({len(added)}):**\n")
        for k, v in added.items(): f.write(f"- {v} ({k})\n")
        f.write(f"**Removed ({len(removed)}):**\n")
        for k, v in removed.items(): f.write(f"- {v} ({k})\n")
