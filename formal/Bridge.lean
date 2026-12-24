import Assembly
import Envelope

open Assembly Envelope
namespace Bridge

-- Exposure in the permanent-reservation fragment ranges up to ledger load.
-- This is an overapproximation of physical occupancy, not a provider model.
def envelope (h : Host) : Worlds Unit := fun x => x () ≤ load h.ledger

theorem jointSafety {p q s u cap} (run : Run cap p s q u) (init : Inv cap s) :
    (∀ k, u.sent k ≤ 1) ∧
    (∀ w, envelope u w → w () ≤ cap) ∧
    u.audit ∧ Extends s u := by
  obtain ⟨⟨_,total,audit,counts⟩,retained⟩ := composition run init
  refine ⟨?_,fun w hw => Nat.le_trans hw total,audit,retained⟩
  intro k
  have bound := (counts k).1
  split at bound <;> omega

theorem change {cap s u} (st : Moves cap s .change u) :
    ∀ obs, After (envelope s) obs = After (envelope u) obs := by
  cases st
  intro obs
  rfl

-- A report must still be interpretable when previously possible.
-- 'Tests' transfers constraints, not claims that an observation can occur.
variable {ι : Type}
def Usable (old new : Worlds ι) (obs : Worlds ι) :=
  ((∃ x, After old obs x) → ∃ x, After new obs x) ∧
  Preserves (After old obs) (After new obs)

theorem family {old new : Worlds ι} {reports : Worlds ι → Prop} :
    (∀ e, reports e → Usable old new e) ↔
    (∀ e, reports e →
      ((∃ x, After old e x) → ∃ x, After new e x) ∧
      Covers (After old e) (After new e)) := by
  simp only [Usable, Envelope.exact]

theorem arbitrary {old new : Worlds ι} :
    (∀ e, Usable old new e) ↔ old = new := by
  constructor
  · intro h
    have sub := all_filters.mp (fun e => Envelope.exact.mp (h e).2)
    funext x
    apply propext
    refine ⟨?_,sub x⟩
    intro hx
    obtain ⟨y,hy,eq⟩ := (h (fun z => z = x)).1 ⟨x,hx,rfl⟩
    exact eq ▸ hy
  · intro he
    subst new
    exact fun _ => ⟨id,fun _ _ h => h⟩

#print axioms jointSafety
#print axioms change
#print axioms arbitrary
end Bridge
