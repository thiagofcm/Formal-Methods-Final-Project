# Optimal policy sets: grid_onediag.yaml, gamma 0.95

Ranges over all stationary randomized policies optimal for each objective (exact, infinite horizon). Single value: fixed over the set. [a, b]: attained bounds. (a: infimum not attained. ∞): unbounded, caused by the listed end component (a loop the set can repeat with any probability while keeping its objective optimal).

## `F at_CH2` from (CH, 100)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.9215 | 17.55 | 1 | 0 |
| P2 | 1 | (0, 0.9025] | [30, ∞) | [2, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.9025] | 30 | [2, ∞) | [0, ∞) |
| P4 | 0.97 | 0.9215 | 17.55 | 1 | 0 |

- P2 energy unbounded: 1 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 21), q0>, move(B) at <(A, 22), q0>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 611.7, ε=0.01: 7051, ε=0.001: 7.159e+04
- P2 actions unbounded: 1 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 21), q0>, move(B) at <(A, 22), q0>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 55.47, ε=0.01: 644.3, ε=0.001: 6544
- P2 recharges unbounded: 1 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 21), q0>, move(B) at <(A, 22), q0>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 9.011, ε=0.01: 111.8, ε=0.001: 1142
- P3 actions unbounded: 1 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 11, ε=0.01: 101, ε=0.001: 1001
- P3 recharges unbounded: 1 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 9, ε=0.01: 99, ε=0.001: 999

_0.34 s; masks: P1 A* tol 1e-10, max incl. 0e+00, min excl. 0.019, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 3e-08, max incl. 2e-15, min excl. 1, P4 A4 tol 2e-08, max incl. 0e+00, min excl. None_

## `F(at_D & F at_B)` from (CH2, 100)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.7901 | [61.2, 67.99] | 3.91 | 0 |
| P2 | 1 | (0, 0.7738] | [58, ∞) | [5, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.7738] | 58 | [5, ∞) | [0, ∞) |
| P4 | 0.97 | 0.7901 | 61.2 | 3.91 | 0 |

- P2 energy unbounded: 2 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 22), q0>, move(B) at <(A, 24), q0>, ... (536 actions on 261 states)}; exact π_ε witness ε=0.1: 523.3, ε=0.01: 5008, ε=0.001: 4.988e+04
- P2 actions unbounded: 2 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 22), q0>, move(B) at <(A, 24), q0>, ... (536 actions on 261 states)}; exact π_ε witness ε=0.1: 47.78, ε=0.01: 475.2, ε=0.001: 4752
- P2 recharges unbounded: 2 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 22), q0>, move(B) at <(A, 24), q0>, ... (536 actions on 261 states)}; exact π_ε witness ε=0.1: 8.914, ε=0.01: 95.27, ε=0.001: 959.4
- P3 actions unbounded: 1 end component(s), e.g. {recharge at <(CH2, 100), q0>}; exact π_ε witness ε=0.1: 14, ε=0.01: 104, ε=0.001: 1004
- P3 recharges unbounded: 1 end component(s), e.g. {recharge at <(CH2, 100), q0>}; exact π_ε witness ε=0.1: 9, ε=0.01: 99, ε=0.001: 999

_0.64 s; masks: P1 A* tol 1e-10, max incl. 1e-16, min excl. 0.016, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 6e-08, max incl. 2e-14, min excl. 0.097, P4 A4 tol 6e-08, max incl. 0e+00, min excl. 7_

## `F at_A & F at_CH` from (D, 100)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.8574 | [31, 59] | 3 | 0 |
| P2 | 1 | (0, 0.8574] | [31, ∞) | [3, ∞) | [0, ∞) |
| P3 | 1 | 0.8574 | 31 | 3 | 0 |
| P4 | 1 | 0.8574 | 31 | 3 | 0 |

- P2 energy unbounded: 3 end component(s), e.g. {move(CH) at <(B, 10), q2>, move(CH) at <(B, 11), q2>, move(CH) at <(B, 12), q2>, ... (822 actions on 414 states)}; exact π_ε witness ε=0.1: 180.9, ε=0.01: 1658, ε=0.001: 1.648e+04
- P2 actions unbounded: 3 end component(s), e.g. {move(CH) at <(B, 10), q2>, move(CH) at <(B, 11), q2>, move(CH) at <(B, 12), q2>, ... (822 actions on 414 states)}; exact π_ε witness ε=0.1: 15.47, ε=0.01: 146.2, ε=0.001: 1459
- P2 recharges unbounded: 3 end component(s), e.g. {move(CH) at <(B, 10), q2>, move(CH) at <(B, 11), q2>, move(CH) at <(B, 12), q2>, ... (822 actions on 414 states)}; exact π_ε witness ε=0.1: 2.259, ε=0.01: 29.1, ε=0.001: 299

_1.12 s; masks: P1 A* tol 1e-10, max incl. 0e+00, min excl. 0.045, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 3e-08, max incl. 2e-15, min excl. 1, P4 A4 tol 3e-08, max incl. 0e+00, min excl. 7_

## `F(at_B & F at_E)` from (CH2, 50)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.7901 | 39.33 | 3.91 | 0 |
| P2 | 1 | (0, 0.7448] | [54, ∞) | [5.75, ∞) | [0.75, ∞) |
| P3 | 1 | (0, 0.7448] | 54 | [5.75, ∞) | [0.75, ∞) |
| P4 | 0.97 | 0.7901 | 39.33 | 3.91 | 0 |

