import Std
namespace Assembly

-- One installation, shared by arbitrarily many proposers. A ticket is an
-- immutable input to the transition, including on delayed error returns.
structure Ticket where
  owner : Nat
  generation : Nat
  revision : Nat

inductive Result where | next | failed | refused
inductive Action where
  | claim (t : Ticket) (key units : Nat)
  | answer (t : Ticket) (r : Result)
  | change | crash | recover | grant | revoke | lookup
  | emit (k : Nat) | discard (k : Nat) | settle (k : Nat)

structure Host where
  generation : Nat
  revision : Nat
  up : Bool
  write : Bool
  ledger : List (Nat × Nat)
  token : Nat → Nat
  sent : Nat → Nat
  read : Bool
  done : Nat → Prop
  -- Ghost history predicate. Records actual pre-state facts at each commit.
  audit : Prop

def load (l : List (Nat × Nat)) : Nat := (l.map Prod.snd).sum
def Ready (s : Host) (t : Ticket) : Prop :=
  s.up = true ∧ t.generation = s.generation ∧ t.revision = s.revision

-- Permanent reservations. This fragment never collects completed entries.
inductive Moves (cap : Nat) : Host → Action → Host → Prop where
  | claim (s t k d) (current : Ready s t) (allowed : s.write = true)
      (fresh : k ∉ s.ledger.map Prod.fst) (space : d + load s.ledger ≤ cap) :
      Moves cap s (.claim t k d) {s with ledger := (k,d)::s.ledger, token := fun j => if j = k then 1 else s.token j, audit := s.audit ∧ t.generation = s.generation ∧ t.revision = s.revision ∧ s.write = true}
  | answer (s t r) (current : Ready s t) :
      Moves cap s (.answer t r) {s with revision := s.revision+1, audit := s.audit ∧ t.generation = s.generation ∧ t.revision = s.revision}
  | emit (s k) (held : s.token k = 1) :
      Moves cap s (.emit k) {s with token := fun j => if j = k then 0 else s.token j, sent := fun j => if j = k then s.sent j + 1 else s.sent j}
  | discard (s k) : Moves cap s (.discard k)
      {s with token := fun j => if j = k then 0 else s.token j}
  | lookup (s) : Moves cap s .lookup {s with read := true}
  | settle (s k) (proofOfSend : s.sent k = 1) (read : s.read = true) (live : s.up = true) :
      Moves cap s (.settle k) {s with done := fun j => j = k ∨ s.done j, audit := s.audit ∧ s.read = true}
  | change (s) : Moves cap s .change {s with generation := s.generation+1, write := false}
  | crash (s) : Moves cap s .crash {s with up := false, write := false, token := fun _ => 0}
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
  (s.ledger.map Prod.fst).Nodup ∧ load s.ledger ≤ cap ∧ s.audit ∧
  ∀ j, s.sent j + s.token j ≤ (if j ∈ s.ledger.map Prod.fst then 1 else 0) ∧
       (s.done j → s.sent j = 1)

def initial : Host := ⟨0,0,true,false,[],fun _ => 0,fun _ => 0,false,fun _ => False,True⟩

theorem base (cap : Nat) : Inv cap initial := by
  simp [Inv, initial, load]

