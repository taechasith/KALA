/- Finite diagonal counterpart: a finite list has a successor index modulo its size. -/
def counterpart (n i : Nat) : Nat := (i + 1) % n

theorem counterpart_lt {n i : Nat} (hn : 0 < n) : counterpart n i < n :=
  Nat.mod_lt _ hn

theorem counterpart_is_finite {n i : Nat} : n = 0 ∨ counterpart n i < n :=
  match Nat.eq_zero_or_pos n with
  | Or.inl h => Or.inl h
  | Or.inr h => Or.inr (counterpart_lt h)
