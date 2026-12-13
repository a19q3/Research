import Std

namespace PriceOfExpressiveness.CertificateBounds

private theorem length_le_of_nodup_subset [DecidableEq A]
    (xs ys : List A) (distinct : xs.Nodup) (contained : ∀ x ∈ xs, x ∈ ys) :
    xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x tail ih =>
    have split := List.nodup_cons.mp distinct
    have present : x ∈ ys := contained x (by simp)
    have shortened : ∀ y ∈ tail, y ∈ ys.erase x := by
      intro y member
      have ne : y ≠ x := by
        intro eq
        subst y
        exact split.1 member
      exact (List.mem_erase_of_ne ne).mpr (contained y (by simp [member]))
    have bound := ih (ys.erase x) split.2 shortened
    rw [List.length_erase_of_mem present] at bound
    have pos : 0 < ys.length := List.length_pos_of_mem present
    simp only [List.length_cons]
    omega

private theorem flatMap_card_le (events : List A) (decode : A → List B)
    (limit : Nat) (bounded : ∀ a ∈ events, (decode a).length ≤ limit) :
    (events.flatMap decode).length ≤ events.length * limit := by
  induction events with
  | nil => simp
  | cons a tail ih =>
    have head := bounded a (by simp)
    have rest := ih (fun a ha => bounded a (by simp [ha]))
    simp only [List.flatMap_cons, List.length_append, List.length_cons, Nat.add_mul]
    omega

/-- Counting a cover by finite fibres, including repeated targets in the cover. -/
theorem finite_cover_bound [DecidableEq Scope]
    (targets : List Scope) (events : List Event) (decode : Event → List Scope)
    (distinct : targets.Nodup) (b : Nat)
    (bounded : ∀ e ∈ events, (decode e).length ≤ b)
    (complete : ∀ s ∈ targets, ∃ e ∈ events, s ∈ decode e) :
    targets.length ≤ events.length * b := by
  apply Nat.le_trans (length_le_of_nodup_subset targets (events.flatMap decode) distinct ?_)
    (flatMap_card_le events decode b bounded)
  intro s member
  exact List.mem_flatMap.mpr (complete s member)

def words (alphabet : List A) : Nat → List (List A)
  | 0 => [[]]
  | u + 1 => alphabet.flatMap (fun a => (words alphabet u).map (List.cons a))

theorem words_length (alphabet : List A) (u : Nat) :
    (words alphabet u).length = alphabet.length ^ u := by
  induction u with
  | zero => simp [words]
  | succ u ih =>
    have aux (heads : List A) :
        (heads.flatMap (fun a => (words alphabet u).map (List.cons a))).length =
          heads.length * alphabet.length ^ u := by
      induction heads with
      | nil => simp
      | cons a tail ht =>
        simp only [List.flatMap_cons, List.length_append, List.length_map, List.length_cons,
          ih, ht, Nat.add_mul, Nat.one_mul]
        omega
    rw [words, aux, Nat.pow_succ, Nat.mul_comm]

theorem mem_words {alphabet : List A} {u : Nat} {xs : List A}
    (length : xs.length = u) (letters : ∀ a ∈ xs, a ∈ alphabet) :
    xs ∈ words alphabet u := by
  subst u
  induction xs with
  | nil => simp [words]
  | cons a xs ih =>
    apply List.mem_flatMap.mpr
    exact ⟨a, letters a (by simp), List.mem_map.mpr
      ⟨xs, ih (fun x member => letters x (by simp [member])), rfl⟩⟩

private theorem prefixed_nodup (head : A) (xs : List (List A)) (hx : xs.Nodup) :
    (xs.map (List.cons head)).Nodup := by
  induction xs with
  | nil => simp
  | cons x xs ht =>
    have split := List.nodup_cons.mp hx
    apply List.nodup_cons.mpr
    refine ⟨?_, ht split.2⟩
    intro mem
    obtain ⟨y, ym, eq⟩ := List.mem_map.mp mem
    have equal := (List.cons.inj eq).2
    exact split.1 (equal ▸ ym)

