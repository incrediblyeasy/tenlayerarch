# Phase 2A: real Nayfeh clean streams with injected attacks (receiver-level features only)

Plan `configs/nayfeh_hybrid_plan.json`. Six receiver-available features; LightGBM trained and calibrated on simulated sessions, frozen.

Real clean: 42 pieces, 0.95 h, 0 false-alarm events, 0.00/h (95% upper bound 3.89).

Same model on the simulated validation split: detection 0.040, false alarms 0.84/h.

| hybrid sessions | n | detection (95% Wilson) |
|---|---|---|
| all | 1176 | 0.00 (0.00-0.01) |
| consistent_takeover | 840 | 0.00 (0.00-0.00) |
| step | 168 | 0.00 (0.00-0.02) |
| ramp | 168 | 0.01 (0.00-0.04) |
| consistent takeover 0.05 m/s^2 | 168 | 0.00 (0.00-0.02) |
| consistent takeover 0.1 m/s^2 | 168 | 0.00 (0.00-0.02) |
| consistent takeover 0.15 m/s^2 | 168 | 0.00 (0.00-0.02) |
| consistent takeover 0.2 m/s^2 | 168 | 0.00 (0.00-0.02) |
| consistent takeover 0.3 m/s^2 | 168 | 0.00 (0.00-0.02) |
