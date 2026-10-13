#!/bin/bash
cd "$(dirname "$0")"
SITE="${SITE:-https://opensourcedbajobs.com}"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
COOKIE_JAR="cookies.txt"

echo "job_url	type	title	apply_url" > jobs_apply.tsv

# Fetch Sitemap with cookie wall bypass
html=$(curl -s -L -c "$COOKIE_JAR" -b "$COOKIE_JAR" -A "$UA" "$SITE/wp-sitemap.xml")
if echo "$html" | grep -qi "One moment, please"; then
    node solve.js "$SITE/wp-sitemap.xml" "$html"
    html=$(curl -s -L -c "$COOKIE_JAR" -b "$COOKIE_JAR" -A "$UA" -e "$SITE/wp-sitemap.xml" "$SITE/wp-sitemap.xml")
fi
echo "$html" > index.xml

# Extract job sitemaps
job_sitemaps=$(grep -oP '(?<=<loc>).*?wp-sitemap-posts-job_listing-.*?\.xml(?=</loc>)' index.xml)

for sm in $job_sitemaps; do
    curl -s -c "$COOKIE_JAR" -b "$COOKIE_JAR" -A "$UA" "$sm" > sm.xml
    urls=$(grep -oP '(?<=<loc>).*?(?=</loc>)' sm.xml)
    for url in $urls; do
        html=$(curl -s -L -c "$COOKIE_JAR" -b "$COOKIE_JAR" -A "$UA" "$url")
        if echo "$html" | grep -qi "One moment, please"; then
            node solve.js "$url" "$html"
            html=$(curl -s -L -c "$COOKIE_JAR" -b "$COOKIE_JAR" -A "$UA" -e "$url" "$url")
        fi
        
        title=$(echo "$html" | grep -i '<title>' | sed -E 's/<title>(.*)<\/title>/\1/i' | awk -F' - ' '{print $1}')
        apply_btn=$(echo "$html" | grep -i 'class="[^"]*btn-apply')
        
        if [ -z "$apply_btn" ]; then
            echo -e "$url\tNO_APPLY_FOUND\t$title\tNONE" >> jobs_apply.tsv
        else
            apply_url=$(echo "$apply_btn" | grep -oP '(?<=href=")[^"]*' | sed 's/&amp;/\&/g; s/&#038;/\&/g')
            type="internal"
            if echo "$apply_btn" | grep -q 'job-external'; then type="external"; fi
            echo -e "$url\t$type\t$title\t$apply_url" >> jobs_apply.tsv
        fi
    done
done
