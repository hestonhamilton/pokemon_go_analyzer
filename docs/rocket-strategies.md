# Team GO Rocket battle strategies

Research notes, 15 Dec 2026. Applies to grunts, Cliff, Arlo, Sierra and Giovanni unless named.
This is a survey, not a measurement of how often players use each tactic. “Common” means repeated
in guides or discussions; “specialist” means a narrower tactic. Older guides may predate timing
changes. COMMUNITY means player reports or guides; DATAMINED means game data or code; UNSOURCED
marks an inference or a missing direct example. See [mechanics](rocket-battle-mechanics.md#5-shields-switching-and-the-npcs-behaviour)
and [two charged moves](teams-and-two-charged.md). Code references describe capabilities, not a claim
that every report uses every policy. Reddit links were read during research; a later review
could not re-fetch Reddit (automated fetches blocked), so treat their paraphrases as unrechecked.

## Shield bait, then best hit

Use a cheap charged move twice against a leader or Giovanni; then save for the strongest hit for
the current target. **Common** (COMMUNITY).

- [GO Hub leader guide](https://pokemongohub.net/post/guide/team-go-rocket-leader-guide/): burn both shields quickly with the first Pokémon.
- [Silph Road leader tips](https://www.reddit.com/r/TheSilphRoad/comments/dtclq5/five_simple_tricks_for_beating_rocket_leaders/): use fast-charging attacks to open the way for harder hits.

**Needs:** two move choices, shield state, type-aware damage and energy. **Modelled:**
`src/pogo_analyzer/sim/battle.py:104` picks the cheapest affordable bait, then waits for the
highest power × STAB × effectiveness move. It counts selected baits, rather than observing actual
shield use. `src/pogo_analyzer/sim/rocket.py:275` gives leaders and Giovanni first-two shields.
The default policy instead fires the first affordable move (`src/pogo_analyzer/sim/rocket.py:393`).
The existing experiment reports material leader-ranking changes.

## Opening switch (“switch lead”)

Put the real counter second; switch immediately at battle start to gain free attacks during the
Rocket pause. **Common** in optimization advice (COMMUNITY).

- [Silph Road grunt discussion](https://www.reddit.com/r/TheSilphRoad/comments/nizxyf/are_there_any_resources_discussing_the_most/): start the lead in position two and switch immediately for energy.
- [Go Battle Forge](https://gobattleforge.com/shadow-battle-lab): its team simulation explicitly opens slot 1 → slot 2 and includes the pause.

**Needs:** a turn-zero switch action, switch cost, pause and per-member state. **Not modelled:**
`src/pogo_analyzer/sim/rocket.py:1` excludes voluntary switches. The engine reads a manual-switch
pause but does not apply it (`src/pogo_analyzer/sim/rocket.py:281`). Ledger k's 9db reading is
7, 12 and 9 turns across the three eras; cwizz1's current alternative is functionally 6 turns.
These are conflicting readings, not interchangeable measured values
(`src/pogo_analyzer/sim/data/rocket_rules.json:1`).

## Bait, then swap to a specialist

A fast charger removes the leader's shields; switch to a counter suited to the current or later
opponent and land an unshielded hit. **Common components; combined voluntary-swap timing is
less well documented** (COMMUNITY).

- [GO Hub leader guide](https://pokemongohub.net/post/guide/team-go-rocket-leader-guide/): use the first Pokémon to remove shields, then select resistant counters.
- [Silph Road leader tips](https://www.reddit.com/r/TheSilphRoad/comments/dtclq5/five_simple_tricks_for_beating_rocket_leaders/): one commenter uses a separate shield breaker so Dialga can land its charged move.

**Needs:** shared shield inventory, switch policy, matchup choice and cooldown. **Partial:** shields
are battle-wide (`src/pogo_analyzer/sim/rocket.py:248`), but the next player Pokémon enters only
after a faint (`src/pogo_analyzer/sim/rocket.py:350`). A switch after baiting is not modelled.

## Time a switch to place the pause

Save the switch until a bad matchup appears or a pause is useful, instead of spending it at the
start. **Specialist** (COMMUNITY). Switch cooldown and pause placement can change the outcome.

- [Silph Road lineup guide](https://www.reddit.com/r/TheSilphRoad/comments/1g1ne14/efficiently_defeating_the_new_team_rocket_lineups/): switch to a Mud Slap user when Stunky appears.
- [Silph Arena timing discussion](https://www.reddit.com/r/TheSilphArena/comments/1vyspr1/these_days_how_many_turns_do_rockets_get_stunned/): players count available turns after switches and charged moves.

**Needs:** voluntary switch on an identified turn, cooldown, pending-action ordering and pause
overlap. **Not modelled:** the only replacement path is the faint path
(`src/pogo_analyzer/sim/rocket.py:350`); pause lengths alone do not create a switch action.

## Fit fast attacks into the pause and slip one through a charge

Use the idle window to deal fast damage and build energy; time a charged move before the Rocket
can respond. A separate “slip-in” question is whether an already-started fast attack resolves
when a charged attack interrupts it. **Specialist** (COMMUNITY).

- [Silph Arena timing discussion](https://www.reddit.com/r/TheSilphArena/comments/1vyspr1/these_days_how_many_turns_do_rockets_get_stunned/): players count fast-move turns and report occasional timing inconsistencies.
- [9db timing research](https://9db.jp/pokemongo/data/24341): its table reports fast-move slip-in absent before Dec 2025 and present in later eras.

**Partial:** charged and faint pauses block Rocket inputs while player inputs continue
(`src/pogo_analyzer/sim/rocket.py:293`, `src/pogo_analyzer/sim/rocket.py:304`,
`src/pogo_analyzer/sim/rocket.py:355`); era-dependent charge interruption is implemented
(`src/pogo_analyzer/sim/rocket.py:313`). The default fires when affordable, not at an optimized
pause boundary (`src/pogo_analyzer/sim/battle.py:144`). Manual-switch pauses are absent.

## Sacrificial lead and faint pause

Allow a weak or spent lead to faint, bringing in a stronger counter during the replacement pause.
A shield-breaking lead can also be expendable. **Specialist; deliberate sacrifice specifically to
obtain the pause is weakly sourced** (COMMUNITY / UNSOURCED).

- [Silph Road leader tips](https://www.reddit.com/r/TheSilphRoad/comments/dtclq5/five_simple_tricks_for_beating_rocket_leaders/): a player reports letting Rhyperior faint to preserve shields before sending Emboar.
- [9db timing research](https://9db.jp/pokemongo/data/24341): its table lists a pause after a faint-driven replacement; it does not specify which side fainted.

**Needs:** ordered team, faint replacement, a decision to accept damage, and a confirmed player-faint
pause. **Partial:** fixed-order faint replacement and the default either-side pause are implemented
(`src/pogo_analyzer/sim/rocket.py:350`); the latter is an owner interpretation, with a narrower
Rocket-only option. There is no deliberate sacrifice policy or team selection AI.

## Pick the lead and adapt on a rematch

Choose a counter for a known slot 1. After losing, use the revealed lineup to change the team and
try the same encounter again. **Common** (COMMUNITY). The Rocket team stays the same; the player's
team can change. Moveset and encounter expiry still matter.

- [GO Hub Arlo guide](https://pokemongohub.net/post/guide/rocket-leader-arlo-counters/): Arlo keeps the lineup at that encounter, allowing a more specific rematch.
- [Silph Road grunt teams](https://www.reddit.com/r/TheSilphRoad/comments/1oz5w25/best_teams_for_beating_rocket_grunts_the_fastest/): choose leads and backups for the grunt's possible types.

**Needs:** known-slot conditioning, revealed lineup memory and separate team selection for a
rematch. **Partial:** callers supply ordered teams (`src/pogo_analyzer/sim/rocket.py:380`);
the simulator does not fetch lineups or select teams (`src/pogo_analyzer/sim/rocket.py:1`).
One battle alone does not model scouting and retrying.

## Nuke unshielded grunts

Use a hard-hitting charged move against a grunt, especially after building energy on an easier
opponent. Grunts do not shield, so a costly hit can land immediately. **Common**, although a
charged animation can make fast-only farming quicker (COMMUNITY).

- [GameInfo Rocket guide](https://pokemon.gameinfo.io/en/guides/team-go-rocket): grunts never shield and fast moves build energy for charged moves.
- [Silph Road fast-farming discussion](https://www.reddit.com/r/TheSilphRoad/comments/1p3aclj/analysis_the_fast_move_only_guide_optimizing/): one player farms the first opponent, then uses charged attacks to knock out later slots.

**Partial:** grunts never shield (`src/pogo_analyzer/sim/rocket.py:275`) and the default fires
the first affordable charged move (`src/pogo_analyzer/sim/battle.py:144`). With two moves this
is not a general nuke or optimal energy-saving policy; choosing when to farm and fire needs a
look-ahead or explicit policy.

## Spend shields or save them

Use a shield to keep a valuable attacker alive, or accept a manageable hit to protect a later
counter. **Common**, with different advice for different teams (COMMUNITY).

- [GO Hub leader guide](https://pokemongohub.net/post/guide/team-go-rocket-leader-guide/): recommends shielding charged attacks.
- [Silph Road leader tips](https://www.reddit.com/r/TheSilphRoad/comments/dtclq5/five_simple_tricks_for_beating_rocket_leaders/): players describe saving shields for a later Pokémon.

**Modelled in simple forms:** battle-wide shield inventory and first-two, never, or a damage/HP
threshold (`src/pogo_analyzer/sim/rocket.py:248`); default is first-two
(`src/pogo_analyzer/sim/rocket.py:61`). **Needs for better choices:** forecast later threats,
remaining team value and uncertainty about the incoming move. It is not an optimal shield policy.

## Bank energy across a switch

Build energy on a favorable matchup, switch away, and return with a charged move ready. **Specialist**
(COMMUNITY). This needs a return switch and enough time for its cooldown.

- [Silph Road Rocket optimization](https://www.reddit.com/r/TheSilphRoad/comments/1rs03m9/best_optimization_for_rocket_battles/): build energy, switch out, and return later with charged moves ready.
- [Trainer battle switching guide](https://moncamp.kr/en/guide/pvp-shields-switch): stored energy remains on a switched-out Pokémon; this is general PvP evidence.

**Partial:** per-member HP and energy arrays exist (`src/pogo_analyzer/sim/rocket.py:269`,
`src/pogo_analyzer/sim/rocket.py:322`), and active energy survives a Rocket faint. **Not modelled:**
voluntary departure and return (`src/pogo_analyzer/sim/rocket.py:1`). They need state restoration,
cooldown, stage reset and action ordering, not merely the existing arrays.

## Fast-move farming and charge-pause chaining

Use strong fast moves to finish easy grunts without animation time, or space charged moves to keep
the Rocket paused while farming energy. **Common for farming; chaining is specialist** (COMMUNITY).

- [Silph Road fast-only guide](https://www.reddit.com/r/TheSilphRoad/comments/1p3aclj/analysis_the_fast_move_only_guide_optimizing/): compares fast-move damage for quick grunt farming.
- [Silph Road leader tips](https://www.reddit.com/r/TheSilphRoad/comments/dtclq5/five_simple_tricks_for_beating_rocket_leaders/): a player uses fast attacks during each pause before spending stored charges.

**Partial:** `FastOnly` exists (`src/pogo_analyzer/sim/battle.py:137`), as do charged pauses;
there is no policy that plans a chain at the pause boundary. Turn count alone omits real charged
animation time, so it cannot fully rank wall-clock farming speed.

## Recommendation, ranked by expected ranking value against engine cost

1. **Keep and validate bait-then-best.** Already implemented; compare it with the default on
   leader and Giovanni rankings. The existing experiment found substantial changes at low new cost.
2. **Opening switch.** Once switching exists, a single named opening policy is small and broadly
   recommended. Measure ranking changes under both conflicting pause readings before relying on it.
3. **Time charged moves around pauses.** A bounded policy can test extra free fast attacks without
   full team search. Useful for survival and leader rankings; measure sensitivity to timing.
4. **Shield policies and sacrifice.** Compare existing shield choices first; then test whether a
   planned sacrifice helps weaker teams. Moderate policy and evaluation cost; top solo counters
   already win nearly every sampled lineup, limiting likely top-list changes.
5. **Bait then swap and matchup switching.** High practical value for constrained rosters, but
   requires switching, cooldown and team search. Existing solo-focused rankings may change less.
6. **Bank energy and return.** Depends on full switching and per-member restoration; likely valuable
   in niche encounters, with a larger state space.
7. **Rematch-aware selection and farming time.** Valuable user guidance, but require lineup memory
   or real animation-time measurements and a different objective from single-battle win rankings.

Source conflict: the older mechanics page says four turns after any charge or switch; the later
[9db table](https://9db.jp/pokemongo/data/24341) gives era-dependent values, and the
[Silph Arena discussion](https://www.reddit.com/r/TheSilphArena/comments/1vyspr1/these_days_how_many_turns_do_rockets_get_stunned/)
reports a different current manual-switch reading. Also [Bulbapedia's move page](https://bulbapedia.bulbagarden.net/wiki/Charged_Attack)
still says Rocket charged attacks always cancel fast damage, contrary to 9db's later-era slip-in
row. These are source conflicts, not resolved measurements; older internal notes were not changed.