theorem preserve (i : Inv cap s) (step : Moves cap s a u) : Inv cap u := by
  obtain ⟨unique, total, audit, key⟩ := i
  cases step with
  | claim t k d ok auth fresh space =>
      refine ⟨List.nodup_cons.mpr ⟨fresh, unique⟩, ?_, ⟨audit,ok.2.1,ok.2.2,auth⟩, ?_⟩
      · simpa [load] using space
      · intro j
        obtain ⟨bound, done⟩ := key j
        refine ⟨?_, done⟩
        by_cases eq : j = k
        · subst j
          simp [fresh] at bound
          simp [bound.1]
        · simp only [List.map_cons, if_neg eq]
          by_cases m : j ∈ s.ledger.map Prod.fst
          · have hj : j ∈ k :: s.ledger.map Prod.fst := List.mem_cons_of_mem _ m
            rw [if_pos hj]
            rwa [if_pos m] at bound
          · rw [if_neg m] at bound
            exact Nat.le_trans bound (Nat.zero_le _)
  | answer _ _ ok => exact ⟨unique,total,⟨audit,ok.2⟩,key⟩
  | settle k proof read _ =>
      refine ⟨unique,total,⟨audit,read⟩,fun j => ⟨(key j).1,?_⟩⟩
      rintro (rfl | past)
      · exact proof
      · exact (key j).2 past
  | emit k held =>
      refine ⟨unique,total,audit,?_⟩
      intro j
      by_cases eq : j = k
      · subst j
        obtain ⟨bound, done⟩ := key k
        simp only [if_true, Nat.add_zero]
        rw [held] at bound
        refine ⟨bound, ?_⟩
        intro past
        have := done past
        split at bound <;> omega
      · simpa [eq] using key j
  | discard k =>
      refine ⟨unique,total,audit,fun j => ⟨?_, (key j).2⟩⟩
      have := (key j).1
      simp only
      split <;> omega
  | crash =>
      refine ⟨unique,total,audit,fun j => ⟨?_, (key j).2⟩⟩
      simpa using Nat.le_trans (Nat.le_add_right _ _) (key j).1
  | _ => exact ⟨unique,total,audit,key⟩

inductive Tree where
  | leaf (owner : Nat) (offer : Host → Action → Prop)
  | par (left right : Tree)

def Proposes (owner : Nat) : Action → Prop
  | .claim t _ _ | .answer t _ => t.owner = owner
  | _ => False

def Administrative : Action → Prop
  | .claim .. | .answer .. | .change => False
  | _ => True

inductive Run (cap : Nat) : Tree → Host → Tree → Host → Prop where
  | empty (p s) : Run cap p s p s
  | leaf (id f s a u) : Proposes id a → f s a → Moves cap s a u →
      Run cap (.leaf id f) s (.leaf id f) u
  | host (p s a u) : Administrative a → Moves cap s a u → Run cap p s p u
  | left (p p' q s u) : Run cap p s p' u → Run cap (.par p q) s (.par p' q) u
  | right (p q q' s u) : Run cap q s q' u → Run cap (.par p q) s (.par p q') u
  | seq (p q r s v u) : Run cap p s q v → Run cap q v r u → Run cap p s r u
  | swap (p q s u) : Moves cap s .change u → Run cap p s q u

def Extends (s u : Host) := ∀ e ∈ s.ledger, e ∈ u.ledger

theorem retained (step : Moves cap s a u) : Extends s u := by
  cases step <;> simp [Extends] <;> intros <;> exact Or.inr (by assumption)

theorem composition {p q} (run : Run cap p s q u) :
    Inv cap s → Inv cap u ∧ Extends s u := by
  induction run with
  | empty => exact fun i => ⟨i, fun _ h => h⟩
  | leaf _ _ _ _ _ _ _ step | host _ _ _ _ _ step | swap _ _ _ _ step =>
    exact fun i => ⟨preserve i step,retained step⟩
  | left _ _ _ _ _ _ ih | right _ _ _ _ _ _ ih => exact ih
  | seq _ _ _ _ _ _ _ _ l r =>
    intro i
    obtain ⟨iv, lv⟩ := l i
    obtain ⟨iu, rv⟩ := r iv
    exact ⟨iu, fun e h => rv e (lv e h)⟩

theorem same_epoch {p q} (run : Run cap p s q u) :
    s.generation ≤ u.generation ∧ (s.generation = u.generation → p = q) := by
  induction run with
  | empty => exact ⟨Nat.le_refl _, fun _ => rfl⟩
  | leaf _ _ _ _ _ _ _ st | host _ _ _ _ _ st => cases st <;> simp
  | swap _ _ _ _ st => cases st <;> simp
  | left _ _ _ _ _ _ ih | right _ _ _ _ _ _ ih =>
    exact ⟨ih.1, fun h => by rw [ih.2 h]⟩
  | seq _ _ _ _ _ _ _ _ l r =>
    refine ⟨Nat.le_trans l.1 r.1, ?_⟩
    intro eq
    have := l.1
    have := r.1
    exact Eq.trans (l.2 (by omega)) (r.2 (by omega))

#print axioms composition
#print axioms stale_answer
#print axioms current_claim
#print axioms same_epoch
end Assembly
