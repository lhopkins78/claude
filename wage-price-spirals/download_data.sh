#!/usr/bin/env bash
# Fetch raw inputs into data/raw. Small CSVs are committed; the 27 MB BoE workbook is not.
set -euo pipefail
cd "$(dirname "$0")/data/raw"
for s in CPIAUCSL COMPNFB ULCNFB OPHNFB IPDNBS UNRATE; do
  curl -sf -o "$s.csv" "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$s"
done
curl -sfL -o boe_millennium.xlsx \
  "https://www.bankofengland.co.uk/-/media/boe/files/statistics/research-datasets/a-millennium-of-macroeconomic-data-for-the-uk.xlsx"
ons="https://www.ons.gov.uk/generator?format=csv&uri="
curl -sfL -o d7bt.csv "${ons}/economy/inflationandpriceindices/timeseries/d7bt/mm23"
curl -sfL -o kab9.csv "${ons}/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kab9/emp"
curl -sfL -o mgsx.csv "${ons}/employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms"
curl -sf -o oecd_tud.csv -H "Accept: application/vnd.sdmx.data+csv; charset=utf-8" \
  "https://sdmx.oecd.org/public/rest/data/OECD.ELS.SAE,DSD_TUD_CBC@DF_TUD,/USA+GBR.......?startPeriod=1950"

for s in FEDFUNDS BOERUKM MICH EXPINF10YR; do
  curl -sf -o "$s.csv" "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$s"
done
curl -sfL -A "Mozilla/5.0" -o bankrate.csv \
  "https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=01/Jan/1975&Dateto=now&SeriesCodes=IUMABEDR&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N"
