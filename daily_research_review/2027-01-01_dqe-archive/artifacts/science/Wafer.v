From Stdlib Require Import NArith.
Open Scope N_scope.

(* DQE 26. Fixed validation batch. Money in units of 10,000 KRW.
   The low/middle/high bins have (defects, good) = (0,86), (1,6), (4,3). *)
Inductive Plan := svm | cut4 | cut7.

Definition defects : N := 0 + 1 + 4.
Definition good : N := 86 + 6 + 3.
Definition batchSize : N := defects + good.

Definition checked (p : Plan) : N :=
  match p with
  | svm => 8
  | cut4 => (1 + 6) + (4 + 3)
  | cut7 => 4 + 3
  end.

Definition caught (p : Plan) : N :=
  match p with
  | svm => 4
  | cut4 => 1 + 4
  | cut7 => 4
  end.

Definition missed (p : Plan) : N := defects - caught p.
Definition cost (p : Plan) : N := checked p + 10 * missed p.

Theorem batch : defects = 5 /\ good = 95 /\ batchSize = 100.
Proof. repeat split; reflexivity. Qed.

Theorem rows :
  (checked svm, missed svm, cost svm) = (8,1,18) /\
  (checked cut4, missed cut4, cost cut4) = (14,0,14) /\
  (checked cut7, missed cut7, cost cut7) = (7,1,17).
Proof. repeat split; reflexivity. Qed.

Theorem middleBand :
  checked cut4 = checked cut7 + 7 /\ missed cut7 = missed cut4 + 1 /\
  cost cut7 = cost cut4 + 3.
Proof. repeat split; reflexivity. Qed.

Theorem atTwelve :
  checked svm <= 12 /\ 12 < checked cut4 /\ checked cut7 <= 12 /\
  cost cut7 + 1 = cost svm.
Proof. repeat split; discriminate. Qed.

(* Unique cost minimum subject only to the reinspection limit. *)
Definition best (p : Plan) (c : N) : Prop :=
  checked p <= c /\ forall q, checked q <= c -> q = p \/ cost p < cost q.

Theorem switchPoint (c : N) (enough : 7 <= c) :
  (c < 14 -> best cut7 c) /\ (14 <= c -> best cut4 c).
Proof.
  split.
  - intro small. split. + exact enough.
    + intros q fits. destruct q.
      * right. reflexivity.
      * exfalso. exact (proj1 (N.lt_nge _ _) small fits).
      * left. reflexivity.
  - intro large. split. + exact large.
    + intros q fits. destruct q.
      * right. reflexivity.
      * left. reflexivity.
      * right. reflexivity.
Qed.

(* One tick = 0.10 ms. The 300 pairs run in sequence, n shots each. *)
Definition pairs : N := batchSize * 3.
Definition elapsed (n : N) : N := 30000 + pairs * n.
Definition onTime (n : N) : bool := elapsed n <=? 100000.

Theorem timeOrder (n m : N) : elapsed n <= elapsed m <-> n <= m.
Proof.
  unfold elapsed. apply iff_trans with (pairs * n <= pairs * m).
  - symmetry. apply N.add_le_mono_l.
  - symmetry. apply N.mul_le_mono_pos_l. reflexivity.
Qed.

Theorem boundaries :
  pairs = 300 /\ pairs * 256 = 76800 /\ elapsed 256 = 106800 /\
  elapsed 233 = 99900 /\ elapsed 234 = 100200 /\
  onTime 233 = true /\ onTime 234 = false.
Proof. repeat split; reflexivity. Qed.

Theorem deadline (n : N) : elapsed n <= 100000 <-> n <= 233.
Proof.
  split.
  - intro h. apply N.nlt_ge. intro over.
    pose proof (proj2 (N.le_succ_l 233 n) over) as tooMany.
    pose proof (proj2 (timeOrder 234 n) tooMany) as late.
    exact (proj1 (N.lt_nge _ _) (eq_refl : 100000 < elapsed 234)
      (N.le_trans _ _ _ late h)).
  - intro h. apply N.le_trans with (elapsed 233).
    + exact (proj2 (timeOrder n 233) h).
    + discriminate.
Qed.

Theorem allocation :
  100 + 200 = pairs /\ 30000 + 100 * 234 + 200 * 233 = 100000.
Proof. split; reflexivity. Qed.

Definition ticks (p : Plan) : N :=
  match p with
  | svm => 6000
  | cut4 | cut7 => elapsed 256
  end.

Theorem production (p : Plan) : (checked p <= 12 /\ ticks p <= 100000) <-> p = svm.
Proof.
  destruct p; split.
  - intros. reflexivity.
  - intros. split; discriminate.
  - intros [_ h]. exfalso. apply h. reflexivity.
  - discriminate.
  - intros [_ h]. exfalso. apply h. reflexivity.
  - discriminate.
Qed.

(* Assume iid Bernoulli shots and Var(Khat_n) = K(1-K)/n.
   For K = a/(a+b), the numerator after scaling by (a+b)^2 is a*b.
   Compare Var(Khat_233)/Var(Khat_256) to u/v by clearing positive denominators. *)
Theorem varianceRatio (a b u v : N) (ha : 0 < a) (hb : 0 < b) (_hv : 0 < v) :
  a*b * (256*v) <= a*b * (233*u) <-> 256*v <= 233*u.
Proof. symmetry. apply N.mul_le_mono_pos_l. apply N.mul_pos_pos; assumption. Qed.

Theorem endpoints (x : N) (_positive : 0 < x) : 0*x = 0 /\ x*0 = 0.
Proof. split. - apply N.mul_0_l. - apply N.mul_0_r. Qed.

(* 1.048 < sqrt(256/233) < 1.0485. *)
Theorem rounding :
  233 * 10480 * 10480 < 256 * 10000 * 10000 /\
  256 * 10000 * 10000 < 233 * 10485 * 10485.
Proof. split; reflexivity. Qed.

(* One defect exits the checked set, or one additional good wafer enters it. *)
Theorem crossing :
  6 + 10 * 2 = cost cut7 + 9 /\ 8 + 10 * 1 = cost svm.
Proof. split; reflexivity. Qed.

Print Assumptions batch.
Print Assumptions rows.
Print Assumptions middleBand.
Print Assumptions atTwelve.
Print Assumptions switchPoint.
Print Assumptions timeOrder.
Print Assumptions boundaries.
Print Assumptions deadline.
Print Assumptions allocation.
Print Assumptions production.
Print Assumptions varianceRatio.
Print Assumptions endpoints.
Print Assumptions rounding.
Print Assumptions crossing.
