# M2 b100: routes of the selected policies

**P2_minE**

- p = 1: `E > CH > B > A [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> take move(E) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

