import Std
namespace Assembly

-- One installation, shared by arbitrarily many proposers. A ticket is an
-- immutable input to the transition, including on delayed error returns.
structure Ticket where
  generation : Nat
  revision : Nat

inductive Result where | next | failed | refused
inductive Action where
  | claim (t : Ticket) (key units : Nat)
  | answer (t : Ticket) (r : Result)
  | change | crash | recover | grant | revoke

structure Host where
  generation : Nat
  revision : Nat
  up : Bool
  write : Bool
  ledger : List (Nat × Nat)

def load (l : List (Nat × Nat)) : Nat := (l.map Prod.snd).sum
def Ready (s : Host) (t : Ticket) : Prop :=
  s.up = true ∧ t.generation = s.generation ∧ t.revision = s.revision

-- Permanent reservations. This fragment never collects completed entries.
inductive Moves (cap : Nat) : Host → Action → Host → Prop where
  | claim (s t k d) (current : Ready s t) (allowed : s.write = true)
      (fresh : k ∉ s.ledger.map Prod.fst) (space : d + load s.ledger ≤ cap) :
      Moves cap s (.claim t k d) {s with ledger := (k,d)::s.ledger}
  | answer (s t r) (current : Ready s t) :
      Moves cap s (.answer t r) {s with revision := s.revision+1}
  | change (s) : Moves cap s .change {s with generation := s.generation+1, write := false}
  | crash (s) : Moves cap s .crash {s with up := false, write := false}
  | recover (s) (down : s.up = false) :
      Moves cap s .recover {s with up := true, generation := s.generation+1, write := false}
  | grant (s) (live : s.up = true) : Moves cap s .grant {s with write := true}
  | revoke (s) : Moves cap s .revoke {s with write := false}

variable {cap : Nat} {s u : Host} {t : Ticket} {a : Action}
theorem stale_answer (r : Result) (bad : t.generation ≠ s.generation ∨ t.revision ≠ s.revision) :
    ¬ Moves cap s (.answer t r) u := by
  intro h
  cases h with
  | answer _ _ ok => exact bad.elim (fun n => n ok.2.1) (fun n => n ok.2.2)

theorem current_claim {k d} (step : Moves cap s (.claim t k d) u) :
    t.generation = s.generation ∧ s.write = true := by
  cases step with
  | claim _ _ _ ok auth _ _ => exact ⟨ok.2.1, auth⟩

def Inv (cap : Nat) (s : Host) :=
  (s.ledger.map Prod.fst).Nodup ∧ load s.ledger ≤ cap

theorem preserve (i : Inv cap s) (step : Moves cap s a u) : Inv cap u := by
  cases step with
  | claim _ _ _ _ _ fresh space =>
      refine ⟨List.nodup_cons.mpr ⟨fresh, i.1⟩, ?_⟩
      simpa [load] using space
  | _ => exact i

-- A node's private behavior can restrict the proposals it submits.
inductive Tree where
  | leaf (offer : Host → Action → Prop)
  | par (left right : Tree)

inductive Run (cap : Nat) : Tree → Host → Host → Prop where
  | empty (p s) : Run cap p s s
  | leaf (f s a u) : f s a → Moves cap s a u → Run cap (.leaf f) s u
  | left (p q s u) : Run cap p s u → Run cap (.par p q) s u
  | right (p q s u) : Run cap q s u → Run cap (.par p q) s u
  | seq (p s v u) : Run cap p s v → Run cap p v u → Run cap p s u
  | swap (p q s v u) : Moves cap s .change v → Run cap q v u → Run cap p s u

def Extends (s u : Host) := ∀ e ∈ s.ledger, e ∈ u.ledger

theorem retained (step : Moves cap s a u) : Extends s u := by
  cases step <;> simp [Extends] <;> intros <;> exact Or.inr (by assumption)

theorem composition {p} (run : Run cap p s u) :
    Inv cap s → Inv cap u ∧ Extends s u := by
  induction run with
  | empty => exact fun i => ⟨i, fun _ h => h⟩
  | leaf _ _ _ _ _ step => exact fun i => ⟨preserve i step, retained step⟩
  | left _ _ _ _ _ ih | right _ _ _ _ _ ih => exact ih
  | seq _ _ _ _ _ _ l r =>
    intro i
    obtain ⟨iv, lv⟩ := l i
    obtain ⟨iu, rv⟩ := r iv
    exact ⟨iu, fun e h => rv e (lv e h)⟩
  | swap _ _ _ _ _ step _ ih =>
    intro i
    obtain ⟨iu, ext⟩ := ih (preserve i step)
    exact ⟨iu, fun e h => ext e (retained step e h)⟩

#print axioms composition
#print axioms stale_answer
#print axioms current_claim
end Assembly
