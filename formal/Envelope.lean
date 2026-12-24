import Std

namespace Envelope

-- Observable exposure vectors ordered coordinatewise.
variable {ι : Type}
abbrev Vec (ι : Type) := ι → Nat
abbrev Worlds (ι : Type) := Vec ι → Prop
def Below (v w : Vec ι) := ∀ i, v i ≤ w i
def Lower (p : Worlds ι) := ∀ v w, Below v w → p w → p v
def Covers (old new : Worlds ι) := ∀ v, new v → ∃ w, old w ∧ Below v w
def Preserves (old new : Worlds ι) :=
  ∀ p, Lower p → (∀ w, old w → p w) → ∀ v, new v → p v

-- The separating context is the complement of the upward cone of a witness.
theorem exact {old new : Worlds ι} : Preserves old new ↔ Covers old new := by
  constructor
  · intro h v hv
    apply Classical.byContradiction
    intro missing
    have excludes : ∀ w, old w → ¬ Below v w :=
      fun w hw le => missing ⟨w,hw,le⟩
    have lower : Lower (fun x => ¬ Below v x) :=
      fun x y xy ny vx => ny (fun i => Nat.le_trans (vx i) (xy i))
    exact h _ lower excludes v hv (fun _ => Nat.le_refl _)
  · intro cover p lower safe v hv
    obtain ⟨w,hw,le⟩ := cover v hv
    exact lower v w le (safe w hw)

def Joint (a b : Worlds ι) : Worlds ι :=
  fun v => ∃ x y, a x ∧ b y ∧ v = fun i => x i + y i

theorem parallel {a b c d : Worlds ι} (l : Covers a b) (r : Covers c d) :
    Covers (Joint a c) (Joint b d) := by
  rintro _ ⟨x,y,hx,hy,rfl⟩
  obtain ⟨u,hu,xu⟩ := l x hx
  obtain ⟨v,hv,yv⟩ := r y hy
  exact ⟨_, ⟨u,v,hu,hv,rfl⟩, fun i => Nat.add_le_add (xu i) (yv i)⟩

-- Observed evidence filters the worlds. A witness may vanish after filtering.
def After (s e : Worlds ι) : Worlds ι := fun x => s x ∧ e x
theorem all_filters {a b : Worlds ι} :
    (∀ e, Covers (After a e) (After b e)) ↔ (∀ x, b x → a x) := by
  constructor
  · intro h x hx
    obtain ⟨y, ⟨hy,eq⟩, _⟩ := h (fun z => z = x) x ⟨hx,rfl⟩
    exact eq ▸ hy
  · intro h e x hx
    exact ⟨x, ⟨h x hx.1,hx.2⟩, fun _ => Nat.le_refl _⟩

#print axioms exact
#print axioms parallel
#print axioms all_filters
end Envelope
