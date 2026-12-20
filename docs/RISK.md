# Recorded payable decisions

Each page has one target. Rates per 1,000 use all pages. Intervals use 2,000 paired source bootstrap draws with seed 42. A zero-error sample has a degenerate bootstrap interval and cannot establish zero future risk. Timings sum recorded model calls. Methods differ in coverage and compute.

## stress_fresh · 300 pages from 100 sources

|Method|Coverage|Accepted accuracy|Review|Abstain|Wrong|Errors/1k (95%)|Fewer/1k vs B0 (95%)|Calls/page|Mean s/page|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|B0|93.00%|86.74%|2.00%|5.00%|37|123.3 (90.0–156.7)|0.0 (0.0–0.0)|1.00|3.32|
|B1|91.67%|91.27%|1.33%|7.00%|24|80.0 (50.0–113.3)|43.3 (16.7–70.0)|1.00|6.21|
|V1|89.33%|92.91%|3.67%|7.00%|19|63.3 (36.7–90.0)|60.0 (33.3–86.7)|1.00|6.21|
|v3|85.00%|97.65%|8.00%|7.00%|6|20.0 (6.7–36.7)|103.3 (73.3–133.3)|2.83|12.90|
|v4|78.67%|100.00%|14.33%|7.00%|0|0.0 (0.0–0.0)|123.3 (90.0–156.7)|3.59|25.00|

## intl_fresh · 180 pages from 60 sources

|Method|Coverage|Accepted accuracy|Review|Abstain|Wrong|Errors/1k (95%)|Fewer/1k vs B0 (95%)|Calls/page|Mean s/page|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|B0|80.56%|80.00%|13.33%|6.11%|29|161.1 (111.1–211.1)|0.0 (0.0–0.0)|1.00|1.96|
|B1|85.00%|87.58%|3.89%|11.11%|19|105.6 (66.7–144.4)|55.6 (11.1–100.0)|1.00|4.21|
|V1|83.33%|88.67%|5.56%|11.11%|17|94.4 (55.6–133.3)|66.7 (22.2–111.1)|1.00|4.21|
|v3|61.67%|99.10%|27.22%|11.11%|1|5.6 (0.0–16.7)|155.6 (105.6–205.6)|2.77|8.24|
|v4|62.22%|99.11%|26.67%|11.11%|1|5.6 (0.0–16.7)|155.6 (105.6–205.6)|3.27|12.82|
