# M3 b050: routes of the selected policies

**P1_minE** (= P4_minA, P4_maxA)

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > D > F [OK]`

**P1_maxE**

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > G > F [OK]`

**P2_minE** (= P3_minA)

- p = 1: `B > CH +R > D > F [OK]`

**P2_cycle** (eps = 0.1): at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

**P3_loop** (eps = 0.1): at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

