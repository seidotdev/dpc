import Std
namespace DPC

-- A projection for one stable business key. g is the current component epoch.
structure S where
  g : Nat
  revision : Nat
  live : Bool
  write : Bool
  read : Bool
  claims : Nat
  sends : Nat
  token : Bool
  settled : Bool

def initial : S := ⟨0,0,true,true,false,0,0,false,false⟩

inductive Step : S → S → Prop where
  | claim (s : S) (epoch : Nat) (h : epoch = s.g)
      (a : s.write = true) (l : s.live = true) (u : s.claims = 0) :
      Step s {s with claims := s.claims + 1, token := true}
  | emit (s : S) (t : s.token = true) :
      Step s {s with sends := s.sends + 1, token := false}
  | receipt (s : S) (proofOfSend : s.sends = 1) (a : s.read = true) :
      Step s {s with settled := true}
  | grant (s : S) (l : s.live = true) : Step s {s with write := true}
  | lookupGrant (s : S) : Step s {s with read := true}
  | revoke (s : S) : Step s {s with write := false}
  | commit (s : S) (epoch rev : Nat) (h : epoch = s.g)
      (r : rev = s.revision) (l : s.live = true) :
      Step s {s with revision := rev + 1}
  | replace (s : S) (compatible : Bool) :
      Step s {s with g := s.g + 1, live := compatible, write := false}
  | crash (s : S) : Step s {s with token := false, live := false}
  | idle (s : S) : Step s s

def Inv (s : S) : Prop :=
  s.claims ≤ 1 ∧ s.sends + (if s.token then 1 else 0) ≤ s.claims ∧
  (s.settled = true → s.sends = 1)

theorem preserve {s t} (i : Inv s) (step : Step s t) : Inv t := by
  cases step with
  | claim _ _ _ _ h =>
      obtain ⟨_,bound,ev⟩ := i
      refine ⟨?_, ?_, ev⟩
      · simp [h]
      · simp
        omega
  | emit token =>
      obtain ⟨one,bound,ev⟩ := i
      simp [token] at bound
      refine ⟨one, ?_, ?_⟩
      · simpa using bound
      · intro settled
        have := ev settled
        omega
  | crash =>
      obtain ⟨one,bound,ev⟩ := i
      refine ⟨one, ?_, ev⟩
      simp
      omega
  | receipt sent _ => exact ⟨i.1, i.2.1, fun _ => sent⟩
  | _ => exact i

-- Arbitrary contexts may step other keys, provided they stutter on this projection.
inductive Run : S → Prop where
  | start : Run initial
  | more {s t} : Run s → Step s t → Run t

theorem safety {s} (r : Run s) : Inv s := by
  induction r with
  | start => simp [Inv, initial]
  | more _ st ih => exact preserve ih st

theorem no_restore {s t} (st : Step s t) :
    s.claims ≤ t.claims ∧ (s.settled = true → t.settled = true) := by
  cases st <;> simp <;> omega

theorem claim_authority {s t} (st : Step s t) (inc : s.claims < t.claims) :
    s.write = true ∧ s.live = true := by
  cases st <;> simp_all

-- Explicit composition by interleaving. A verified adapter must supply this
-- simulation for every component, including its access to shared invariants.
variable {X : Type} {P Q : X → X → Prop}
def Sim (p : X → S) (R : X → X → Prop) :=
  ∀ x y, R x y → Step (p x) (p y)
def Par (P Q : X → X → Prop) := fun x y => P x y ∨ Q x y

theorem compose (p : X → S) (a : Sim p P) (b : Sim p Q) : Sim p (Par P Q) :=
  fun x y h => Or.elim h (a x y) (b x y)

theorem compose_safe (p : X → S) (a : Sim p P) (b : Sim p Q)
    {x y} (i : Inv (p x)) (h : Par P Q x y) : Inv (p y) :=
  preserve i (compose p a b x y h)

-- W ranges over joint future peak occupancies before adding a demand.
def SoundBound (W : Nat → Prop) (b : Nat) := ∀ w, W w → w ≤ b
def Safe (W : Nat → Prop) (d k : Nat) := (∃ w, W w) ∧ ∀ w, W w → w + d ≤ k

theorem admit {W : Nat → Prop} {b d k} (existsWorld : ∃ w, W w) (h : SoundBound W b) (ok : b+d ≤ k) :
    Safe W d k :=
  ⟨existsWorld, fun w hw => Nat.le_trans (Nat.add_le_add_right (h w hw) d) ok⟩

theorem exact_if_attained {W : Nat → Prop} {b d k}
    (h : SoundBound W b) (hit : W b) : Safe W d k ↔ b+d ≤ k :=
  ⟨fun s => s.2 b hit, admit ⟨b,hit⟩ h⟩

-- Same observation, hence a single Boolean answer, for both worlds.
theorem information_limit (permit : Bool) {lo hi d k : Nat}
    (l : lo + d ≤ k) (u : k < hi + d) :
    ¬ ((permit = true → hi + d ≤ k) ∧ (lo + d ≤ k → permit = true)) :=
  fun both => (Nat.not_le.mpr u) (both.1 (both.2 l))

-- A finite lease set is represented by its ownership predicate.
def dispose (r : Nat → Nat → Prop) (owner : Nat) :=
  fun g handle => g ≠ owner ∧ r g handle
theorem restore (r : Nat → Nat → Prop) (g h : Nat) :
    ¬ dispose r g g h ∧ ∀ j, j ≠ g → (dispose r g j h ↔ r j h) := by
  simp [dispose]
  intro j ne
  simp [ne]

theorem continuity {s t} (st : Step s t) :
    s.revision ≤ t.revision ∧
    (s.revision ≠ t.revision → s.g = t.g ∧ t.revision = s.revision + 1) := by
  cases st <;> simp_all

-- A continuously enabled local action has a fair service opportunity.
-- Readiness and capacity conditions must persist until it gets service.
theorem progress {W : Nat → Nat → Prop} {bound : Nat → Nat}
    {ready enabled served : Nat → Prop} {d k n : Nat}
    (consistent : ∀ i, n ≤ i → ∃ w, W i w)
    (b : ∀ i, n ≤ i → SoundBound (W i) (bound i))
    (slack : ∀ i, n ≤ i → bound i + d ≤ k)
    (r : ∀ i, n ≤ i → ready i)
    (sched : ∀ i, ready i → Safe (W i) d k → enabled i)
    (fair : (∀ i, n ≤ i → enabled i) → ∃ j, n ≤ j ∧ served j) :
    ∃ j, n ≤ j ∧ served j :=
  fair fun i h => sched i (r i h) (admit (consistent i h) (b i h) (slack i h))

#print axioms safety
#print axioms compose_safe
#print axioms information_limit
#print axioms progress
#print axioms continuity
#print axioms restore
end DPC