- P2 energy unbounded: 2 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (752 actions on 409 states)}; exact π_ε witness ε=0.1: 295.6, ε=0.01: 2334, ε=0.001: 2.268e+04
- P2 actions unbounded: 2 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (752 actions on 409 states)}; exact π_ε witness ε=0.1: 27.11, ε=0.01: 223.3, ε=0.001: 2184
- P2 recharges unbounded: 2 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (752 actions on 409 states)}; exact π_ε witness ε=0.1: 5.399, ε=0.01: 49.63, ε=0.001: 492.4
- P3 actions unbounded: 3 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 11.31, ε=0.01: 61.94, ε=0.001: 568.2
- P3 recharges unbounded: 3 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 6.315, ε=0.01: 56.94, ε=0.001: 563.2

_0.77 s; masks: P1 A* tol 1e-10, max incl. 1e-16, min excl. 0.04, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 5e-08, max incl. 7e-15, min excl. 0.25, P4 A4 tol 4e-08, max incl. 0e+00, min excl. None_

## `F(at_CH2 & F(at_A & F at_CH))` from (B, 100)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9409 | 0.6571 | [71.77, 89.06] | 6.734 | 0 |
| P2 | 1 | (0, 0.6027] | [100, ∞) | [9.875, ∞) | [0.7969, ∞) |
| P3 | 1 | (0, 0.6027] | 100 | [9.875, ∞) | [0.875, ∞) |
| P4 | 0.9409 | 0.6571 | 71.77 | 6.734 | 0 |

- P2 energy unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 21), q0>, move(B) at <(A, 22), q0>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 558.6, ε=0.01: 4775, ε=0.001: 4.705e+04
- P2 actions unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 21), q0>, move(B) at <(A, 22), q0>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 50.84, ε=0.01: 436.5, ε=0.001: 4301
- P2 recharges unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q0>, move(B) at <(A, 21), q0>, move(B) at <(A, 22), q0>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 7.698, ε=0.01: 74.99, ε=0.001: 749.8
- P3 actions unbounded: 3 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 11.86, ε=0.01: 26.86, ε=0.001: 176.9
- P3 recharges unbounded: 3 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 2.86, ε=0.01: 17.86, ε=0.001: 167.9

_1.25 s; masks: P1 A* tol 1e-10, max incl. 0e+00, min excl. 0.014, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 1e-07, max incl. 7e-13, min excl. 0.016, P4 A4 tol 7e-08, max incl. 4e-15, min excl. 21_

## `F(at_A & F(at_CH2 & F at_CH))` from (CH2, 100)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9127 | 0.6374 | 79.01 | 6.791 | 0 |
| P2 | 1 | (0, 0.5688] | [122, ∞) | [11, ∞) | [1, ∞) |
| P3 | 1 | (0, 0.5688] | 122 | [11, ∞) | [1, ∞) |
| P4 | 0.9127 | 0.6374 | 79.01 | 6.791 | 0 |

- P2 energy unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 771.7, ε=0.01: 7089, ε=0.001: 7.039e+04
- P2 actions unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 69.71, ε=0.01: 647.3, ε=0.001: 6433
- P2 recharges unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 11.29, ε=0.01: 112.1, ε=0.001: 1122
- P3 actions unbounded: 4 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 13.81, ε=0.01: 36.31, ε=0.001: 261.3
- P3 recharges unbounded: 4 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 3.814, ε=0.01: 26.31, ε=0.001: 251.3

_1.28 s; masks: P1 A* tol 1e-10, max incl. 1e-16, min excl. 0.0096, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 1e-07, max incl. 9e-14, min excl. 0.088, P4 A4 tol 8e-08, max incl. 4e-15, min excl. None_

## `F(at_A & F(at_CH2 & F at_CH))` from (G, 25)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9127 | 0.5752 | [85.38, 104.5] | [8.761, 8.791] | [0.97, 1] |
| P2 | 1 | (0, 0.5133] | [130, ∞) | [13, ∞) | [2, ∞) |
| P3 | 1 | (0, 0.5133] | 130 | [13, ∞) | [2, ∞) |
| P4 | 0.9127 | 0.5752 | 85.38 | 8.761 | 0.97 |

- P2 energy unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 779.7, ε=0.01: 7097, ε=0.001: 7.04e+04
- P2 actions unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 71.71, ε=0.01: 649.3, ε=0.001: 6435
- P2 recharges unbounded: 3 end component(s), e.g. {move(B) at <(A, 20), q1>, move(B) at <(A, 21), q1>, move(B) at <(A, 22), q1>, ... (533 actions on 292 states)}; exact π_ε witness ε=0.1: 12.29, ε=0.01: 113.1, ε=0.001: 1123
- P3 actions unbounded: 4 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 15.81, ε=0.01: 38.31, ε=0.001: 263.3
- P3 recharges unbounded: 4 end component(s), e.g. {recharge at <(CH, 100), q0>}; exact π_ε witness ε=0.1: 4.814, ε=0.01: 27.31, ε=0.001: 252.3

_0.89 s; masks: P1 A* tol 1e-10, max incl. 1e-16, min excl. 0.0096, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.03, P3 A3 tol 1e-07, max incl. 5e-14, min excl. 0.39, P4 A4 tol 9e-08, max incl. 4e-15, min excl. 1.6_

## `!at_CH U at_CH2` from (B, 50)

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.3 | 0.2321 | 42.4 | 3.75 | 0 |
| P2 | 0.3 | 0.2321 | 42.4 | 3.75 | 0 |
| P3 | 0.3 | 0.2321 | 42.4 | 3.75 | 0 |
| P4 | 0.3 | 0.2321 | 42.4 | 3.75 | 0 |


_0.20 s; masks: P1 A* tol 1e-10, max incl. 1e-16, min excl. 0.12, P2 A2 tol 1e-10, max incl. 0e+00, min excl. 0.18, P3 A3 tol 4e-08, max incl. 0e+00, min excl. None, P4 A4 tol 4e-08, max incl. 0e+00, min excl. None_
