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
