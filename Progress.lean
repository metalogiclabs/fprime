import Minimum
import Visibility
namespace Sender
-- An exposure is the first packet of a transaction. Bound all packets by
-- their reservation, including delayed packets in a queue.
abbrev cap : Nat := 4294967295
abbrev Past := Nat × List Nat
def image (p : Past) (r : Nat) := Reach cap p.1 p.2 ∧ p.1 ≤ r ∧ r ≤ cap
def seen (p : Past) (k _owner : Nat) := k ∈ p.2
-- A suffix may include unused reservations, reboots and queued packets.
inductive Suffix (r : Nat) : Nat → List Nat → Prop
| boot : Suffix r r []
| reserve {h q} : Suffix r h q → h < cap → Suffix r (h+1) ((h+1)::q)
| drop {h q q'} : Suffix r h q → (∀ k ∈ q', k ∈ q) → Suffix r h q'
| restart {h q} : Suffix r h q → Suffix r h []

-- Any queued reservation may become visible, in any order.
def future (r k _owner : Nat) := ∃ h q, Suffix r h q ∧ k ∈ q

theorem invariant {r h q} (s : Suffix r h q) :
    r ≤ h ∧ ∀ k ∈ q, r < k ∧ k ≤ h := by
  induction s with
  | boot => simp
  | restart _ ih => exact ⟨ih.1, by simp⟩
  | drop _ sub ih => exact ⟨ih.1, fun k mem => ih.2 k (sub k mem)⟩
  | reserve _ _ ih =>
    refine ⟨by omega, ?_⟩
    intro k mem
    rcases List.mem_cons.mp mem with e|old
    · omega
    · have := ih.2 k old
      omega

theorem separation : Safe image seen future := by
  apply watermark (fun r => r+1)
  · intro p r k t h v
    have b := ((safe h.1).2.2 k v).2
    exact Nat.lt_succ_of_le (Nat.le_trans b h.2.1)
  · rintro r k t ⟨h,xs,s,m⟩
    exact ((invariant s).2 k m).1

theorem meets : ∀ r k t, future r k t → allowed image seen r k t :=
  (weakest _ _ _).mp separation

theorem torn {a mask : BitVec 32} {xs : List Nat}
    (ok : Reach cap a.toNat xs) (lt : a ≠ 0xffffffff) :
    image (a.toNat,xs) (decode32 32 (mix (gray32 a) (gray32 (a+1)) mask)).toNat := by
  refine ⟨ok, ?_⟩
  change a.toNat ≤ _ ∧ _
  have b : a.toNat < 4294967295 := by
    have e : a.toNat ≠ 4294967295 := fun h => lt (BitVec.eq_of_toNat_eq h)
    have u := a.isLt
    omega
  rcases recoveredEndpoint a mask lt with h|h <;> rw [h] <;> simp [cap,BitVec.toNat_add] <;> omega

-- Fault-free opportunity = scheduled, free slot, successful durable I/O,
-- valid input and downstream service. False models waiting without a commit.
def serve (h : Nat) : List Bool → Option Nat
| [] => none
| b::bs => if b then readNext (save cap h) else serve h bs

theorem progress (h : Nat) (slots : List Bool) (room : h < cap)
    (fair : true ∈ slots) : serve h slots = some (h+1) := by
  induction slots with
  | nil => simp at fair
  | cons b bs ih =>
    cases b
    · exact ih (by simpa using fair)
    · simp [serve,readNext,save,Nat.min_eq_left (Nat.le_of_lt room),room]

#print axioms meets
#print axioms torn
#print axioms progress

theorem afterCut {a mask : BitVec 32} {xs : List Nat}
    (ok : Reach cap a.toNat xs) (lt : a ≠ 0xffffffff) (k t old : Nat)
    (prev : k ∈ xs)
    (next : future (decode32 32 (mix (gray32 a) (gray32 (a+1)) mask)).toNat k t) :
    old = t :=
  meets _ k t next (a.toNat,xs) old (torn ok lt) prev

theorem enqueueProgress {r h q} (s : Suffix r h q)
    (slots : List Bool) (room : h < cap) (fair : true ∈ slots) :
    ∃ k, serve h slots = some k ∧ Suffix r k (k::q) ∧
      ∀ owner, allowed image seen r k owner := by
  have step := Suffix.reserve s room
  exact ⟨h+1, progress h slots room fair, step,
    fun owner => meets r _ owner ⟨_,_,step,by simp⟩⟩

#print axioms afterCut
#print axioms enqueueProgress
end Sender

def foldReader : Nat → BitVec 32 → BitVec 32 → BitVec 32
| 0, acc, _ => acc
| n+1, acc, g => if g = 0 then acc else foldReader n (acc ^^^ g) (g >>> 1)

theorem fold_eq (n : Nat) (acc g : BitVec 32) :
    foldReader n acc g = acc ^^^ decode32 n g := by
  induction n generalizing acc g with
  | zero => simp [foldReader,decode32]; bv_decide
  | succ n ih =>
    rw [foldReader,decode32]
    split
    · subst g
      have z := ih 0 0
      have zero : foldReader n 0 0 = 0 := by cases n <;> simp [foldReader]
      rw [zero] at z
      simp at z
      simp [← z]; bv_decide
    · rw [ih]
      bv_decide

theorem nativeRead (a : BitVec 32) : foldReader 32 0 (gray32 a) = a := by
  rw [fold_eq, gray32, roundtrip32]
  bv_decide
#print axioms nativeRead
