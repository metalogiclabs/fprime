import Std.Tactic.BVDecide
-- Observations after each committed allocation followed by a reboot.
-- none = exhausted. IDs may be selected in ANY order.
def Contract (n : Nat) (obs : Nat → Option Nat) : Prop :=
  (∀ i, obs i = none ↔ n ≤ i) ∧
  (∀ i j, i < n → j < n → obs i = obs j → i = j)

theorem necessary {S : Type} {n : Nat} (saved : Nat → S)
    (recover : S → Option Nat) (ok : Contract n (fun i => recover (saved i))) :
    ∀ i j : Fin (n+1), saved i.val = saved j.val → i = j := by
  intro i j eq
  apply Fin.ext
  have e := congrArg recover eq
  have hi := ok.1 i.val
  have hj := ok.1 j.val
  dsimp at hi hj
  rw [e] at hi
  have both := hi.symm.trans hj
  by_cases a : i.val < n
  · exact ok.2 _ _ a (by omega) e
  · omega

def save (n i : Nat) : Fin (n+1) := ⟨min i n, by omega⟩
def readNext {n : Nat} (s : Fin (n+1)) : Option Nat :=
  if s.val < n then some (s.val + 1) else none
def advance {n : Nat} (s : Fin (n+1)) := save n (s.val+1)

theorem step (n i : Nat) : advance (save n i) = save n (i+1) := by
  apply Fin.ext
  simp only [advance, save]
  omega

theorem sufficient (n : Nat) : Contract n (fun i => readNext (save n i)) := by
  constructor
  · intro i
    simp [readNext, save] <;> omega
  · intro i j hi hj
    simp [readNext, save, Nat.min_eq_left (Nat.le_of_lt hi), Nat.min_eq_left (Nat.le_of_lt hj), hi, hj]

#print axioms necessary
#print axioms step
#print axioms sufficient

-- Arbitrary reboot and commit-before-publication histories.
inductive Reach (N : Nat) : Nat → List Nat → Prop
| init : Reach N 0 []
| skip {h xs} : Reach N h xs → h < N → Reach N (h+1) xs
| send {h xs} : Reach N h xs → h < N → Reach N (h+1) ((h+1)::xs)
| restart {h xs} : Reach N h xs → Reach N h xs

theorem safe {N h xs} (r : Reach N h xs) :
    h ≤ N ∧ xs.Nodup ∧ ∀ i ∈ xs, 0 < i ∧ i ≤ h := by
  induction r with
  | init => simp
  | restart _ ih => exact ih
  | @skip h xs _ lt ih =>
    exact ⟨by omega, ih.2.1, fun i mem => by have := ih.2.2 i mem; omega⟩
  | @send h xs _ lt ih =>
    have absent : h+1 ∉ xs := fun mem => by have := ih.2.2 _ mem; omega
    refine ⟨by omega, List.nodup_cons.mpr ⟨absent, ih.2.1⟩, ?_⟩
    intro i mem
    rcases List.mem_cons.mp mem with eq | old
    · omega
    · have := ih.2.2 i old
      omega

-- A change of one bit in the encoded watermark and its complement.
theorem grayAdjacent (a : BitVec 32) (h : a ≠ 0xffffffff) :
    let b := a + 1
    let d := (a ^^^ (a >>> 1)) ^^^ (b ^^^ (b >>> 1))
    d ≠ 0 ∧ (d &&& (d - 1)) = 0 := by
  dsimp only
  bv_decide

#print axioms safe
#print axioms grayAdjacent

-- Eliminate one possible stored code and one history at a time.
theorem countCodes (m k : Nat) (f : Nat → Nat)
    (bound : ∀ i, i < m → f i < k)
    (sep : ∀ i j, i < m → j < m → f i = f j → i = j) : m ≤ k := by
  induction m generalizing k f with
  | zero => omega
  | succ m ih =>
    cases k with
    | zero => have := bound m (by omega); omega
    | succ k =>
      let g := fun i => if f i = k then f m else f i
      have small : ∀ i, i < m → g i < k := by
        intro i hi
        have h := bound i (by omega)
        have h' := bound m (by omega)
        have ne : f i ≠ f m := fun e => by
          have := sep i m (by omega) (by omega) e
          omega
        dsimp only [g]
        split <;> omega
      have inj : ∀ i j, i < m → j < m → g i = g j → i = j := by
        intro i j hi hj e
        have ni : f i ≠ f m := fun a => by
          have := sep i m (by omega) (by omega) a
          omega
        have nj : f j ≠ f m := fun a => by
          have := sep j m (by omega) (by omega) a
          omega
        apply sep i j (by omega) (by omega)
        dsimp only [g] at e
        split at e <;> split at e <;> omega
      exact Nat.succ_le_succ (ih k g small inj)

theorem minimumCodes {n k : Nat} (saved : Nat → Fin k)
    (recover : Fin k → Option Nat) (ok : Contract n (fun i => recover (saved i))) : n+1 ≤ k := by
  apply countCodes _ _ (fun i => (saved i).val) (fun i _ => (saved i).isLt)
  intro i j hi hj eq
  exact congrArg Fin.val (necessary saved recover ok ⟨i,hi⟩ ⟨j,hj⟩ (Fin.ext eq))

theorem width32 {bits : Nat} (saved : Nat → Fin (2^bits))
    (recover : Fin (2^bits) → Option Nat)
    (ok : Contract (2^32-1) (fun i => recover (saved i))) : 32 ≤ bits := by
  have enough := minimumCodes saved recover ok
  by_cases lt : bits < 32
  · have bound : 2^bits ≤ (2:Nat)^31 := Nat.pow_le_pow_right (by decide) (by omega)
    omega
  omega

#print axioms minimumCodes
#print axioms width32

theorem lostReply : Reach 7 0 [] ∧ Reach 7 1 [] ∧
    readNext (save 7 0) ≠ readNext (save 7 1) := by
  exact ⟨.init, .skip .init (by decide), by decide⟩

-- Directly mirror the bounded xor-fold in the U32 reader.
def decode32 : Nat → BitVec 32 → BitVec 32
  | 0, _ => 0
  | k+1, g => g ^^^ decode32 k (g >>> 1)

theorem roundtrip32 (x : BitVec 32) :
    decode32 32 (x ^^^ (x >>> 1)) = x := by
  simp only [decode32]
  bv_decide

#print axioms lostReply
#print axioms roundtrip32

def gray32 (x : BitVec 32) := x ^^^ (x >>> 1)
def mix (a b mask : BitVec 32) := (a &&& mask) ||| (b &&& (~~~mask))

-- Each bit of the Gray word may independently come from either endpoint.
-- A complement is useful for detecting damage but is not needed for this result.
theorem recoveredEndpoint (a lo : BitVec 32) (h : a ≠ 0xffffffff) :
    let r := decode32 32 (mix (gray32 a) (gray32 (a+1)) lo)
    r = a ∨ r = a+1 := by
  have e : mix (gray32 a) (gray32 (a+1)) lo = gray32 a ∨
      mix (gray32 a) (gray32 (a+1)) lo = gray32 (a+1) := by
    unfold gray32 mix
    bv_decide
  dsimp only
  rcases e with left | right
  · exact Or.inl ((congrArg (decode32 32) left).trans (roundtrip32 a))
  · exact Or.inr ((congrArg (decode32 32) right).trans (roundtrip32 (a+1)))

#print axioms recoveredEndpoint
