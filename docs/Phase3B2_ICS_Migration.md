# Phase 3B.2 — ICS identifier migration decision

**Status: IMPLEMENTATION PARTIAL; historical subscriber migration not authorized.**

The legacy fast-trigger exporter used randomized Python `hash()`.
The revised exporter uses deterministic SHA-256-derived identifiers for newly
generated watch events. This prevents further process-dependent identity
changes, but old published UIDs cannot be reliably reconstructed by choosing
a different hash seed. Original ICS archives and feed URLs must be preserved.

## Migration protocol (not yet executed)
1. Extract UID, immutable source event identity, DTSTART, sequence and status
   from every actually published legacy ICS archive.
2. Build an explicit old-UID -> canonical-UID mapping. Do not infer old IDs
   from display titles or probabilities alone.
3. Resolve existing subscribed-feed behavior; choose either preserving a
   known published UID for the same stable event or issuing a
   `STATUS:CANCELLED` record for the old UID before publishing its new UID.
4. For event splits and merges, retain identities only when the canonical
   underlying event truly continues. Log every new or retired identity.
5. Validate Google Calendar, Apple Calendar and Outlook round trips on test
   feeds before migrating any live subscription.
6. Re-run with different `PYTHONHASHSEED`, locales, TZ and independent
   processes. Compare sorted sets of UIDs and event properties.
7. Preserve exact old archives and a rollback mapping.

No subscribed calendar has been migrated by this research PR.

## Identity policy and unresolved collisions

Preserve a published UID for a verified continuing occurrence, including time
or attribution corrections; increment SEQUENCE when publishing a revision.
For splits, explicitly designate a continuing occurrence or retire the old UID
and assign new ones. For merges, retain at most one verified continuing UID;
retire all others. Removed events require cancellation records and client tests.
Never infer continuity from a title alone. Equivalent UTC instants must compare
equal in any future canonical identity registry.

The master/moon exporter currently assigns duplicate suffixes in input order,
and hashes boundaries in stored identities. Changing that scheme without a
published-UID registry could orphan subscriptions. Leave it unchanged pending
an archive-backed mapping. Fast-trigger identity currently includes item text;
reattribution therefore needs explicit continuity mapping. No live migration
or client round-trip has been executed.

The read-only inventory job records tracked archive hashes, duplicate UIDs and
exporter source locations. The historical 29 gold / 23 silver counts still
require original generated inputs and independent legacy-seed reproduction.

## Archive recovery and reproduction, 2026-12-16 (Workstream E)
Published fast-trigger ICS files were tracked in git until 889dba6 (27 Nov 2026) removed them. Recovered archives: gold 72f32db (10 events, UID `fast-DATE-N`), gold f1b7d61 (10 events, `fast-gold-DATE-N`; all 10 UIDs differ from 72f32db for identical date and summary), silver f1b7d61 (23 events). Full refreshes in disposable checkouts regenerated 29 gold and 23 silver events at baseline 78a23a3 and at the candidate. Date, item and summary are identical on both sides (29/29 and 23/23).

Using the regenerated item texts as input (`tools/phase3b2_ics_continuity.py`, local):
- The legacy formula `abs(hash(item)) % 10**6` changes in 29/29 gold and 23/23 silver events between two fresh processes (PYTHONHASHSEED 1 and 137). This reproduces the 29/23 instability at the level of the real inputs, not only for one expression.
- The candidate SHA-256 identifier changes in 0 events, and the candidate files' UIDs equal the recomputed values 52/52.

Continuity of the archived published events to the candidate, keyed on metal, DTSTART and item text: 33 rows continue (all 23 silver and 5 gold in each archive version). 10 rows (5 distinct gold events, each in both archive versions) have no candidate match. Their item text changed before Phase 3B.2: the 9 Dec karaka rules entered the watch-window text, and two dates no longer occur. The mapping is in [phase3b2_ics_continuity.json](phase3b2_ics_continuity.json).

Under the identity policy above, every archived legacy UID is already unreproducible: the original process seeds were random. Migration therefore means publishing the candidate UIDs and sending `STATUS:CANCELLED` for each archived UID. Both steps are deferred until a live feed is confirmed and Google, Apple and Outlook round trips have been tested. No feed was found in the repository (the files were last published 22 Nov and deleted 27 Nov). Status: identity reproduction PASS (self-assessed); live migration not executed and not authorized.


## Decision, 17 Dec 2026

User decision: the 2027 master calendar keeps content-hash UIDs (`sha1(rule ids + start + end)[:16]`). A UID therefore identifies one event at one time; when corrected boundaries move an event, it gets a new UID. On this fix 958 UIDs are unchanged and 1,340 are new (1,337 shifted events and 3 new D9 fragments); all 2,298 are unique (`tests/test_audit_calendar_2027.py`). These counts compare with a baseline rebuild (2,295 events; 1,337 baseline UIDs retired). The copy currently published on main (`reports/calendar_2027_NY_master.ics`, 2,211 events, built before the karaka rules) shares 955 UIDs with the new file. No live feed exists, so there is no client migration to run. Anyone who imported the earlier file should delete it and import the new one rather than merge, or the 1,337 old entries remain beside their replacements. The fast-trigger gold and silver files keep the stable SHA-256 identifiers introduced in this phase.
