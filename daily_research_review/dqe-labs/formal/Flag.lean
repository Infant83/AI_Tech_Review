-- Row (w,t) encodes address probability w/P and conditional flag probability t/Z.
abbrev Row := Nat × Nat

def mass : List Row → Nat
  | [] => 0
  | r :: rs => r.1 + mass rs

def flag : List Row → Nat
  | [] => 0
  | r :: rs => r.1 * r.2 + flag rs

def capped (Z : Nat) : List Row → Prop
  | [] => True
  | r :: rs => r.2 ≤ Z ∧ capped Z rs

theorem upper (Z : Nat) (rs : List Row) (h : capped Z rs) :
    flag rs ≤ mass rs * Z := by
  induction rs with
  | nil => exact Nat.zero_le _
  | cons r rs ih =>
    change r.2 ≤ Z ∧ capped Z rs at h
    exact Nat.le_trans (Nat.add_le_add (Nat.mul_le_mul_left r.1 h.1) (ih h.2))
      (Nat.le_of_eq (Nat.add_mul r.1 (mass rs) Z).symm)

theorem normalized (P Z : Nat) (rs : List Row)
    (hp : 0 < P) (hz : 0 < Z) (hm : mass rs = P) (hc : capped Z rs) :
    0 < P * Z ∧ flag rs ≤ P * Z := by
  exact ⟨Nat.mul_pos hp hz, Nat.le_trans (upper Z rs hc) (Nat.le_of_eq (congrArg (· * Z) hm))⟩

-- Keep the row's weight, change only its conditional flag from zero to t.
theorem restore (l r : List Row) (w t : Nat) :
    flag (l ++ (w,t) :: r) = flag (l ++ (w,0) :: r) + w * t := by
  induction l with
  | nil =>
    change w * t + flag r = w * 0 + flag r + w * t
    rw [Nat.mul_zero, Nat.zero_add, Nat.add_comm]
  | cons x xs ih =>
    change x.1 * x.2 + flag (xs ++ (w,t) :: r) =
      x.1 * x.2 + flag (xs ++ (w,0) :: r) + w * t
    rw [ih, Nat.add_assoc]

-- A zero-weight row cannot change the sum. Exceeding the cap can break the bound.
theorem boundary : flag [(0,1),(1,1)] = flag [(0,0),(1,1)] ∧
    flag [(1,2)] > mass [(1,2)] * 1 := by decide

#print axioms upper
#print axioms normalized
#print axioms restore
#print axioms boundary

-- The two wind bids have differences in thousands of won. Adding the respective
-- shortfall to 280*a gives the offset 240 in both cases. Denominator 10*7 = 70.
theorem wind :
    flag [(1,0),(2,5),(3,7),(4,7)] = 59 ∧
    flag [(1,0),(2,0),(3,7),(4,7)] = 49 ∧
    280 * 59 + 4 * 70 = 240 * 70 ∧ 280 * 49 + 44 * 70 = 240 * 70 := by decide

#print axioms wind

def verified (P Z : Nat) (l : List Row) (w t : Nat) (r : List Row) (a b : Nat) : Prop :=
  0 < P ∧ 0 < Z ∧ mass (l ++ (w,t) :: r) = P ∧ capped Z (l ++ (w,t) :: r) ∧
  flag (l ++ (w,0) :: r) = a ∧ flag (l ++ (w,t) :: r) = b ∧
  a + w * t = b ∧ a < b ∧ b ≤ P * Z

-- Instances from cases.py

theorem dqe01 : verified 4 1 [(1,1),(1,1)] 1 1 [(1,0)] 2 3 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe01

theorem dqe02 : verified 2 1000000000000000 [] 1 165298888221587 [(1,1000000000000000)] 1000000000000000 1165298888221587 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe02

theorem dqe03 : verified 6 36 [(1,1)] 4 16 [(1,1),(0,0)] 2 66 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe03

theorem dqe04 : verified 10 3 [(1,3)] 9 1 [] 3 12 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe04

theorem dqe05 : verified 10 90949470177292823791503906250000000000000000000000000000000000000000 [(9,89605156705016762104459456075288623673250185674987733364105224609375)] 1 50413254580148436959438040140983326199124777748987916253807545551999 [] 806446410345150858940135104677597613059251671074889600276947021484375 856859664925299295899573144818580939258376448823877516530754567036374 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe05

theorem dqe06 : verified 12 7 [(0,4),(3,7)] 8 4 [(1,7)] 28 60 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe06

theorem dqe07 : verified 2 10 [(1,1)] 1 6 [] 1 7 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe07

theorem dqe08 : verified 10 4 [(9,4)] 1 3 [] 36 39 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe08

theorem dqe09 : verified 2 19 [(1,5)] 1 6 [] 5 11 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe09

theorem dqe10 : verified 2 1000000000000000 [(1,856991544191037)] 1 905674534960112 [] 856991544191037 1762666079151149 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe10

theorem dqe11 : verified 10 250 [(9,7)] 1 25 [] 63 88 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe11

theorem dqe12 : verified 9 10 [(4,0)] 5 1 [] 0 5 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe12

theorem dqe13 : verified 4 1 [(1,1),(1,0)] 1 1 [(1,0)] 1 2 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe13

theorem dqe14 : verified 4 1 [(1,1)] 1 1 [(1,0),(1,0)] 1 2 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe14

theorem dqe15 : verified 4 1 [] 1 1 [(1,0),(1,0),(1,0)] 0 1 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe15

theorem dqe16 : verified 25 2 [(1,0),(4,0),(4,0)] 16 1 [] 0 16 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe16

theorem dqe17 : verified 256 1024 [(175,1024)] 81 781 [] 179200 242461 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe17

theorem dqe18 : verified 4 1 [(1,1),(1,0)] 1 1 [(1,0)] 1 2 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe18

theorem dqe19 : verified 50 2 [(35,0),(10,0)] 4 1 [(1,2)] 2 6 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe19

theorem dqe20 : verified 10 2 [] 3 1 [(2,2),(3,2),(2,0)] 10 13 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe20

theorem dqe21 : verified 6 1 [(3,0),(1,0),(1,0)] 1 1 [] 0 1 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe21

theorem dqe22 : verified 4 24 [(1,14)] 1 6 [(1,9),(1,23)] 46 52 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe22

theorem dqe23 : verified 3 1 [(0,0),(1,1),(1,0)] 1 1 [] 1 2 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe23

theorem dqe24 : verified 10 7 [(1,0)] 2 5 [(3,7),(4,7)] 49 59 := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms dqe24