private theorem combine_nodup (heads : List A) (suffixes : List (List A))
    (hs : heads.Nodup) (ht : suffixes.Nodup) :
    (heads.flatMap (fun h => suffixes.map (List.cons h))).Nodup := by
  induction heads with
  | nil => simp
  | cons h tail step =>
    have parts := List.nodup_cons.mp hs
    rw [List.flatMap_cons]
    unfold List.Nodup
    rw [List.pairwise_append]
    refine ⟨prefixed_nodup h _ ht, step parts.2, ?_⟩
    intro word inFirst otherWord inRest equalWords
    subst otherWord
    obtain ⟨suffix, _, eq₁⟩ := List.mem_map.mp inFirst
    obtain ⟨other, inTail, inMap⟩ := List.mem_flatMap.mp inRest
    obtain ⟨suffix', _, eq₂⟩ := List.mem_map.mp inMap
    have equal := (List.cons.inj (eq₁.trans eq₂.symm)).1
    exact parts.1 (equal.symm ▸ inTail)

theorem words_nodup (alphabet : List A)
    (distinct : alphabet.Nodup) (u : Nat) : (words alphabet u).Nodup := by
  induction u with
  | zero => simp [words]
  | succ u ih => exact combine_nodup _ _ distinct ih

/-- Count scopes using padded write words and a bound on one word's fibre. -/
theorem padded_write_bound (n u b : Nat) (alphabet : List Address)
    (decode : List Address → List (List Bool))
    (bounded : ∀ w ∈ words alphabet u, (decode w).length ≤ b)
    (complete : ∀ s ∈ words [false, true] n, ∃ w ∈ words alphabet u, s ∈ decode w) :
    2 ^ n ≤ alphabet.length ^ u * b := by
  have h := finite_cover_bound (words [false, true] n) (words alphabet u) decode
    (words_nodup _ (by decide) _) b bounded complete
  simpa [words_length] using h

/-- Enumerate the masks selecting exactly k of n entries. -/
def masks : Nat → Nat → List (List Bool)
  | 0, 0 => [[]]
  | 0, _ + 1 => []
  | n + 1, 0 => (masks n 0).map (List.cons false)
  | n + 1, k + 1 =>
    (masks n (k + 1)).map (List.cons false) ++ (masks n k).map (List.cons true)

def binomial : Nat → Nat → Nat
  | 0, 0 => 1
  | 0, _ + 1 => 0
  | n + 1, 0 => binomial n 0
  | n + 1, k + 1 => binomial n (k + 1) + binomial n k

theorem length_masks (n k : Nat) : (masks n k).length = binomial n k := by
  induction n generalizing k with
  | zero => cases k <;> rfl
  | succ n ih => cases k <;> simp [masks, binomial, ih]

def boundedMasks (n allowance : Nat) : List (List Bool) :=
  (List.range (allowance + 1)).flatMap (masks n)

def volume (n allowance : Nat) : Nat :=
  ((List.range (allowance + 1)).map (binomial n)).sum

theorem length_boundedMasks (n allowance : Nat) :
    (boundedMasks n allowance).length = volume n allowance := by
  simp [boundedMasks, volume, List.length_flatMap, length_masks]

def select : List Bool → List A → List A
  | true :: flags, a :: rest => a :: select flags rest
  | false :: flags, _ :: rest => select flags rest
  | _, _ => []

def remove : List Bool → List Bool → List Bool
  | set :: scope, erased :: flags => (set && !erased) :: remove scope flags
  | _, _ => []

/-- The all-scopes inequality with unordered selection masks. Completeness
    supplies one write mask and one deletion mask for every target. -/
theorem unordered_write_bound (n u h : Nat) (families : List Address)
    (stale : List Address → List Bool)
    (complete : ∀ s ∈ words [false, true] n,
      ∃ write ∈ boundedMasks families.length u,
        ∃ erased ∈ boundedMasks n h, remove (stale (select write families)) erased = s) :
    2 ^ n ≤ volume families.length u * volume n h := by
  have bound := finite_cover_bound (words [false, true] n) (boundedMasks families.length u)
    (fun write => (boundedMasks n h).map (remove (stale (select write families))))
    (words_nodup _ (by decide) _) (volume n h)
    (by intro write _; simp [length_boundedMasks])
    (by
      intro s hs
      obtain ⟨w, hw, e, he, eq⟩ := complete s hs
      exact ⟨w, hw, List.mem_map.mpr ⟨e, he, eq⟩⟩)
  simpa [words_length, length_boundedMasks] using bound

def ones : List Bool → Nat
  | [] => 0
  | true :: rest => ones rest + 1
  | false :: rest => ones rest

@[simp] theorem ones_zero : ones [] = 0 := rfl

