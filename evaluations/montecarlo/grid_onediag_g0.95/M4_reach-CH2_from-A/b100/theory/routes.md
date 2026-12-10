# M4 b100: routes of the selected policies

**P1_minE** (= P4_minA, P4_maxA)

- p = 0.97: `A > B > CH > CH2 [OK]`
- p = 0.03: `A > B > CH > CH2 [FAIL(battery)]`

**P1_maxE**

- p = 0.97: `A > D > CH > CH2 [OK]`
- p = 0.03: `A > D > CH > CH2 [FAIL(battery)]`

**P2_minE** (= P3_minA)

- p = 0.75: `A > B > CH > G > CH2 [OK]`
- p = 0.25: `A > B > CH > E > CH2 [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> take move(D) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 44), else follow the base policy

**P3_loop** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

