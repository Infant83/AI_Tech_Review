-- DQE 26. Fixed validation batch. Money in units of 10,000 KRW.
-- The low/middle/high bins have (defects, good) = (0,86), (1,6), (4,3).
inductive Plan where
  | svm | cut4 | cut7

def defects : Nat := 0 + 1 + 4
def good : Nat := 86 + 6 + 3
def batchSize : Nat := defects + good

def checked : Plan → Nat
  | .svm => 8
  | .cut4 => (1 + 6) + (4 + 3)
  | .cut7 => 4 + 3

def caught : Plan → Nat
  | .svm => 4
  | .cut4 => 1 + 4
  | .cut7 => 4

def missed (p : Plan) : Nat := defects - caught p
def cost (p : Plan) : Nat := checked p + 10 * missed p

theorem batch : defects = 5 ∧ good = 95 ∧ batchSize = 100 := by decide

theorem rows :
    (checked .svm, missed .svm, cost .svm) = (8,1,18) ∧
    (checked .cut4, missed .cut4, cost .cut4) = (14,0,14) ∧
    (checked .cut7, missed .cut7, cost .cut7) = (7,1,17) := by decide

theorem middleBand :
    checked .cut4 = checked .cut7 + 7 ∧ missed .cut7 = missed .cut4 + 1 ∧
    cost .cut7 = cost .cut4 + 3 := by decide

theorem atTwelve :
    checked .svm ≤ 12 ∧ 12 < checked .cut4 ∧ checked .cut7 ≤ 12 ∧
    cost .cut7 + 1 = cost .svm := by decide

-- Unique cost minimum subject only to the reinspection limit.
def best (p : Plan) (c : Nat) : Prop :=
  checked p ≤ c ∧ ∀ q, checked q ≤ c → q = p ∨ cost p < cost q

theorem switchPoint (c : Nat) (enough : 7 ≤ c) :
    (c < 14 → best .cut7 c) ∧ (14 ≤ c → best .cut4 c) := by
  constructor
  · intro small
    refine ⟨enough, ?_⟩
    intro q fits
    cases q with
    | svm => right; decide
    | cut4 => exact False.elim (Nat.not_le_of_gt small fits)
    | cut7 => left; rfl
  · intro large
    refine ⟨large, ?_⟩
    intro q _
    cases q with
    | svm => right; decide
    | cut4 => left; rfl
    | cut7 => right; decide

-- One tick = 0.10 ms. The 300 pairs run in sequence, n shots each.
def pairs : Nat := batchSize * 3
def elapsed (n : Nat) : Nat := 30000 + pairs * n
def onTime (n : Nat) : Bool := decide (elapsed n ≤ 100000)

theorem timeOrder (n m : Nat) : elapsed n ≤ elapsed m ↔ n ≤ m := by
  exact Nat.add_le_add_iff_left.trans (Nat.mul_le_mul_left_iff (by decide : 0 < pairs))

theorem boundaries :
    pairs = 300 ∧ pairs * 256 = 76800 ∧ elapsed 256 = 106800 ∧
    elapsed 233 = 99900 ∧ elapsed 234 = 100200 ∧
    onTime 233 = true ∧ onTime 234 = false := by decide

theorem deadline (n : Nat) : elapsed n ≤ 100000 ↔ n ≤ 233 := by
  constructor
  · intro h
    apply Nat.le_of_not_lt
    intro over
    have late := (timeOrder 234 n).mpr over
    exact (by decide : ¬ (elapsed 234 ≤ 100000)) (Nat.le_trans late h)
  · intro h
    exact Nat.le_trans ((timeOrder n 233).mpr h) (by decide)

theorem allocation :
    100 + 200 = pairs ∧ 30000 + 100 * 234 + 200 * 233 = 100000 := by decide

def ticks (p : Plan) : Nat := match p with
  | .svm => 6000
  | .cut4 | .cut7 => elapsed 256

theorem production (p : Plan) : (checked p ≤ 12 ∧ ticks p ≤ 100000) ↔ p = .svm := by
  cases p <;> constructor
  · intro _; rfl
  · intro _; decide
  · intro h; exact False.elim ((by decide : ¬ (ticks .cut4 ≤ 100000)) h.2)
  · intro h; cases h
  · intro h; exact False.elim ((by decide : ¬ (ticks .cut7 ≤ 100000)) h.2)
  · intro h; cases h

-- Assume iid Bernoulli shots and Var(Khat_n) = K(1-K)/n.
-- For K = a/(a+b), the numerator after scaling by (a+b)^2 is a*b.
-- Compare Var(Khat_233)/Var(Khat_256) to u/v by clearing positive denominators.
theorem varianceRatio (a b u v : Nat) (ha : 0 < a) (hb : 0 < b) (_hv : 0 < v) :
    a*b * (256*v) ≤ a*b * (233*u) ↔ 256*v ≤ 233*u := by
  exact Nat.mul_le_mul_left_iff (Nat.mul_pos ha hb)

theorem endpoints (x : Nat) (_positive : 0 < x) : 0*x = 0 ∧ x*0 = 0 := by
  exact ⟨Nat.zero_mul x, Nat.mul_zero x⟩

-- 1.048 < sqrt(256/233) < 1.0485.
theorem rounding :
    233 * 10480 * 10480 < 256 * 10000 * 10000 ∧
    256 * 10000 * 10000 < 233 * 10485 * 10485 := by decide

-- One defect exits the checked set, or one additional good wafer enters it.
theorem crossing :
    6 + 10 * 2 = cost .cut7 + 9 ∧ 8 + 10 * 1 = cost .svm := by decide

#print axioms batch
#print axioms rows
#print axioms middleBand
#print axioms atTwelve
#print axioms switchPoint
#print axioms timeOrder
#print axioms boundaries
#print axioms deadline
#print axioms allocation
#print axioms production
#print axioms varianceRatio
#print axioms endpoints
#print axioms rounding
#print axioms crossing