theorem mem_masks_iff (flags : List Bool) (n k : Nat) :
    flags ∈ masks n k ↔ flags.length = n ∧ ones flags = k := by
  induction n generalizing flags k with
  | zero =>
    cases flags <;> cases k <;> simp [masks, ones]
  | succ n ih =>
    cases flags with
    | nil => cases k <;> simp [masks]
    | cons head tail =>
      cases head <;> cases k <;> simp [masks, List.mem_map, ih, ones]

theorem mem_boundedMasks_iff (flags : List Bool) (n h : Nat) :
    flags ∈ boundedMasks n h ↔ flags.length = n ∧ ones flags ≤ h := by
  constructor
  · intro member
    obtain ⟨k, small, hit⟩ := List.mem_flatMap.mp member
    have less := List.mem_range.mp small
    obtain ⟨length, count⟩ := (mem_masks_iff flags n k).mp hit
    exact ⟨length, by omega⟩
  · rintro ⟨length, count⟩
    apply List.mem_flatMap.mpr
    exact ⟨ones flags, List.mem_range.mpr (by omega),
      (mem_masks_iff flags n (ones flags)).mpr ⟨length, rfl⟩⟩

def deletionMask : List Bool → List Bool → List Bool
  | a :: stale, b :: scope => (a && !b) :: deletionMask stale scope
  | _, _ => []

/-- Componentwise containment implies that deleting the extra bits gives
    exactly the target. The deletion mask has the same length. -/
theorem exact_deletion_mask (stale scope : List Bool)
    (sameLength : stale.length = scope.length)
    (contained : ∀ i (hs : i < scope.length) (ht : i < stale.length),
      scope[i] = true → stale[i] = true) :
    (deletionMask stale scope).length = stale.length ∧
      remove stale (deletionMask stale scope) = scope := by
  induction stale generalizing scope with
  | nil =>
    cases scope with
    | nil => simp [remove, deletionMask]
    | cons _ _ => simp at sameLength
  | cons old stale ih =>
    cases scope with
    | nil => simp at sameLength
    | cons new scope =>
      have tails := ih scope (by simpa using sameLength) (by
        intro i hs ht
        exact contained (i + 1) (by simpa using hs) (by simpa using ht))
      have head : new = true → old = true := contained 0 (by simp) (by simp)
      obtain ⟨length, eq⟩ := tails
      cases old <;> cases new <;> simp [remove, deletionMask, length, eq] at head ⊢

/-- The all-scopes inequality in terms of containment and the number of
    false invalidations. Reader sets themselves may overlap. -/
theorem all_scopes_bound (n u h : Nat) (families : List Address)
    (stale : List Address → List Bool)
    (complete : ∀ s ∈ words [false, true] n,
      ∃ w, w.length = families.length ∧ ones w ≤ u ∧
        let t := stale (select w families)
        t.length = n ∧ s.length = n ∧
        (∀ i (hs : i < s.length) (ht : i < t.length), s[i] = true → t[i] = true) ∧
        ones (deletionMask t s) ≤ h) :
    2 ^ n ≤ volume families.length u * volume n h := by
  apply unordered_write_bound n u h families stale
  intro s hs
  obtain ⟨w, length, writes, ts⟩ := complete s hs
  let t := stale (select w families)
  change t.length = n ∧ s.length = n ∧ _ at ts
  obtain ⟨tl, sl, contained, excess⟩ := ts
  have ⟨maskLength, exactScope⟩ := exact_deletion_mask t s (tl.trans sl.symm) contained
  exact ⟨w, (mem_boundedMasks_iff _ _ _).mpr ⟨length, writes⟩,
    deletionMask t s, (mem_boundedMasks_iff _ _ _).mpr ⟨maskLength.trans tl, excess⟩,
    exactScope⟩

theorem masks_nodup (n k : Nat) : (masks n k).Nodup := by
  induction n generalizing k with
  | zero => cases k <;> simp [masks]
  | succ n ih =>
    cases k with
    | zero => exact prefixed_nodup false _ (ih 0)
    | succ k =>
      rw [masks]
      unfold List.Nodup
      rw [List.pairwise_append]
      refine ⟨prefixed_nodup false _ (ih (k+1)), prefixed_nodup true _ (ih k), ?_⟩
      intro x hx y hy xy
      obtain ⟨left, _, eqL⟩ := List.mem_map.mp hx
      obtain ⟨right, _, eqR⟩ := List.mem_map.mp hy
      have eq := (List.cons.inj (eqL.trans (xy.trans eqR.symm))).1
      cases eq

