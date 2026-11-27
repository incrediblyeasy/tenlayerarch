# Kinematic estimator Week 2: CUSUM gate (simulated)

Plan `docs/plans/KINEMATIC_CONSISTENCY_PLAN.md` (Week 2), config `configs/kinematic_week2_plan.json`. One global gate.

Gate: k = 10.29 m, h = 126.0 m s (calibration: 0.47 FA/h over 30.0 h); e99 = 13.5 m.

- Check 1 (corridor): 32 of 160 ramp sessions exceed B(rho); largest excess 21.1 m. **FAIL**
- Check 2 (clean FA): 15 events in 30.0 h = 0.50/h (upper 95% 0.82); by platform {'multirotor_hover': (5, 7.5), 'multirotor_maneuver': (0, 7.5), 'fixed_wing': (3, 7.5), 'large_slow': (7, 7.5)}. **PASS**
- Check 4 (gate load, clean rows in 10 s hold): 0.0007. **PASS**

Gate-only detection (not a rule): consistent takeover 0.56 (median delay 25.252066338299954), by platform {'multirotor_hover': 0.525, 'multirotor_maneuver': 0.625, 'fixed_wing': 0.575, 'large_slow': 0.525}; accel < 0.15: 0.23, >= 0.15: 0.75; ramp 0.49 (median delay 25.278146508655183), by platform {'multirotor_hover': 0.475, 'multirotor_maneuver': 0.45, 'fixed_wing': 0.525, 'large_slow': 0.525}.

## Reading (written after the run)

- Evaluation clean time is 30 h (600 sessions x 4 platforms x 45 s after the gate starts), not the 166.7 h written in the plan; that was an arithmetic error, corrected in the plan file after the run. No rule used it. A point estimate of 0.50/h on 15 events is a weak figure (upper 95% 0.82); platform counts are 5, 0, 3 and 7 events in 7.5 h each, so large_slow alone is 0.93/h.
- Check 1 **failed** as pre-registered: 32 of 160 ramp sessions exceed B(rho), by up to 21 m. All 32 have a ramp rate of 1.17 m/s or more, 21 were detected but late and 11 never alarmed. The derived bound leaves out terms that the run shows matter: the 3 s smoothing lag (about 1.5 s x rate, 3 m at 2 m/s), the negative tail of the clean statistic and the kinematic estimator's own drift. Nothing was changed and re-run on this data. The measured worst undetected offset is about 50 m for ramps up to 2 m/s in this simulator; that is a measurement on this set, not a proved bound.
- Gate-only detection is 0.56 for consistent takeover (0.23 below 0.15 m/s^2, 0.75 at or above) and 0.49 for ramp (0 for rates below 0.5 m/s, 0.80 at or above 1.0 m/s). Median delay about 25 s. The gate is cheap and catches the strong cases, not the slow ones that motivated the proposal; slow ramps stay inside the baseline noise (k = 10.3 m).
- Check 4 (gate load 0.07%) passes, but follows from the 0.5 FA/h calibration and says little about the real classifier load.
- Consequence for Week 3: the 0.80 consistent-takeover target would have to come from the classifier with residual features, and the gate would miss most of the slow takeovers that the classifier is supposed to catch, so the proposed gating (classifier runs only on gate alarms) would lose them. A test of the classifier on all rows with the residual features added is the honest next step.
