# M2 b100: routes of the selected policies

**P1_minE** (= P2_minE, P3_minA, P4_minA, P4_maxA)

- p = 1: `E > CH > B > A [OK]`

**P1_maxE**

- p = 1: `E > C > B > A [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> take move(E) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

**P3_loop** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

