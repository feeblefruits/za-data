#!/usr/bin/env bash
# Download IEC municipal election results (2011: 197, 2016: 402, 2021: 1091, 2026: 1887), per province.
set -euo pipefail
out="$(dirname "$0")/../sources/iec/lge"
for ev in 197 402 1091 1887; do
  mkdir -p "$out/$ev"
  for pr in EC FS GP KN MP NC NP NW WP; do
    curl -sf -m 600 -o "$out/$ev/$pr.csv" "https://results.elections.org.za/home/LGEPublicReports/$ev/Downloadable%20Party%20Results/$pr.csv"
    echo "$ev $pr"
  done
done
