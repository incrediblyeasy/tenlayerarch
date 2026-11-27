# Phase 1.2: [12]-style features vs receiver-only vs ours (simulated, validation sets, exploratory)

Plan `configs/phase12_plan.json`. LightGBM, persistence 5.

| arm | n | detection (val) | F1 | PR-AUC | CT recall (95%) | CT F1 | weak CT recall | weak detection | hold-out FA/h (upper 95%) |
|---|---|---|---|---|---|---|---|---|---|
| X | 4 | 0.452 | 0.603 | 0.406 | 0.00 (0.00-0.18) | 0.00 | 0.00 | 0.426 | 0.36 (0.59) |
| RX | 12 | 0.595 | 0.682 | 0.654 | 0.44 (0.25-0.66) | 0.36 | 0.28 | 0.493 | 0.91 (1.25) |
| X+RX | 16 | 0.698 | 0.775 | 0.737 | 0.44 (0.25-0.66) | 0.41 | 0.28 | 0.645 | 0.89 (1.22) |
| A | 18 | 0.849 | 0.915 | 0.864 | 0.44 (0.25-0.66) | 0.59 | 0.18 | 0.781 | 0.43 (0.68) |
| B | 26 | 0.968 | 0.928 | 0.930 | 0.78 (0.55-0.91) | 0.60 | 0.72 | 0.955 | 0.96 (1.31) |
