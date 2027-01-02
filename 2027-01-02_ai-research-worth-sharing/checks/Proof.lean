import Std
theorem qarl_lower (v0 v1 : Int) : ((0 : Int) ≤ v1) → (v1 ≤ (3 : Int)) → (v0 + v1 = (10 : Int)) → (v0 ≤ (12 : Int)) → ((7 : Int) ≤ v0) := by
  omega
#print axioms qarl_lower
theorem witness_qarl_lower : ((0 : Int) ≤ (3 : Int)) ∧ ((3 : Int) ≤ (3 : Int)) ∧ ((7 : Int) + (3 : Int) = (10 : Int)) ∧ ((7 : Int) ≤ (12 : Int)) ∧ ((7 : Int) ≤ (7 : Int)) ∧ ¬ ((8 : Int) ≤ (7 : Int)) := by
  decide
#print axioms witness_qarl_lower
theorem qarl_upper (v0 v1 : Int) : ((0 : Int) ≤ v1) → (v1 ≤ (3 : Int)) → (v0 + v1 = (10 : Int)) → (v0 ≤ (12 : Int)) → (v0 ≤ (10 : Int)) := by
  omega
#print axioms qarl_upper
theorem witness_qarl_upper : ((0 : Int) ≤ (0 : Int)) ∧ ((0 : Int) ≤ (3 : Int)) ∧ ((10 : Int) + (0 : Int) = (10 : Int)) ∧ ((10 : Int) ≤ (12 : Int)) ∧ ((10 : Int) ≤ (10 : Int)) ∧ ¬ ((10 : Int) ≤ (9 : Int)) := by
  decide
#print axioms witness_qarl_upper
