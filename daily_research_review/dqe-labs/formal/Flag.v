From Stdlib Require Import NArith List.
Import ListNotations.
Open Scope N_scope.

(* Row (w,t) encodes address probability w/P and conditional flag probability t/Z. *)
Definition Row := (N * N)%type.

Fixpoint mass (rs : list Row) : N :=
  match rs with
  | [] => 0
  | r :: rest => fst r + mass rest
  end.

Fixpoint flag (rs : list Row) : N :=
  match rs with
  | [] => 0
  | r :: rest => fst r * snd r + flag rest
  end.

Fixpoint capped (Z : N) (rs : list Row) : Prop :=
  match rs with
  | [] => True
  | r :: rest => snd r <= Z /\ capped Z rest
  end.

Theorem upper (Z : N) (rs : list Row) :
  capped Z rs -> flag rs <= mass rs * Z.
Proof.
  induction rs as [| x xs IH].
  - intros _. apply N.le_0_l.
  - simpl. intros [hx hxs]. rewrite N.mul_add_distr_r.
    apply N.add_le_mono.
    + apply N.mul_le_mono_l. exact hx.
    + apply IH. exact hxs.
Qed.

Theorem normalized (P Z : N) (rs : list Row) :
  0 < P -> 0 < Z -> mass rs = P -> capped Z rs ->
  0 < P * Z /\ flag rs <= P * Z.
Proof.
  intros hp hz hm hc. split.
  - apply N.mul_pos_pos; assumption.
  - rewrite <- hm. apply upper. exact hc.
Qed.

(* Keep the row's weight, change only its conditional flag from zero to t. *)
Theorem restore (l r : list Row) (w t : N) :
  flag (l ++ (w,t) :: r) = flag (l ++ (w,0) :: r) + w * t.
Proof.
  induction l as [| x xs IH].
  - simpl. rewrite N.mul_0_r, N.add_0_l. apply N.add_comm.
  - simpl. rewrite IH. apply N.add_assoc.
Qed.

Theorem boundary :
  flag [(0,1);(1,1)] = flag [(0,0);(1,1)] /\
  flag [(1,2)] > mass [(1,2)] * 1.
Proof. split; reflexivity. Qed.

Print Assumptions upper.
Print Assumptions normalized.
Print Assumptions restore.
Print Assumptions boundary.

(* The two wind bids have differences in thousands of won. Adding the respective
   shortfall to 280*a gives the offset 240 in both cases. Denominator 10*7 = 70. *)
Theorem wind :
  flag [(1,0);(2,5);(3,7);(4,7)] = 59 /\
  flag [(1,0);(2,0);(3,7);(4,7)] = 49 /\
  280 * 59 + 4 * 70 = 240 * 70 /\ 280 * 49 + 44 * 70 = 240 * 70.
Proof. repeat split; reflexivity. Qed.

Print Assumptions wind.

Definition verified (P Z : N) (l : list Row) (w t : N) (r : list Row) (a b : N) : Prop :=
  0 < P /\ 0 < Z /\ mass (l ++ (w,t) :: r) = P /\ capped Z (l ++ (w,t) :: r) /\
  flag (l ++ (w,0) :: r) = a /\ flag (l ++ (w,t) :: r) = b /\
  a + w * t = b /\ a < b /\ b <= P * Z.

(* Instances from cases.py *)

Theorem dqe01 : verified 4 1 [(1,1);(1,1)] 1 1 [(1,0)] 2 3.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe01.

Theorem dqe02 : verified 2 1000000000000000 [] 1 165298888221587 [(1,1000000000000000)] 1000000000000000 1165298888221587.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe02.

Theorem dqe03 : verified 6 36 [(1,1)] 4 16 [(1,1);(0,0)] 2 66.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe03.

Theorem dqe04 : verified 10 3 [(1,3)] 9 1 [] 3 12.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe04.

Theorem dqe05 : verified 10 90949470177292823791503906250000000000000000000000000000000000000000 [(9,89605156705016762104459456075288623673250185674987733364105224609375)] 1 50413254580148436959438040140983326199124777748987916253807545551999 [] 806446410345150858940135104677597613059251671074889600276947021484375 856859664925299295899573144818580939258376448823877516530754567036374.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe05.

Theorem dqe06 : verified 12 7 [(0,4);(3,7)] 8 4 [(1,7)] 28 60.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe06.

Theorem dqe07 : verified 2 10 [(1,1)] 1 6 [] 1 7.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe07.

Theorem dqe08 : verified 10 4 [(9,4)] 1 3 [] 36 39.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe08.

Theorem dqe09 : verified 2 19 [(1,5)] 1 6 [] 5 11.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe09.

Theorem dqe10 : verified 2 1000000000000000 [(1,856991544191037)] 1 905674534960112 [] 856991544191037 1762666079151149.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe10.

Theorem dqe11 : verified 10 250 [(9,7)] 1 25 [] 63 88.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe11.

Theorem dqe12 : verified 9 10 [(4,0)] 5 1 [] 0 5.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe12.

Theorem dqe13 : verified 4 1 [(1,1);(1,0)] 1 1 [(1,0)] 1 2.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe13.

Theorem dqe14 : verified 4 1 [(1,1)] 1 1 [(1,0);(1,0)] 1 2.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe14.

Theorem dqe15 : verified 4 1 [] 1 1 [(1,0);(1,0);(1,0)] 0 1.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe15.

Theorem dqe16 : verified 25 2 [(1,0);(4,0);(4,0)] 16 1 [] 0 16.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe16.

Theorem dqe17 : verified 256 1024 [(175,1024)] 81 781 [] 179200 242461.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe17.

Theorem dqe18 : verified 4 1 [(1,1);(1,0)] 1 1 [(1,0)] 1 2.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe18.

Theorem dqe19 : verified 50 2 [(35,0);(10,0)] 4 1 [(1,2)] 2 6.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe19.

Theorem dqe20 : verified 10 2 [] 3 1 [(2,2);(3,2);(2,0)] 10 13.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe20.

Theorem dqe21 : verified 6 1 [(3,0);(1,0);(1,0)] 1 1 [] 0 1.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe21.

Theorem dqe22 : verified 4 24 [(1,14)] 1 6 [(1,9);(1,23)] 46 52.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe22.

Theorem dqe23 : verified 3 1 [(0,0);(1,1);(1,0)] 1 1 [] 1 2.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe23.

Theorem dqe24 : verified 10 7 [(1,0)] 2 5 [(3,7);(4,7)] 49 59.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions dqe24.