private theorem zero_mask (n : Nat) : masks n 0 = [List.replicate n false] := by
  induction n with
  | zero => rfl
  | succ n ih => simp [masks, ih, List.replicate_succ]

private theorem zero_mask_in_bounded (n u : Nat) :
    List.replicate n false ∈ boundedMasks n u := by
  apply List.mem_flatMap.mpr
  exact ⟨0, List.mem_range.mpr (by omega), by simp [zero_mask]⟩

def nonemptyMasks (n u : Nat) : List (List Bool) :=
  (boundedMasks n u).erase (List.replicate n false)

theorem length_nonemptyMasks (n u : Nat) : (nonemptyMasks n u).length = volume n u - 1 := by
  rw [nonemptyMasks, List.length_erase_of_mem (zero_mask_in_bounded n u), length_boundedMasks]

/-- The layer inequality once stale sets supply an enumerated fibre containing
    at most the stated number of targets. Use t = min(n, k + h). -/
theorem layer_write_bound (n m u k t : Nat)
    (decode : List Bool → List (List Bool))
    (bounded : ∀ written ∈ nonemptyMasks m u, (decode written).length ≤ binomial t k)
    (complete : ∀ scope ∈ masks n k,
      ∃ written ∈ nonemptyMasks m u, scope ∈ decode written) :
    binomial n k ≤ (volume m u - 1) * binomial t k := by
  have bound := finite_cover_bound (masks n k) (nonemptyMasks m u)
    decode (masks_nodup n k) (binomial t k) bounded complete
  simpa [length_nonemptyMasks, length_masks] using bound

def compress : List Bool → List Bool → List Bool
  | true :: rest, b :: scope => b :: compress rest scope
  | false :: rest, _ :: scope => compress rest scope
  | _, _ => []

def expand : List Bool → List Bool → List Bool
  | true :: rest, b :: packed => b :: expand rest packed
  | false :: rest, packed => false :: expand rest packed
  | _, _ => []

@[simp] theorem ones_append (left right : List Bool) :
    ones (left ++ right) = ones left + ones right := by
  induction left with
  | nil => simp
  | cons bit tail ih => cases bit <;> simp [ones, ih] <;> omega

@[simp] theorem ones_replicate_false (n : Nat) :
    ones (List.replicate n false) = 0 := by
  induction n with
  | zero => rfl
  | succ n ih => simpa [ones, List.replicate_succ] using ih

/-- Enumerate targets by compressing to positions set in their stale superset.
    Any tail after those positions is ignored by expansion. -/
theorem compression (stale scope : List Bool)
    (equalLength : stale.length = scope.length)
    (contained : ∀ i (hs : i < scope.length) (ht : i < stale.length),
      scope[i] = true → stale[i] = true) (padding : List Bool) :
    (compress stale scope).length = ones stale ∧
      ones (compress stale scope) = ones scope ∧
      expand stale (compress stale scope ++ padding) = scope ∧
      ones stale = ones scope + ones (deletionMask stale scope) := by
  induction stale generalizing scope with
  | nil =>
    cases scope with
    | nil => cases padding <;> simp [compress, expand, deletionMask]
    | cons _ _ => simp at equalLength
  | cons old stale ih =>
    cases scope with
    | nil => simp at equalLength
    | cons new scope =>
      have tails := ih scope (by simpa using equalLength) (by
        intro i hs ht
        exact contained (i + 1) (by simpa using hs) (by simpa using ht))
      have head : new = true → old = true := contained 0 (by simp) (by simp)
      obtain ⟨ls, ct, eq, total⟩ := tails
      cases old <;> cases new <;>
        simp [compress, expand, deletionMask, ones, ls, ct, eq, total] at head ⊢ <;> omega

/-- The layer bound with the fibre built from containment, using the
    maximum number of stale positions allowed on that layer. -/
