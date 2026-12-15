(* A two-spin measurement, checked in Rocq 9.1.0.
   The first bit is the CNOT control. All entries are exact integers.
   M is sqrt(2) times the basis-change unitary, hence all pulled-back
   diagonal observables acquire a factor of two.
   Convention: H_spin = J (XX + YY + ZZ), with Pauli matrices. *)
From Stdlib Require Import ZArith.BinInt Bool.Bool.
Open Scope Z_scope.

Inductive Basis := B00 | B01 | B10 | B11.
Definition first (i : Basis) : bool :=
  match i with B10 | B11 => true | _ => false end.
Definition second (i : Basis) : bool :=
  match i with B01 | B11 => true | _ => false end.
Definition sgn (b : bool) : Z := if b then -1 else 1.
Definition delta (a b : bool) : Z := if Bool.eqb a b then 1 else 0.

(* The computational basis gate CNOT maps (a,b) to (a,a XOR b).
   A Hadamard then acts on the first bit. Row o, input column i. *)
Definition M (o i : Basis) : Z :=
  delta (second o) (xorb (first i) (second i)) *
  sgn (andb (first o) (first i)).

Definition pull (score : Basis -> Z) (i j : Basis) : Z :=
  let term := fun o => M o i * score o * M o j in
  term B00 + term B01 + term B10 + term B11.

(* Independent matrix elements of Pauli products.
   A single Y maps |a> to i*(-1)^a |1-a>, so YY has real entries. *)
Definition ident (i j : Basis) :=
  delta (first i) (first j) * delta (second i) (second j).
Definition XX (i j : Basis) :=
  delta (first i) (negb (first j)) * delta (second i) (negb (second j)).
Definition YY (i j : Basis) :=
  - sgn (first j) * sgn (second j) * XX i j.
Definition ZZ (i j : Basis) :=
  sgn (first j) * sgn (second j) * ident i j.

Definition readX (o : Basis) := sgn (first o).
Definition readZ (o : Basis) := sgn (second o).
Definition readY (o : Basis) := - readX o * readZ o.
Definition score (o : Basis) := match o with B11 => -3 | _ => 1 end.

Theorem basis_normalization :
  forall i j, pull (fun _ => 1) i j = 2 * ident i j.
Proof. intros [] []; reflexivity. Qed.
Theorem measure_XX : forall i j, pull readX i j = 2 * XX i j.
Proof. intros [] []; reflexivity. Qed.
Theorem measure_YY : forall i j, pull readY i j = 2 * YY i j.
Proof. intros [] []; reflexivity. Qed.
Theorem measure_ZZ : forall i j, pull readZ i j = 2 * ZZ i j.
Proof. intros [] []; reflexivity. Qed.
Theorem energy_identity :
  forall i j, pull score i j = 2 * (XX i j + YY i j + ZZ i j).
Proof. intros [] []; reflexivity. Qed.

(* Omitting the minus sign in YY fails on a specific matrix entry. *)
Theorem wrong_sign_fails :
  pull (fun o => readX o * readZ o) B00 B11 <> 2 * YY B00 B11.
Proof. discriminate. Qed.

Print Assumptions basis_normalization.
Print Assumptions measure_XX.
Print Assumptions measure_YY.
Print Assumptions measure_ZZ.
Print Assumptions energy_identity.
Print Assumptions wrong_sign_fails.
