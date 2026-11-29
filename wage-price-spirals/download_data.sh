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
for s in LRUNTTTTDEQ156S CUSR0000SAS CUSR0000SAC; do
  curl -sf -o "$s.csv" "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$s"
done
curl -sfL -o ons_d7f5.csv "${ons}/economy/inflationandpriceindices/timeseries/d7f5/mm23"
curl -sfL -o ons_d7f4.csv "${ons}/economy/inflationandpriceindices/timeseries/d7f4/mm23"
H="Accept: application/vnd.sdmx.data+csv; charset=utf-8"; B=https://sdmx.oecd.org/public/rest/data
C="BEL+CAN+DEU+DNK+FIN+FRA+GBR+IRL+ITA+JPN+NLD+NOR+SWE+USA"
curl -sf -o oecd_hou_ear.csv -H "$H" "$B/OECD.SDD.TPS,DSD_EAR@DF_HOU_EAR,/all?startPeriod=1955&dimensionAtObservation=AllDimensions"
curl -sf -o oecd_cpi.csv -H "$H" "$B/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/$C.Q.N.CPI.IX._T.N.?startPeriod=1955"
curl -sf -o oecd_tud_all.csv -H "$H" "$B/OECD.ELS.SAE,DSD_TUD_CBC@DF_TUD,/$C.......?startPeriod=1955"
curl -sf -o oecd_cbc_all.csv -H "$H" "$B/OECD.ELS.SAE,DSD_TUD_CBC@DF_CBC,/$C.......?startPeriod=1955"
curl -sf -o oecd_eo_unr.csv -H "$H" "$B/OECD.ECO.MAD,DSD_EO@DF_EO,/$C.UNR.A?startPeriod=1955"
curl -sfL -A "Mozilla/5.0" -o dmp_monthly.xlsx "https://www.bankofengland.co.uk/-/media/boe/files/decision-maker-panel-survey/2026/monthly-dmp-data-october-2026.xlsx"
curl -sfL -A "Mozilla/5.0" -o bie.xlsx "https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/business-inflation-expectations/bie-data.xlsx"
curl -sfL -A "Mozilla/5.0" -o sofie.xlsx "https://www.clevelandfed.org/-/media/files/webcharts/survey_of_firms/sofie_statistics.xlsx"
for s in PCEPI CUSR0000SA0L2 AHETPI WTISPLC A021RD3Q086SBEA NROU DEXUSUK; do
  curl -sf -o "$s.csv" "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$s"
done
curl -sfL -o ons_chmk.csv "${ons}/economy/inflationandpriceindices/timeseries/chmk/mm23"
curl -sf -o oecd_eo_annual.csv -H "$H" "$B/OECD.ECO.MAD,DSD_EO@DF_EO,/BEL+CAN+DEU+DNK+FIN+FRA+GBR+ITA+JPN+NLD+NOR+SWE+USA.WAGE+EE+UNR+PMGS+PCP.A?startPeriod=1955"
