# Apply Link Health Checker

An automated daily link checker for opensourcedbajobs.com that validates external job application links and reports dead links directly to GitHub Issues[cite: 1].

| Result Category | Description |
|---|---|
| 🔴 Confirmed dead | Verified dead via HTTP 404/410, visible dead phrases without an apply button, or explicitly missing an apply link[cite: 1]. |
| 🟡 Needs a manual look | Links the automated crawler could not definitively verify due to strict anti-bot systems or timeouts. **These are explicitly not confirmed dead**[cite: 1]. |
| 🟣 Duplicate apply links | Informational only: The exact same application URL used across multiple WordPress posts[cite: 1]. |
| 🟢 Verified live | Links confirmed active by HTTP response, ATS API checks, or browser rendering[cite: 1]. |

### How to use
- The action runs automatically every day at 10:47 AM IST[cite: 1]. 
- Results are delivered as an emailed GitHub issue directly to the repository owner[cite: 1].
- To run manually, go to the **Actions** tab in GitHub, select **Daily Apply Link Checker**, and click **Run workflow**[cite: 1].
- To change the schedule, edit the cron expression in `.github/workflows/link-check.yml`[cite: 1].
- **Cost**: $0. It uses roughly 700 of your 2,000 free monthly GitHub Actions minutes[cite: 1].