From Stdlib Require Import Lia ZArith.BinInt.
Open Scope Z_scope.
Theorem qarl_false : ((8) <= (7)).
Proof. intros. lia. Qed.
