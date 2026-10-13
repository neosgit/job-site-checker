#!/bin/bash
cd "$(dirname "$0")"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"

echo "apply_url	status_code	final_url	redirect_count	body_size	exit_code" > fetch_raw.tsv

tail -n +2 jobs_apply.tsv | while IFS=$'\t' read -r job_url type title apply_url; do
    if [ "$apply_url" = "NONE" ]; then continue; fi
    
    hash=$(echo -n "$apply_url" | md5sum | awk '{print $1}')
    out=$(curl -sL -w "%{http_code}\t%{url_effective}\t%{num_redirects}\t%{size_download}" -o "body_$hash.html" -A "$UA" --max-time 22 --max-redirs 10 "$apply_url")
    exit_code=$?
    
    echo -e "$apply_url\t$out\t$exit_code" >> fetch_raw.tsv
done
