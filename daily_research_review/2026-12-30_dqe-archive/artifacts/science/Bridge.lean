-- DQE 2026-12-30. One boarding bridge. The five bits always follow A,B,C,D,E.
-- Starts are in ascending order. The bridge is free exactly at departure + 5.
def bit (x : Bool) : Nat := if x then 1 else 0

def pairCost (x y : Bool) (departure nextStart : Nat) : Nat :=
  if nextStart < departure + 5 then bit x * bit y else 0

-- Each unordered pair occurs once. Times are minutes after 09:00.
def clashes (a b c d e : Bool) : Nat :=
  pairCost a b 20 10 + pairCost a c 20 25 + pairCost a d 20 45 + pairCost a e 20 50 +
  pairCost b c 40 25 + pairCost b d 40 45 + pairCost b e 40 50 +
  pairCost c d 45 45 + pairCost c e 45 50 + pairCost d e 65 50

-- Currency unit: 10,000 KRW.
def saved (a b c d e : Bool) : Nat :=
  6 * bit a + 10 * bit b + 7 * bit c + 6 * bit d + 5 * bit e

theorem conflictGraph (a b c d e : Bool) :
    clashes a b c d e = bit a * bit b + bit b * bit c + bit c * bit d + bit d * bit e := by
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> decide

theorem examples :
    clashes true false true false true = 0 ∧ saved true false true false true = 18 ∧
    clashes false true false true false = 0 ∧ saved false true false true false = 16 := by
  decide

-- The strict branch is -saved + 11*clashes > -18, written without subtraction.
theorem qubo (a b c d e : Bool) :
    saved a b c d e < 18 + 11 * clashes a b c d e ∨
    (a,b,c,d,e) = (true,false,true,false,true) := by
  rw [conflictGraph]
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> decide

theorem optimum (a b c d e : Bool) (feasible : clashes a b c d e = 0) :
    saved a b c d e < 18 ∨ (a,b,c,d,e) = (true,false,true,false,true) := by
  have h := qubo a b c d e
  rw [feasible] at h
  exact h

-- Under independent draws with success probability 1/4,
-- 1 - (3/4)^n >= 19/20 iff 20 * 3^n <= 4^n.
def meets95 (n : Nat) : Prop := 20 * 3^n ≤ 4^n

theorem boundary : 4^10 < 20 * 3^10 ∧ 20 * 3^11 ≤ 4^11 := by decide

theorem monotone (n m : Nat) (le : n ≤ m) (h : meets95 n) : meets95 m := by
  induction le with
  | refl => exact h
  | step _ ih =>
    unfold meets95
    rw [Nat.pow_succ, Nat.pow_succ, ← Nat.mul_assoc]
    exact Nat.mul_le_mul ih (by decide)

theorem threshold (n : Nat) : meets95 n ↔ 11 ≤ n := by
  constructor
  · intro h
    apply Nat.le_of_not_lt
    intro below
    exact (Nat.not_le_of_gt boundary.1) (monotone n 10 (Nat.le_of_lt_succ below) h)
  · intro enough
    exact monotone 11 n enough boundary.2

-- Times in hundredths of a second. Completion at exactly 1 second is allowed.
theorem deadline (n : Nat) : 50 + 5*n ≤ 100 ↔ n ≤ 10 := by
  change 50 + 5*n ≤ 50 + 5*10 ↔ n ≤ 10
  exact Nat.add_le_add_iff_left.trans (Nat.mul_le_mul_left_iff (by decide : 0 < 5))

theorem incompatible (n : Nat) : ¬ (meets95 n ∧ 50 + 5*n ≤ 100) := by
  intro h
  exact (by decide : ¬ (11 ≤ 10)) (Nat.le_trans ((threshold n).mp h.1) ((deadline n).mp h.2))

-- At 11 draws, a rational per-draw time u/v milliseconds must be <= 500/11 ms.
theorem timeCap (u v : Nat) (_positive : 0 < v) :
    500*v + 11*u ≤ 1000*v ↔ 11*u ≤ 500*v := by
  change 500*v + 11*u ≤ (500+500)*v ↔ 11*u ≤ 500*v
  rw [Nat.add_mul]
  exact Nat.add_le_add_iff_left

#print axioms conflictGraph
#print axioms examples
#print axioms qubo
#print axioms optimum
#print axioms boundary
#print axioms monotone
#print axioms threshold
#print axioms deadline
#print axioms incompatible
#print axioms timeCap
