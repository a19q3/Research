import Std

namespace PriceOfExpressiveness

section TransitionSystems

variable {S Z A O : Type}

/-- The observable relation includes both directions of step matching. -/
structure Bisim (F : S → A → S → Prop) (G : Z → A → Z → Prop)
    (obs : S → O) (obs' : Z → O) (R : S → Z → Prop) : Prop where
  observe : ∀ {s z}, R s z → obs s = obs' z
  forward : ∀ {s z a s'}, R s z → F s a s' → ∃ z', G z a z' ∧ R s' z'
  backward : ∀ {s z a z'}, R s z → G z a z' → ∃ s', F s a s' ∧ R s' z'

variable {F : S → A → S → Prop} {G : Z → A → Z → Prop}
  {obs : S → O} {obs' : Z → O} {R : S → Z → Prop}

theorem Bisim.symm (h : Bisim F G obs obs' R) :
    Bisim G F obs' obs (fun z s => R s z) where
  observe r := (h.observe r).symm
  forward := fun r step => h.backward r step
  backward := fun r step => h.forward r step

/-- Option.none represents a disabled action. -/
theorem commuting_square (T : S → A → Option S) (U : Z → A → Option Z)
    (E : S → Z) (agree : ∀ s, obs s = obs' (E s))
    (square : ∀ s a, (T s a).map E = U (E s) a) :
    Bisim (fun s a t => T s a = some t) (fun z a w => U z a = some w)
      obs obs' (fun s z => E s = z) := by
  constructor
  · rintro s _ rfl
    exact agree s
  · rintro s _ a t rfl step
    exact ⟨E t, by rw [← square, step]; rfl, rfl⟩
  · rintro s _ a w rfl step
    rw [← square] at step
    cases e : T s a with
    | none => simp [e] at step
    | some t => exact ⟨t, rfl, by simpa [e] using step⟩

/-- Choose successive witnesses along one infinite labelled execution.
    Applying this to h.symm lifts in the other direction. -/
theorem Bisim.lift_run (h : Bisim F G obs obs' R)
    (s : Nat → S) (a : Nat → A) (z₀ : Z) (start : R (s 0) z₀)
    (steps : ∀ n, F (s n) (a n) (s (n+1))) :
    ∃ z : Nat → Z, z 0 = z₀ ∧ (∀ n, R (s n) (z n)) ∧
      ∀ n, G (z n) (a n) (z (n+1)) := by
  let rep (n : Nat) := { z : Z // R (s n) z }
  have next (n : Nat) (z : rep n) : ∃ w : rep (n+1), G z.val (a n) w.val := by
    obtain ⟨w, step, rel⟩ := h.forward z.property (steps n)
    exact ⟨⟨w, rel⟩, step⟩
  let path : (n : Nat) → rep n :=
    Nat.rec (motive := rep) ⟨z₀, start⟩ (fun n z => Classical.choose (next n z))
  exact ⟨fun n => (path n).val, by unfold path; rfl, fun n => (path n).property,
    fun n => Classical.choose_spec (next n (path n))⟩

end TransitionSystems

section Lowering

variable {Source Target Action Observation : Type}

/-- Valid logical steps for an exact, deterministic application kernel. -/
def Step {State Label : Type} (accepts : State → Label → Bool)
    (next : State → Label → State) (s : State) (a : Label) (s' : State) : Prop :=
  accepts s a = true ∧ next s a = s'

/-- Validator conjunction is invariant under a dispatcher preserving each verdict. -/
theorem dispatcher_accepts {Obligation : Type} (plan : List Obligation)
    (native dispatch : Obligation → Bool) (base : Bool)
    (sameVerdicts : ∀ obligation ∈ plan, native obligation = dispatch obligation) :
    (base && plan.all native) = (base && plan.all dispatch) := by
  have sameChecks : plan.all native = plan.all dispatch := by
    induction plan with
    | nil => rfl
    | cons obligation rest ih =>
      simp only [List.all_cons]
      have head := sameVerdicts obligation (by simp)
      have tail := ih (fun item member => sameVerdicts item (by simp [member]))
      rw [head, tail]
  rw [sameChecks]

/-- The decoder graph matches accepted steps in both directions and preserves observations. -/
theorem decoder_graph (decode : Target → Source)
    (sourceObs : Source → Observation) (targetObs : Target → Observation)
    (sourceAccepts : Source → Action → Bool) (targetAccepts : Target → Action → Bool)
    (sourceNext : Source → Action → Source) (targetNext : Target → Action → Target)
    (admissible : Target → Action → Prop)
    (observationsMatch : ∀ t, targetObs t = sourceObs (decode t))
    (verdictsMatch : ∀ t a, admissible t a → targetAccepts t a = sourceAccepts (decode t) a)
    (successorsMatch : ∀ t a, targetAccepts t a = true →
      decode (targetNext t a) = sourceNext (decode t) a)
    (realisable : ∀ t a, sourceAccepts (decode t) a = true → admissible t a)
    (guarded : ∀ t a, targetAccepts t a = true → admissible t a) :
    ∀ t, targetObs t = sourceObs (decode t) ∧
      (∀ a s', Step sourceAccepts sourceNext (decode t) a s' →
        ∃ t', Step targetAccepts targetNext t a t' ∧ decode t' = s') ∧
      (∀ a t', Step targetAccepts targetNext t a t' →
        Step sourceAccepts sourceNext (decode t) a (decode t')) := by
  intro t
  refine ⟨observationsMatch t, ?_, ?_⟩
  · intro a s' sourceStep
    obtain ⟨accepted, successor⟩ := sourceStep
    have targetAccepted := (verdictsMatch t a (realisable t a accepted)).trans accepted
    exact ⟨targetNext t a, ⟨targetAccepted, rfl⟩,
      (successorsMatch t a targetAccepted).trans successor⟩
  · intro a t' targetStep
    obtain ⟨accepted, successor⟩ := targetStep
    refine ⟨(verdictsMatch t a (guarded t a accepted)).symm.trans accepted, ?_⟩
    rw [← successor]
    exact (successorsMatch t a accepted).symm

/-- Observation of a continuation can separate states with the same representation. -/
theorem indistinguishable_input {View Answer : Type} (view : Source → View)
    (answer : Source → Answer) {s₁ s₂ : Source} (sameView : view s₁ = view s₂)
    (differentAnswer : answer s₁ ≠ answer s₂) :
    ¬ ∃ decoder : View → Answer, ∀ s, decoder (view s) = answer s := by
  rintro ⟨decode, agrees⟩
  exact differentAnswer ((agrees s₁).symm.trans ((congrArg decode sameView).trans (agrees s₂)))

/-- Exact recovery with fixed coarse information makes the auxiliary encoding injective. -/
theorem recovery_requires_injective {Public Advice : Type}
    (publicView : Source → Public) (advice : Source → Advice) (recover : Public → Advice → Source)
    (fixedPublic : ∀ s₁ s₂, publicView s₁ = publicView s₂)
    (exactRecovery : ∀ s, recover (publicView s) (advice s) = s)
    {s₁ s₂ : Source} (equalAdvice : advice s₁ = advice s₂) : s₁ = s₂ := by
  calc
    s₁ = recover (publicView s₁) (advice s₁) := (exactRecovery s₁).symm
    _ = recover (publicView s₂) (advice s₂) := by rw [fixedPublic s₁ s₂, equalAdvice]
    _ = s₂ := exactRecovery s₂

/-- Swapping the bindings preserves Boolean column support but changes a row. -/
theorem flatten_loses_incidence :
    let diagonal : Bool → Bool → Bool := fun resource rule => resource == rule
    let crossed : Bool → Bool → Bool := fun resource rule => resource != rule
    (∀ rule, (∃ r, diagonal r rule = true) ↔ (∃ r, crossed r rule = true)) ∧
      diagonal false false ≠ crossed false false := by
  refine ⟨?_, by decide⟩
  intro rule
  constructor
  · intro _
    cases rule
    · exact ⟨true, rfl⟩
    · exact ⟨false, rfl⟩
  · intro _
    exact ⟨rule, by cases rule <;> rfl⟩

end Lowering

section Discovery

variable {Key Result : Type}

inductive ProbeTree (Key Result : Type) where
  | done (result : Result)
  | probe (key : Key) (onFalse onTrue : ProbeTree Key Result)

namespace ProbeTree

def run (answer : Key → Bool) : ProbeTree Key Result → Result
  | .done result => result
  | .probe key onFalse onTrue =>
    if answer key then run answer onTrue else run answer onFalse

def trace (answer : Key → Bool) : ProbeTree Key Result → List Key
  | .done _ => []
  | .probe key onFalse onTrue =>
    key :: (if answer key then trace answer onTrue else trace answer onFalse)

def depth : ProbeTree Key Result → Nat
  | .done _ => 0
  | .probe _ onFalse onTrue => max (depth onFalse) (depth onTrue) + 1

def leaves : ProbeTree Key Result → Nat
  | .done _ => 1
  | .probe _ onFalse onTrue => leaves onFalse + leaves onTrue

/-- Each decision-tree level at most doubles the number of transcripts. -/
theorem leaves_le_two_pow_depth (tree : ProbeTree Key Result) :
    leaves tree ≤ 2 ^ depth tree := by
  induction tree with
  | done => simp [leaves, depth]
  | probe _ onFalse onTrue ihFalse ihTrue =>
    have falseBound := Nat.le_trans ihFalse (Nat.pow_le_pow_right (by decide)
      (Nat.le_max_left (depth onFalse) (depth onTrue)))
    have trueBound := Nat.le_trans ihTrue (Nat.pow_le_pow_right (by decide)
      (Nat.le_max_right (depth onFalse) (depth onTrue)))
    simp only [leaves, depth, Nat.pow_succ]
    omega

/-- Agreement on the probes actually made implies agreement on the result. -/
theorem same_result_of_agreement (tree : ProbeTree Key Result) (first second : Key → Bool)
    (agrees : ∀ key ∈ trace first tree, first key = second key) :
    run first tree = run second tree := by
  induction tree with
  | done => rfl
  | probe key onFalse onTrue ihFalse ihTrue =>
    have head := agrees key (by simp [trace])
    cases answer : first key with
    | false =>
      have other : second key = false := head.symm.trans answer
      simp [run, answer, other]
      apply ihFalse
      intro item member
      exact agrees item (by simp [trace, answer, member])
    | true =>
      have other : second key = true := head.symm.trans answer
      simp [run, answer, other]
      apply ihTrue
      intro item member
      exact agrees item (by simp [trace, answer, member])

/-- With no advice, an exact result that determines a bit must query its key.
    Use all free coordinates as oracle keys and extract one bit of a queried row. -/
theorem exact_result_reads_key [DecidableEq Key] (tree : ProbeTree Key Result)
    (extractBit : Result → Bool) (key : Key)
    (correct : ∀ oracle, extractBit (run oracle tree) = oracle key)
    (oracle : Key → Bool) : key ∈ trace oracle tree := by
  by_cases present : key ∈ trace oracle tree
  · exact present
  · let flipped := fun p => if p = key then !(oracle p) else oracle p
    have agrees : ∀ p ∈ trace oracle tree, oracle p = flipped p := by
      intro p member
      have distinct : p ≠ key := fun same => present (same ▸ member)
      simp [flipped, distinct]
    have equalResult := same_result_of_agreement tree oracle flipped agrees
    have equalBit : oracle key = !(oracle key) := by
      calc
        oracle key = extractBit (run oracle tree) := (correct oracle).symm
        _ = extractBit (run flipped tree) := congrArg extractBit equalResult
        _ = !(oracle key) := by simpa [flipped] using correct flipped
    cases value : oracle key <;> simp [value] at equalBit

/-- Two versions may have different, even history-dependent, auxiliary data.
    Changing the required answer without touching a probed bit forces a refresh. -/
theorem refresh_of_unread_edit {Advice : Type} (query : Advice → ProbeTree Key Result)
    (before after : Key → Bool) (old new : Advice) (key : Key)
    (only : ∀ p, p ≠ key → before p = after p)
    (unread : key ∉ trace before (query old))
    (diff : run before (query old) ≠ run after (query new)) : old ≠ new := by
  rintro rfl
  apply diff
  apply same_result_of_agreement
  intro p member
  exact only p (fun same => unread (same ▸ member))

/-- An exact black-box conjunction reads every verdict on the accepting input. -/
theorem all_true_reads [DecidableEq Key] (tree : ProbeTree Key Bool)
    (exactAnd : ∀ v, run v tree = true ↔ ∀ i, v i = true)
    (key : Key) : key ∈ trace (fun _ => true) tree := by
  apply Classical.byContradiction
  intro missing
  let altered := fun p => decide (p ≠ key)
  have eq := same_result_of_agreement tree (fun _ => true) altered (by
    intro p hp
    have ne : p ≠ key := fun same => missing (same ▸ hp)
    simp [altered, ne])
  have accept := (exactAnd (fun _ => true)).mpr (fun _ => rfl)
  have wrong := (exactAnd altered).mp (eq.symm.trans accept) key
  simp [altered] at wrong

end ProbeTree
end Discovery

section Decomposition

variable {Left Right Action : Type}

def leftStep (step : Left → Action → Left → Prop)
    (before : Left × Right) (a : Action) (after : Left × Right) : Prop :=
  step before.1 a after.1 ∧ before.2 = after.2

def rightStep (step : Right → Action → Right → Prop)
    (before : Left × Right) (a : Action) (after : Left × Right) : Prop :=
  before.1 = after.1 ∧ step before.2 a after.2

/-- Independent local steps can run in either order and have the same effects. -/
theorem local_steps_commute (left : Left → Action → Left → Prop)
    (right : Right → Action → Right → Prop) {x x' : Left} {y y' : Right}
    {a b : Action} (first : left x a x') (second : right y b y') :
    (leftStep left (x, y) a (x', y) ∧ rightStep right (x', y) b (x', y')) ∧
    (rightStep right (x, y) b (x, y') ∧ leftStep left (x, y') a (x', y')) := by
  exact ⟨⟨⟨first, rfl⟩, ⟨rfl, second⟩⟩, ⟨⟨rfl, second⟩, ⟨first, rfl⟩⟩⟩

def quota (x y : Bool) : Prop := x.toNat + y.toNat ≤ 1

/-- The capacity-one invariant has no factorisation over the two flags. -/
theorem quota_not_cartesian (left right : Bool → Prop) :
    ¬ ∀ x y, quota x y ↔ left x ∧ right y := by
  intro product
  have canLeft : quota true false := by unfold quota; decide
  have canRight : quota false true := by unfold quota; decide
  have both : quota true true :=
    (product true true).mpr ⟨((product true false).mp canLeft).1,
      ((product false true).mp canRight).2⟩
  have forbidden : ¬ quota true true := by unfold quota; decide
  exact forbidden both

def consume {Outpoint : Type} [DecidableEq Outpoint]
    (live : Outpoint → Bool) (spent point : Outpoint) : Bool :=
  if point = spent then false else live point

/-- A consumed input becomes unavailable, while a different live input stays available. -/
theorem one_consume_conflict {Outpoint : Type} [DecidableEq Outpoint]
    (live : Outpoint → Bool) (shared other : Outpoint) (distinct : other ≠ shared) :
    consume live shared shared = false ∧ consume live shared other = live other := by
  simp [consume, distinct]

end Decomposition

section UTXO

variable {Outpoint Value : Type} [DecidableEq Outpoint]

/-- Finite-support maps and their well-formedness are imposed by the application.
    This representation makes individual liveness and freshness checks explicit. -/
structure Snapshot (Outpoint Value : Type) where
  live : Outpoint → Option Value
  issued : Outpoint → Bool

structure Footprint (Outpoint Value : Type) where
  consuming : List Outpoint
  references : List Outpoint
  outputs : Outpoint → Option Value

def structurallyReady (s : Snapshot Outpoint Value) (tx : Footprint Outpoint Value) : Prop :=
  tx.consuming.Nodup ∧ tx.references.Nodup ∧
  (∀ p ∈ tx.consuming, p ∉ tx.references) ∧
  (∀ p ∈ tx.consuming ++ tx.references, s.live p ≠ none) ∧
  (∀ p, tx.outputs p ≠ none → s.issued p = false)

def applyFootprint (s : Snapshot Outpoint Value) (tx : Footprint Outpoint Value) :
    Snapshot Outpoint Value where
  live p := match tx.outputs p with
    | some v => some v
    | none => if p ∈ tx.consuming then none else s.live p
  issued p := match tx.outputs p with
    | some _ => true
    | none => s.issued p

/-- Used identifiers survive consumption and cannot be designated as new outputs. -/
theorem consumed_issued_key_stays_retired (s : Snapshot Outpoint Value)
    (tx : Footprint Outpoint Value) (p : Outpoint) (ready : structurallyReady s tx)
    (wasIssued : s.issued p = true) (spent : p ∈ tx.consuming) :
    (applyFootprint s tx).live p = none ∧ (applyFootprint s tx).issued p = true := by
  have noReplacement : tx.outputs p = none := by
    cases out : tx.outputs p with
    | none => rfl
    | some v =>
      have fresh := ready.2.2.2.2 p (by simp [out])
      simp [wasIssued] at fresh
  simp [applyFootprint, noReplacement, spent, wasIssued]

/-- A second candidate against the successor cannot consume the same input. -/
theorem no_second_consume (s : Snapshot Outpoint Value) (first second : Footprint Outpoint Value)
    (p : Outpoint) (firstReady : structurallyReady s first) (issued : s.issued p = true)
    (firstUses : p ∈ first.consuming) (secondUses : p ∈ second.consuming) :
    ¬ structurallyReady (applyFootprint s first) second := by
  intro secondReady
  have retired := (consumed_issued_key_stays_retired s first p firstReady issued firstUses).1
  have live := secondReady.2.2.2.1 p (by simp [secondUses])
  exact live retired

/-- An unrelated input retains its exact value after the first commit. -/
theorem outside_write_footprint_keeps_value (s : Snapshot Outpoint Value)
    (tx : Footprint Outpoint Value) (p : Outpoint) (notSpent : p ∉ tx.consuming)
    (notCreated : tx.outputs p = none) :
    (applyFootprint s tx).live p = s.live p := by
  simp [applyFootprint, notCreated, notSpent]

/-- Disjoint replacements preserve the second candidate's structural readiness. -/
theorem disjoint_candidate_stays_ready (s : Snapshot Outpoint Value)
    (first second : Footprint Outpoint Value)
    (candidate : structurallyReady s second)
    (separateReads : ∀ p ∈ second.consuming ++ second.references,
      p ∉ first.consuming ∧ first.outputs p = none)
    (separateCreations : ∀ p, second.outputs p ≠ none → first.outputs p = none) :
    structurallyReady (applyFootprint s first) second := by
  obtain ⟨uniqueInputs, uniqueRefs, separateInputs, live, fresh⟩ := candidate
  refine ⟨uniqueInputs, uniqueRefs, separateInputs, ?_, ?_⟩
  · intro p reads
    obtain ⟨notSpent, notCreated⟩ := separateReads p reads
    rw [outside_write_footprint_keeps_value s first p notSpent notCreated]
    exact live p reads
  · intro p creates
    simp [applyFootprint, separateCreations p creates, fresh p creates]

end UTXO

section DynamicDiscovery

inductive ReadTree (Address Word Result : Type) where
  | done (result : Result)
  | read (address : Address) (next : Word → ReadTree Address Word Result)

namespace ReadTree

variable {Address Word Result : Type}

def result (memory : Address → Word) : ReadTree Address Word Result → Result
  | .done answer => answer
  | .read address branch => result memory (branch (memory address))

def reads (memory : Address → Word) : ReadTree Address Word Result → List Address
  | .done _ => []
  | .read address branch => address :: reads memory (branch (memory address))

/-- The old trace suffices to establish equal results under an arbitrary word update. -/
theorem equal_result_of_trace_agreement (tree : ReadTree Address Word Result)
    (before after : Address → Word) (agrees : ∀ key ∈ reads before tree, before key = after key) :
    result before tree = result after tree := by
  induction tree with
  | done => rfl
  | read address branch ih =>
    have first := agrees address (by simp [reads])
    simp only [result]
    rw [← first]
    apply ih
    intro key member
    exact agrees key (by simp [reads, member])

/-- A changed exact discovery answer implies a changed word on the pre-update trace. -/
theorem changed_result_hits_write (tree : ReadTree Address Word Result)
    (before after : Address → Word) (changed : result before tree ≠ result after tree) :
    ∃ address ∈ reads before tree, before address ≠ after address := by
  classical
  by_cases hit : ∃ address ∈ reads before tree, before address ≠ after address
  · exact hit
  · suffices agree : ∀ key ∈ reads before tree, before key = after key by
      exact False.elim (changed (equal_result_of_trace_agreement tree before after agree))
    intro key member
    by_cases same : before key = after key
    · exact same
    · exact False.elim (hit ⟨key, member, same⟩)

end ReadTree
end DynamicDiscovery

section Certification

variable {State Digest : Type}

def certificateCurrent (commitment : State → Digest) (certificate : Digest) (s : State) : Prop :=
  certificate = commitment s

/-- A certificate bound to the old global digest fails when a commit changes that digest. -/
theorem changed_global_commitment_invalidates (globalDigest : State → Digest)
    (before after : State) (changed : globalDigest before ≠ globalDigest after) :
    ¬ certificateCurrent globalDigest (globalDigest before) after :=
  changed

/-- An unchanged complete scope keeps its existing commitment check valid. -/
theorem unchanged_scope_preserves_currency (scopeDigest : State → Digest)
    (before after : State) (same : scopeDigest before = scopeDigest after) :
    certificateCurrent scopeDigest (scopeDigest before) after :=
  same

end Certification

section VersionPins

variable {Endpoint Edit Address Version : Type}

/-- Every equality comparison in a prepared certificate must still hold. -/
def stillCurrent (pins : Endpoint → Address → Prop) (old new : Address → Version)
    (i : Endpoint) : Prop := ∀ a, pins i a → old a = new a

/-- A changed address invalidates precisely its readers, taking a union over writes. -/
theorem invalidation_iff (pins : Endpoint → Address → Prop) (old new : Address → Version)
    (i : Endpoint) :
    ¬ stillCurrent pins old new i ↔ ∃ a, pins i a ∧ old a ≠ new a := by
  constructor
  · intro stale
    apply Classical.byContradiction
    intro noChange
    apply stale
    intro a reader
    exact Classical.byContradiction fun different => noChange ⟨a, reader, different⟩
  · rintro ⟨a, reader, different⟩ current
    exact different (current a reader)

/-- A prescribed write relation implements exact invalidation if and only if
    the rectangles given by readers and writers cover the incidence relation
    exactly. A single Boolean change per written address suffices for one edit. -/
theorem exact_cover_iff (affected : Endpoint → Edit → Prop)
    (pins : Endpoint → Address → Prop) (writes : Edit → Address → Prop) :
    (∀ i e, affected i e ↔ ∃ a, pins i a ∧ writes e a) ↔
    ∃ (old : Address → Bool) (next : Edit → Address → Bool),
      (∀ e a, writes e a ↔ old a ≠ next e a) ∧
      (∀ i e, affected i e ↔ ¬ stillCurrent pins old (next e) i) := by
  classical
  constructor
  · intro cover
    refine ⟨fun _ => false, fun e a => decide (writes e a), ?_, ?_⟩
    · intro e a
      simp
    · intro i e
      rw [invalidation_iff, cover i e]
      simp
  · rintro ⟨old, next, changed, exactness⟩ i e
    rw [exactness i e, invalidation_iff]
    simp only [changed]

/-- With a single write, the changed version must have exactly the affected readers. -/
theorem single_write_readers (affected : Endpoint → Edit → Prop)
    (pins : Endpoint → Address → Prop) (addr : Edit → Address)
    (old : Address → Version) (next : Edit → Address → Version)
    (one : ∀ e a, old a ≠ next e a ↔ a = addr e)
    (precise : ∀ i e, affected i e ↔ ¬ stillCurrent pins old (next e) i)
    (i : Endpoint) (e : Edit) : affected i e ↔ pins i (addr e) := by
  rw [precise, invalidation_iff]
  simp only [one, exists_eq_right]

/-- Any two edits with different affected sets require different addresses. -/
theorem separate_versions (affected : Endpoint → Edit → Prop)
    (pins : Endpoint → Address → Prop) (addr : Edit → Address)
    (realises : ∀ i e, affected i e ↔ pins i (addr e))
    (e f : Edit) (i : Endpoint) (yes : affected i e) (no : ¬ affected i f) :
    addr e ≠ addr f := by
  intro same
  apply no
  rw [realises, ← same]
  exact (realises i e).mp yes

/-- No single reader address per certificate handles separate point edits
    and a one-write universal edit without a spurious invalidation. -/
theorem one_pin_impossible (pin : Endpoint → Address) (allAddr : Address)
    (localWrites : Endpoint → Address → Prop)
    (universal : ∀ i, pin i = allAddr) (localHit : ∀ i, localWrites i (pin i))
    (noSpurious : ∀ i j, localWrites i (pin j) → i = j)
    (i j : Endpoint) (distinct : i ≠ j) : False := by
  apply distinct
  apply noSpurious
  rw [universal j, ← universal i]
  exact localHit i

/-- 'none' denotes the shared rule. 'some i' denotes the rule private to i. -/
def twoPins (i : Endpoint) (a : Option Endpoint) : Prop := a = none ∨ a = some i

/-- Construct a one-write Boolean toggle for each edit from the common base state. -/
theorem two_pins_precise [DecidableEq Endpoint] (i : Endpoint) (e : Option Endpoint) :
    ¬ stillCurrent twoPins (fun _ => false) (fun a => decide (a = e)) i ↔
      e = none ∨ e = some i := by
  rw [invalidation_iff]
  simp [twoPins]

end VersionPins

end PriceOfExpressiveness
