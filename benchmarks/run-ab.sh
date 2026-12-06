#!/bin/sh
set -eu

nginx_url=${NGINX_URL:-http://127.0.0.1}
gunicorn_url=${GUNICORN_URL:-http://127.0.0.1:8000}
requests=${REQUESTS:-1800}
concurrency=${CONCURRENCY:-12}
runs=${RUNS:-3}
cache_url="$nginx_url/bench/cache/?run=$(date +%s)"

printf 'Host: %s\n' "$(uname -srm)"
printf 'Requests per run: %s; concurrency: %s; runs: %s\n' "$requests" "$concurrency" "$runs"

measure() {
    label=$1
    url=$2
    printf '\n=== Run %s: %s ===\n' "$run" "$label"
    ab -n "$requests" -c "$concurrency" "$url"
}

run=1
while [ "$run" -le "$runs" ]; do
    measure nginx-static "$nginx_url/sample.html"
    measure gunicorn-static "$gunicorn_url/sample.html"
    measure gunicorn-dynamic "$gunicorn_url/bench/dynamic/"
    measure nginx-dynamic "$nginx_url/bench/dynamic/"

    curl -fsS "$cache_url" -o /dev/null
    curl -fsSI "$cache_url" | tr -d '\r' | grep -qi '^X-Cache-Status: HIT$'
    measure nginx-cache "$cache_url"
    run=$((run + 1))
done
