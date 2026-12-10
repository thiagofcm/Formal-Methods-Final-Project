# M5 b025: routes of the selected policies

**P1_minE** (= P4_minA, P4_maxA)

- p = 0.97: `CH2 > CH +R > B > A > B > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

**P1_maxE**

- p = 0.97: `CH2 > CH +R > D > A > D > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

**P2_minE** (= P3_minA)

- p = 1: `CH2 +R > G > CH > B > A > B > CH [OK]`

**P2_cycle** (eps = 0.1): at <(CH2, 100), q0> take move(E) w.p. 1-eps, then move(CH2) / recharge back to CH2 (expected cycle energy 44), else follow the base policy

**P3_loop** (eps = 0.1): at <(CH2, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

