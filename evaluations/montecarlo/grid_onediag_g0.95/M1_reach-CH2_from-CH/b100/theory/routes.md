# M1 b100: routes of the selected policies

**P1_minE** (= P1_maxE, P4_minA, P4_maxA)

- p = 0.97: `CH > CH2 [OK]`
- p = 0.03: `CH > CH2 [FAIL(battery)]`

**P2_minE** (= P3_minA)

- p = 1: `CH > E > CH2 [OK]`

**P2_cycle** (eps = 0.1): at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

**P3_loop** (eps = 0.1): at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