theorem scope_layer_bound (n u h k : Nat) (families : List Address)
    (stale : List Address → List Bool)
    (complete : ∀ s ∈ masks n k,
      ∃ w ∈ nonemptyMasks families.length u,
        let t := stale (select w families)
        t.length = n ∧
        (∀ i (hs : i < s.length) (ht : i < t.length), s[i] = true → t[i] = true) ∧
        ones (deletionMask t s) ≤ h) :
    binomial n k ≤ (volume families.length u - 1) * binomial (min n (k + h)) k := by
  let cap := min n (k + h)
  apply layer_write_bound n families.length u k cap
    (fun w => (masks cap k).map (expand (stale (select w families))))
  · intro w _
    simp [length_masks]
  · intro s hs
    obtain ⟨sl, sk⟩ := (mem_masks_iff _ _ _).mp hs
    obtain ⟨w, hw, rest⟩ := complete s hs
    let t := stale (select w families)
    change t.length = n ∧ _ at rest
    obtain ⟨tl, contained, excess⟩ := rest
    change ones (deletionMask t s) ≤ h at excess
    have ones_le_len (l : List Bool) : ones l ≤ l.length := by
      induction l with
      | nil => simp
      | cons a tail ih => cases a <;> simp [ones] <;> omega
    let padding := List.replicate (cap - ones t) false
    obtain ⟨length, weight, reconstruct, total⟩ :=
      compression t s (tl.trans sl.symm) contained padding
    have room : ones t ≤ cap := by
      have hn := ones_le_len t
      dsimp [cap]
      omega
    have mask : compress t s ++ padding ∈ masks cap k := by
      apply (mem_masks_iff _ _ _).mpr
      constructor
      · simp only [List.length_append, length, padding, List.length_replicate]
        omega
      · simp [padding, weight, sk]
    exact ⟨w, hw, List.mem_map.mpr ⟨_, mask, reconstruct⟩⟩

private theorem sum_map_add (xs : List A) (f g : A → Nat) :
    (xs.map (fun i => f i + g i)).sum = (xs.map f).sum + (xs.map g).sum := by
  induction xs with
  | nil => simp
  | cons x tail ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    omega

private theorem column_sum (rows : List (A → Nat)) (columns : List A) :
    (rows.map (fun r => (columns.map r).sum)).sum =
      (columns.map (fun c => (rows.map (fun r => r c)).sum)).sum := by
  induction rows with
  | nil =>
    induction columns with
    | nil => rfl
    | cons c cs hc =>
      simp only [List.map_nil, List.sum_nil, List.map_cons, List.sum_cons] at hc ⊢
      omega
  | cons row rows ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    rw [sum_map_add columns row (fun c => (rows.map (fun r => r c)).sum)]

private theorem sum_le_cap (rows : List A) (count : A → Nat) (p : Nat)
    (cap : ∀ i ∈ rows, count i ≤ p) :
    (rows.map count).sum ≤ rows.length * p := by
  induction rows with
  | nil => simp
  | cons x tail ih =>
    have hx := cap x (by simp)
    have ht := ih (fun y hy => cap y (by simp [hy]))
    simp only [List.map_cons, List.sum_cons, List.length_cons, Nat.add_mul, Nat.one_mul]
    omega

/-- Bound the sum of version-reader incidences by the number of proposals
    times their maximum degree, regardless of how readers overlap. -/
theorem incidence_bound (endpoints : List A) (addresses : List B)
    (pins : A → B → Bool) (p : Nat)
    (cap : ∀ i ∈ endpoints, (addresses.map (fun a => (pins i a).toNat)).sum ≤ p) :
    (addresses.map (fun a => (endpoints.map (fun i => (pins i a).toNat)).sum)).sum
      ≤ endpoints.length * p := by
  have transpose := column_sum (endpoints.map (fun i a => (pins i a).toNat)) addresses
  simp only [List.map_map, Function.comp_def] at transpose
  rw [← transpose]
  exact sum_le_cap endpoints _ p cap

/-- One reader set per block, using Boolean predicates for scope membership. -/
def blockUnion (block : Endpoint → Block) (chosen : Block → Endpoint → Bool)
    (i : Endpoint) : Bool := chosen (block i) i

theorem block_cover_sound (block : Endpoint → Block) (scope : Endpoint → Bool)
    (chosen : Block → Endpoint → Bool)
    (covers : ∀ b i, block i = b → scope i = true → chosen b i = true) :
    ∀ i, scope i = true → blockUnion block chosen i = true :=
  fun i active => covers (block i) i rfl active

theorem exact_block_union (block : Endpoint → Block) (scope : Endpoint → Bool) :
    blockUnion block (fun _ => scope) = scope := rfl

end PriceOfExpressiveness.CertificateBounds
