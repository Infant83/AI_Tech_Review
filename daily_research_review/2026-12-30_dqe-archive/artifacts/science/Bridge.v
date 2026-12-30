From Stdlib Require Import NArith PeanoNat.
Open Scope N_scope.

(* DQE 2026-12-30. One boarding bridge. The five bits always follow A,B,C,D,E.
   Starts are in ascending order. The bridge is free exactly at departure + 5. *)
Definition bit (x : bool) : N := if x then 1 else 0.

Definition pairCost (x y : bool) (departure nextStart : N) : N :=
  if nextStart <? departure + 5 then bit x * bit y else 0.

(* Each unordered pair occurs once. Times are minutes after 09:00. *)
Definition clashes (a b c d e : bool) : N :=
  pairCost a b 20 10 + pairCost a c 20 25 + pairCost a d 20 45 + pairCost a e 20 50 +
  pairCost b c 40 25 + pairCost b d 40 45 + pairCost b e 40 50 +
  pairCost c d 45 45 + pairCost c e 45 50 + pairCost d e 65 50.

(* Currency unit: 10,000 KRW. *)
Definition saved (a b c d e : bool) : N :=
  6 * bit a + 10 * bit b + 7 * bit c + 6 * bit d + 5 * bit e.

Theorem conflictGraph (a b c d e : bool) :
  clashes a b c d e = bit a * bit b + bit b * bit c + bit c * bit d + bit d * bit e.
Proof. destruct a,b,c,d,e; reflexivity. Qed.

Theorem examples :
  clashes true false true false true = 0 /\ saved true false true false true = 18 /\
  clashes false true false true false = 0 /\ saved false true false true false = 16.
Proof. repeat split; reflexivity. Qed.

(* The strict branch is -saved + 11*clashes > -18, written without subtraction. *)
Theorem qubo (a b c d e : bool) :
  saved a b c d e < 18 + 11 * clashes a b c d e \/
  (a,b,c,d,e) = (true,false,true,false,true).
Proof.
  rewrite conflictGraph. destruct a,b,c,d,e;
    first [left; reflexivity | right; reflexivity].
Qed.

Theorem optimum (a b c d e : bool) (feasible : clashes a b c d e = 0) :
  saved a b c d e < 18 \/ (a,b,c,d,e) = (true,false,true,false,true).
Proof. pose proof (qubo a b c d e) as h. rewrite feasible in h. exact h. Qed.

(* Number of draws is a natural. Products use binary naturals. *)
Fixpoint power (x : N) (n : nat) : N :=
  match n with O => 1 | S k => power x k * x end.

(* Under independent draws with success probability 1/4,
   1 - (3/4)^n >= 19/20 iff 20 * 3^n <= 4^n. *)
Definition meets95 (n : nat) : Prop := 20 * power 3 n <= power 4 n.

Theorem boundary : power 4 10 < 20 * power 3 10 /\ 20 * power 3 11 <= power 4 11.
Proof. split. - reflexivity. - discriminate. Qed.

Theorem monotone (n m : nat) (le : (n <= m)%nat) (h : meets95 n) : meets95 m.
Proof.
  induction le as [|k le ih].
  - exact h.
  - unfold meets95. cbn [power]. rewrite N.mul_assoc.
    apply N.mul_le_mono. + exact ih. + discriminate.
Qed.

Theorem threshold (n : nat) : meets95 n <-> (11 <= n)%nat.
Proof.
  split.
  - intro h. apply Nat.nlt_ge. intro below.
    apply (proj1 (N.lt_nge _ _) (proj1 boundary)).
    exact (monotone n 10%nat (proj1 (Nat.lt_succ_r n 10) below) h).
  - intro enough. exact (monotone 11%nat n enough (proj2 boundary)).
Qed.

(* Times in hundredths of a second. Completion at exactly 1 second is allowed. *)
Theorem deadline (n : nat) : (50 + 5*n <= 100 <-> n <= 10)%nat.
Proof.
  change (50 + 5*n <= 50 + 5*10 <-> n <= 10)%nat.
  apply iff_trans with (5*n <= 5*10)%nat.
  - symmetry. apply Nat.add_le_mono_l.
  - symmetry. apply Nat.mul_le_mono_pos_l. exact (Nat.lt_0_succ 4).
Qed.

Theorem incompatible (n : nat) : ~ (meets95 n /\ (50 + 5*n <= 100)%nat).
Proof.
  intros [h t]. apply (Nat.lt_irrefl 10).
  exact (Nat.le_trans 11 n 10 (proj1 (threshold n) h) (proj1 (deadline n) t)).
Qed.

(* At 11 draws, a rational per-draw time u/v milliseconds must be <= 500/11 ms. *)
Theorem timeCap (u v : N) (_positive : 0 < v) :
  500*v + 11*u <= 1000*v <-> 11*u <= 500*v.
Proof.
  change (500*v + 11*u <= (500+500)*v <-> 11*u <= 500*v).
  rewrite N.mul_add_distr_r. symmetry. apply N.add_le_mono_l.
Qed.

Print Assumptions conflictGraph.
Print Assumptions examples.
Print Assumptions qubo.
Print Assumptions optimum.
Print Assumptions boundary.
Print Assumptions monotone.
Print Assumptions threshold.
Print Assumptions deadline.
Print Assumptions incompatible.
Print Assumptions timeCap.
