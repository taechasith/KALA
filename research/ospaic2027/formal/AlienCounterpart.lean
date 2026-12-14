import Mathlib.Data.Finset.Basic

/- Finite diagonal counterpart: a finite list has a successor index modulo its size. -/
def counterpart (n i : Nat) : Nat := if n = 0 then 0 else (i + 1) % n

theorem counterpart_lt {n i : Nat} (hn : 0 < n) : counterpart n i < n := by
  simp [counterpart, Nat.ne_of_gt hn]
  exact Nat.mod_lt _ hn

theorem counterpart_is_finite {n i : Nat} : n = 0 ∨ counterpart n i < n := by
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · simp [counterpart]
  · exact Or.inr (counterpart_lt hn)
