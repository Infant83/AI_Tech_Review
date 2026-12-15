(* Three data qubits a,b,c and a clean work qubit w. The data bits
   are never changed. The output is (minus sign?, final w).
   This is an exact basis-action model, not a hardware noise model.
   Tested with Rocq 9.1.0 (WebAssembly, coq-lsp 0.2.4). *)
From Stdlib Require Import ZArith.BinInt Bool.Bool.
Open Scope Z_scope.

Definition Result := (bool * bool)%type.
Definition Oracle := bool -> bool -> bool -> Result.

(* Independent specification. Only |101> receives a minus sign. *)
Definition target (a b c : bool) : bool :=
  match a, b, c with true, false, true => true | _, _, _ => false end.
Definition correct (f : Oracle) : Prop :=
  forall a b c, f a b c = (target a b c, false).

(* Compute a Boolean predicate into w, apply CZ(w,c), optionally undo.
   With a negative control on b, the predicate is a AND (NOT b). *)
Definition block (p c undo : bool) : Result :=
  let w := xorb false p in
  (andb w c, if undo then xorb w p else w).

(* A reusable fact, independent of the size and type of the data. *)
Theorem clean_for_any_predicate (A : Type) (p : A -> bool) :
  forall (x : A) (c : bool), block (p x) c true = (andb (p x) c, false).
Proof. intros x c. unfold block. destruct (p x); reflexivity. Qed.

Definition clean : Oracle := fun a b c => block (andb a (negb b)) c true.
Definition dirty : Oracle := fun a b c => block (andb a (negb b)) c false.
Definition wrong : Oracle := fun a b c => block (andb a b) c true.

Theorem clean_correct : correct clean.
Proof. intros [] [] []; reflexivity. Qed.

(* Checking only the phase would accept the dirty implementation. *)
Theorem dirty_passes_phase_only :
  forall a b c, fst (dirty a b c) = target a b c.
Proof. intros [] [] []; reflexivity. Qed.

Theorem dirty_fails : ~ correct dirty.
Proof. intro h. specialize (h true false false). discriminate. Qed.
Theorem wrong_fails : ~ correct wrong.
Proof. intro h. specialize (h true false true). discriminate. Qed.

(* Equal input amplitudes, normalized by 1/sqrt(8). Within each branch
   w, amp gives the numerator over sqrt(8). A Grover diffusion acting
   on the data alone gives (sum - 4*amp)/(4*sqrt(8)). The probability
   numerator below therefore has denominator 128. *)
Definition amp (w : bool) (r : Result) : Z :=
  if Bool.eqb (snd r) w then (if fst r then -1 else 1) else 0.
Definition sum8 (g : bool -> bool -> bool -> Z) : Z :=
  g false false false + g false false true +
  g false true false  + g false true true  +
  g true  false false + g true  false true +
  g true  true false  + g true  true true.
Definition sq (z : Z) := z * z.
Definition branch (f : Oracle) (w : bool) : Z :=
  sum8 (fun a b c => amp w (f a b c)) - 4 * amp w (f true false true).
Definition prob128 (f : Oracle) := sq (branch f false) + sq (branch f true).

Theorem uniform_data_before_diffusion (f : Oracle) :
  forall a b c, sq (amp false (f a b c)) + sq (amp true (f a b c)) = 1.
Proof. intros a b c. destruct (f a b c) as [[] []]; reflexivity. Qed.

Theorem after_one_diffusion :
  prob128 clean = 100 /\ prob128 dirty = 52 /\ prob128 wrong = 4.
Proof. repeat split; reflexivity. Qed.

Print Assumptions clean_for_any_predicate.
Print Assumptions clean_correct.
Print Assumptions dirty_passes_phase_only.
Print Assumptions dirty_fails.
Print Assumptions wrong_fails.
Print Assumptions uniform_data_before_diffusion.
Print Assumptions after_one_diffusion.
