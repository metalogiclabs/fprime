-- K includes the receiver's entire identity namespace. T identifies a logical
-- transaction across retransmissions. S is everything recovery can observe.
variable {S K T H : Type}
def Safe (image : H → S → Prop) (seen : H → K → T → Prop)
    (future : S → K → T → Prop) :=
  ∀ h s k old fresh, image h s → seen h k old → future s k fresh → old = fresh

def allowed (image : H → S → Prop) (seen : H → K → T → Prop)
    (s : S) (k : K) (t : T) :=
  ∀ h old, image h s → seen h k old → old = t

theorem weakest (image : H → S → Prop) (seen : H → K → T → Prop)
    (future : S → K → T → Prop) :
    Safe image seen future ↔ ∀ s k t, future s k t → allowed image seen s k t := by
  constructor
  · intro safe s k t f h old r v
    exact safe h s k old t r v f
  · intro sub h s k old t r v f
    exact sub s k t f h old r v

theorem attained (image : H → S → Prop) (seen : H → K → T → Prop) :
    Safe image seen (allowed image seen) :=
  (weakest _ _ _).2 (fun _ _ _ a => a)

theorem ambiguity {image : H → S → Prop} {seen : H → K → T → Prop}
    {a b : H} {s : S} {k : K} {x y : T}
    (ra : image a s) (rb : image b s) (va : seen a k x) (vb : seen b k y)
    (ne : x ≠ y) : ∀ t, ¬ allowed image seen s k t := by
  intro t ok
  exact ne ((ok a x ra va).trans (ok b y rb vb).symm)

-- A durable exclusive upper bound need only cover IDs before first visibility.
theorem watermark {image : H → S → Prop} {seen : H → Nat → T → Prop}
    {future : S → Nat → T → Prop} (bound : S → Nat)
    (covered : ∀ h s k t, image h s → seen h k t → k < bound s)
    (above : ∀ s k t, future s k t → bound s ≤ k) : Safe image seen future := by
  intro h s k old t r v f
  exact False.elim ((Nat.not_lt_of_ge (above s k t f)) (covered h s k old r v))

#print axioms weakest
#print axioms attained
#print axioms ambiguity
#print axioms watermark
