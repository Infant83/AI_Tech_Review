From Stdlib Require Import Lia ZArith.BinInt.
Open Scope Z_scope.
Theorem qarl_lower (v0 v1 : Z) : ((0) <= v1) -> (v1 <= (3)) -> (v0 + v1 = (10)) -> (v0 <= (12)) -> ((7) <= v0).
Proof. intros. lia. Qed.
Print Assumptions qarl_lower.
Theorem witness_qarl_lower : ((0) <= (3)) /\ ((3) <= (3)) /\ ((7) + (3) = (10)) /\ ((7) <= (12)) /\ ((7) <= (7)) /\ ~ ((8) <= (7)).
Proof. repeat split; lia. Qed.
Print Assumptions witness_qarl_lower.
Theorem qarl_upper (v0 v1 : Z) : ((0) <= v1) -> (v1 <= (3)) -> (v0 + v1 = (10)) -> (v0 <= (12)) -> (v0 <= (10)).
Proof. intros. lia. Qed.
Print Assumptions qarl_upper.
Theorem witness_qarl_upper : ((0) <= (0)) /\ ((0) <= (3)) /\ ((10) + (0) = (10)) /\ ((10) <= (12)) /\ ((10) <= (10)) /\ ~ ((10) <= (9)).
Proof. repeat split; lia. Qed.
Print Assumptions witness_qarl_upper.
Module QarlCompletion.
End QarlCompletion.
