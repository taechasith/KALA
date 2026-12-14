import Mathlib.Data.Finset.Basic

/- A finite, machine-checkable core of the archive constraint definition. -/
def Violations (n k : Nat) : Prop := n ≤ k

theorem violations_mono {n k₁ k₂ : Nat} (h : Violations n k₁) (hk : k₁ ≤ k₂) : Violations n k₂ := by
  exact le_trans h hk

theorem zero_budget_only_zero {n : Nat} (h : Violations n 0) : n = 0 := by
  exact Nat.eq_zero_of_le_zero h
