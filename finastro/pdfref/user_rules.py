"""Gold rules supplied by the user (Reference_materials/user_notes_gold.md).

U1  Sun in a nakshatra ruled by Venus, Mercury or Jupiter    -> gold price rise
U2  Venus, Mercury, Jupiter or a waxing Moon conjunct or      -> gold price hike
    aspecting the Sun
U3  Sun in a nakshatra ruled by Saturn or Rahu                -> gold price fall
U4  Saturn or Rahu conjunct or aspecting the Sun              -> gold price crash

HOW THE WORDS WERE MADE COMPUTABLE
* Nakshatra lords: Vimshottari, as TA pp.47-48 print them. Venus: Bharani,
  Purva Phalguni, Purva Ashadha. Mercury: Ashlesha, Jyeshtha, Revati. Jupiter:
  Punarvasu, Vishakha, Purva Bhadrapada. Saturn: Pushya, Anuradha, Uttara
  Bhadrapada. Rahu: Ardra, Swati, Shatabhisha.
* "Conjunction" = the same sidereal sign (the books' usage for "together");
  the exact separation in degrees is printed in each event.
* "Aspect" = whole-sign graha drishti, the project convention
  (config valence.drishti): every planet 7th; Jupiter also 5th and 9th; Saturn
  also 3rd and 10th; Rahu 7th only (the "some schools" 5th/9th for Rahu is not
  used, as elsewhere in the project). Venus and Mercury never get more than
  ~47 / ~28 deg from the Sun, so for them only conjunction is possible. Rahu's
  7th aspect falls on Ketu's sign, so "Sun with Ketu" counts as Rahu's aspect.
* "Waxing Moon" = Shukla paksha (Moon-Sun elongation 0-180 deg). Its
  conjunction is the first ~2 days after the new moon; its 7th aspect is the
  days just before the full moon.

AGREEMENT AND CONFLICT WITH THE PDFs / 2026 DOCUMENT (shown on every event)
* Agrees with: TA S34 A10 for Bharani and Punarvasu (Venus/Jupiter
  nakshatras, gold rally); TA S34 B1 for Anuradha (Saturn nakshatra, gold
  falls).
* Conflicts with: TA S34 A10, which puts Pushya (a Saturn nakshatra) among the
  gold-RALLY stars and says the Sun there is "more Bullish if Aspected by
  Malefic" and bearish-neutral when aspected by a benefic; TA S34 A3 and the
  2026 document's gold-bullish #2, which make the Sun in Libra WITH or
  ASPECTED BY malefics (Saturn, Mars, Rahu) BULLISH for gold; TA S34 B1, which
  makes the Sun on Anuradha with a BENEFIC bearish.
"""
from __future__ import annotations

from .catalogue import RULES, Rule, SIGNCALC, NAKCALC, placed_facts
from .detect import NAK_LORD, aspects, windows

SRC = "User note (project chat, 20 Nov 2026; Reference_materials/user_notes_gold.md)"
CONFLICT_U13 = ("Conflict: TA p.155 S34 A10 lists Sun on Bharani, Krittika, Punarvasu and Pushya as gold-RALLY stars (Pushya is a Saturn nakshatra), "
                "'not aspected by Benefic - More Bullish if aspected by Malefic'; TA p.156 S34 B1: Sun on Anuradha (Saturn nakshatra) with or aspected by a benefic - gold can fall. Both sources are shown.")
CONFLICT_U24 = ("Conflict: TA p.154 S34 A3 and the 2026 document's gold-bullish #2 make the Sun in Libra with/aspected by malefics (Saturn, Mars, Rahu) BULLISH for gold, "
                "and TA S34 A10 says a malefic aspect makes the Sun's rally stars MORE bullish; TA S34 B1 makes a benefic with the Sun on Anuradha bearish. Both sources are shown.")
ASPECT_NOTE = ("Aspect = whole-sign graha drishti (Jupiter 5/7/9, Saturn 3/7/10, Rahu 7 - project convention; Rahu's 7th falls on Ketu's sign); "
               "conjunction = same sign. Venus and Mercury can only conjoin the Sun (they never get far enough to aspect it).")
GOLD_SUN = "Gold is ruled by the Sun (user note; TA S29 lists no gold sector, the PDFs' gold rules are mostly Sun placements)."


def _lord_is(lords):
    def p(s):
        lord = NAK_LORD[s["Sun"].nak_i]
        return lord in lords and f"Sun in {s['Sun'].nak} (lord {lord})"
    return p


def _contacts(group, waxing_moon):
    def p(s):
        hits = []
        for b in group:
            if s[b].sign_i == s["Sun"].sign_i:
                hits.append(f"{b} conjunct (same sign)")
            elif aspects(s, b, "Sun"):
                n = s.sign_dist(b, "Sun")
                hits.append(f"{b} aspects ({n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n, 'th') } from {b})")
        if waxing_moon and s.paksha == "Shukla":
            if s["Moon"].sign_i == s["Sun"].sign_i:
                hits.append("waxing Moon conjunct (same sign)")
            elif aspects(s, "Moon", "Sun"):
                hits.append("waxing Moon aspects (7th)")
        if "Rahu" in group and s["Ketu"].sign_i == s["Sun"].sign_i:
            hits.append("Rahu aspects via 7th (Sun with Ketu)")
        return "; ".join(dict.fromkeys(hits)) or False
    bodies = ("Sun", *group) + (("Moon",) if waxing_moon else ())
    p.boundaries = [lambda s, b=b: s[b].sign_i for b in bodies]
    if waxing_moon:
        p.boundaries.append(lambda s: s.paksha)
    return p


def _sep_facts(group):
    """Separation from the Sun at the window's start, for the event detail."""
    def f(s, w):
        from .engine import snapshot
        s0 = snapshot(w.start.replace(microsecond=0))
        return {"separation_from_Sun_at_start": ", ".join(
            f"{b} {abs(((s0[b].lon - s0['Sun'].lon + 180) % 360) - 180):.1f} deg" for b in group)}
    return f


def _rule(**kw):
    r = Rule(**kw)
    RULES.append(r)


_rule(id="user_u1_sun_in_venus_mercury_jupiter_nakshatra", title="Sun in a Venus, Mercury or Jupiter nakshatra (user note)",
      refs=(SRC,), verdict="Can trigger gold price rise (Bullish)", markets=("gold",),
      rule="Sun in Bharani, Purva Phalguni, Purva Ashadha (Venus), Ashlesha, Jyeshtha, Revati (Mercury), Punarvasu, Vishakha or Purva Bhadrapada (Jupiter).",
      calc=NAKCALC + " Lords per Vimshottari (TA pp.47-48).", detector=windows(_lord_is(("Venus", "Mercury", "Jupiter")), ("Sun",), placed_facts("Sun")),
      quals=(GOLD_SUN, CONFLICT_U13))
_rule(id="user_u2_sun_with_or_aspected_by_benefics", title="Venus, Mercury, Jupiter or waxing Moon with / aspecting the Sun (user note)",
      refs=(SRC,), verdict="Can trigger gold price hike (Bullish)", markets=("gold",),
      rule="Venus, Mercury or Jupiter in the Sun's sign or casting drishti on it, or the Moon doing so during Shukla paksha.",
      calc=SIGNCALC + " Waxing = Shukla paksha (elongation 0-180 deg). Window changes whenever the set of contacts changes.",
      detector=windows(_contacts(("Venus", "Mercury", "Jupiter"), True), ("Sun",), _sep_facts(("Venus", "Mercury", "Jupiter", "Moon"))),
      quals=(ASPECT_NOTE, CONFLICT_U24, "Mercury is never more than ~28 deg from the Sun, so it shares the Sun's sign for long stretches of the year."))
_rule(id="user_u3_sun_in_saturn_rahu_nakshatra", title="Sun in a Saturn or Rahu nakshatra (user note)",
      refs=(SRC,), verdict="Can trigger fall in gold prices (Bearish)", markets=("gold",),
      rule="Sun in Pushya, Anuradha, Uttara Bhadrapada (Saturn) or Ardra, Swati, Shatabhisha (Rahu).",
      calc=NAKCALC + " Lords per Vimshottari (TA pp.47-48).", detector=windows(_lord_is(("Saturn", "Rahu")), ("Sun",), placed_facts("Sun")),
      quals=(GOLD_SUN, CONFLICT_U13, "User note: 'fear, greed and market illusions are Rahu's territory'."))
_rule(id="user_u4_sun_with_or_aspected_by_saturn_rahu", title="Saturn or Rahu with / aspecting the Sun (user note)",
      refs=(SRC,), verdict="Can crash the gold price (Bearish)", markets=("gold",),
      rule="Saturn or Rahu in the Sun's sign or casting drishti on it (Rahu's 7th = Sun with Ketu).",
      calc=SIGNCALC + " Window changes whenever the set of contacts changes.",
      detector=windows(_contacts(("Saturn", "Rahu"), False), ("Sun",), _sep_facts(("Saturn", "Rahu", "Ketu"))),
      quals=(ASPECT_NOTE, CONFLICT_U24, "User note: 'fear, greed and market illusions are Rahu's territory'."))


def sun_state(s):
    """Combined state for the timeline view (the Moon left out: its contacts
    come and go every few days and are listed as their own rows)."""
    lord = NAK_LORD[s["Sun"].nak_i]
    rise, fall = [], []
    if lord in ("Venus", "Mercury", "Jupiter"):
        rise.append(f"Sun in {s['Sun'].nak} ({lord} nakshatra) [U1]")
    if lord in ("Saturn", "Rahu"):
        fall.append(f"Sun in {s['Sun'].nak} ({lord} nakshatra) [U3]")
    for b in ("Venus", "Mercury", "Jupiter"):
        if s[b].sign_i == s["Sun"].sign_i:
            rise.append(f"{b} with Sun [U2]")
        elif aspects(s, b, "Sun"):
            rise.append(f"{b} aspects Sun [U2]")
    for b in ("Saturn", "Rahu"):
        if s[b].sign_i == s["Sun"].sign_i:
            fall.append(f"{b} with Sun [U4]")
        elif aspects(s, b, "Sun"):
            fall.append(f"{b} aspects Sun [U4]")
    if s["Ketu"].sign_i == s["Sun"].sign_i:
        fall.append("Sun with Ketu = Rahu's 7th aspect [U4]")
    return (s["Sun"].nak, tuple(rise), tuple(fall))


# =============================================================== second gold note: the karakas (9 Dec 2026)
"""Gold rules supplied by the user on 9 Dec 2026 (Reference_materials/user_notes_gold_karakas.md).
Karakas of gold: Sun, Jupiter, Mars.

K-B1  Mars, Jupiter or Sun in own, exaltation or friendly sign            -> bullish
K-B2  Sun aspected by a benefic (especially Jupiter or Venus)            -> bullish
K-B3  Sun conjunct Jupiter or Venus in a friendly sign                   -> bullish
K-B4  Mars, Saturn or Jupiter retrograde (stronger with more than one)   -> bullish
K-B5  Rahu or Saturn in a watery sign (Cancer, Scorpio, Pisces)          -> bullish
K-B6  Sun, Mars or Jupiter in trine with Rahu, or conjunct Rahu          -> bullish
K-S1  Sun, Jupiter or Mars in debilitation or an inimical sign           -> bearish
K-S2  Sun, Mars or Jupiter aspected by Saturn or Ketu                    -> bearish
K-S3  Sun, Mars or Jupiter conjunct Saturn or Ketu                       -> bearish
K-S4  Ketu in a watery sign                                              -> bearish
K-S5  Sun, Mars or Jupiter in trine with Ketu, or conjunct Ketu          -> bearish

HOW THE WORDS WERE MADE COMPUTABLE
* Own / exaltation / debilitation: the project's dignity table (config dignity; finastro.ephem.dignity_states):
  Sun own Leo, exalted Aries, debilitated Libra; Mars own Aries and Scorpio, exalted Capricorn, debilitated
  Cancer; Jupiter own Sagittarius and Pisces, exalted Cancer, debilitated Capricorn.
* Friendly / inimical sign: the sign's lord is a natural (naisargika) friend / enemy of the planet, BPHS Ch.3:
  Sun - friends Moon, Mars, Jupiter; enemies Venus, Saturn; Mercury neutral.
  Mars - friends Sun, Moon, Jupiter; enemy Mercury; Venus, Saturn neutral.
  Jupiter - friends Sun, Moon, Mars; enemies Mercury, Venus; Saturn neutral.
  Own and exaltation come first and debilitation overrides friendship (Mars in Cancer is debilitated, not in a
  friend's sign). Neutral signs count for neither rule.
* Aspect: whole-sign graha drishti, the project convention (every planet 7th; Mars 4/8, Jupiter 5/9, Saturn 3/10;
  Rahu 7th only; Ketu by conjunction only). So in K-B2 Venus (never more than ~47 deg from the Sun) cannot aspect
  it and the benefics that can are Jupiter (5/7/9) and the waxing Moon (7th); in K-S2 Ketu casts no aspect under
  the convention, so its part is the conjunction already in K-S3 and K-S2 is Saturn's 3/7/10.
* "Friendly sign" in K-B3 is read as friendly to the Sun (or the Sun's own / exaltation sign): the Sun and
  Jupiter or Venus share a sign whose lord is the Sun's friend, or Leo or Aries.
* Trine: the 5th or 9th sign (whole sign). Conjunct: the same sidereal sign.
* K-B4 counts the retrograde planets among Mars, Saturn and Jupiter; the window carries the count.

AGREEMENT AND CONFLICT (shown on every rule)
* Agrees with TA S34 A1 / S24 #6 (Mars retrograde: gold bullish), TA S34 A4 (Rahu and Mars together: gold rally),
  TA S34 A12 (Rahu in Cancer: gold rally) and the earlier note U4 for Saturn on the Sun (bearish).
* Conflicts with: the earlier note U4 ("Saturn or Rahu with / aspecting the Sun can crash gold": here the Sun with
  Rahu is bullish); TA S34 A3 and the 2026 document's gold-bullish #2 (the Sun in Libra - its debilitation - with
  malefics is BULLISH for gold); TA S34 B6 (Jupiter in Aries - a friend's sign - is bearish) and TA S34 B8
  (Jupiter in Sagittarius - its own sign - alone or with a benefic is bearish).
"""
SRC_K = "User note (project chat, 9 Dec 2026; Reference_materials/user_notes_gold_karakas.md)"
KARAKAS = ("Sun", "Mars", "Jupiter")
LORD = {"Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon", "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus",
        "Scorpio": "Mars", "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Saturn", "Pisces": "Jupiter"}
FRIENDS = {"Sun": ("Moon", "Mars", "Jupiter"), "Mars": ("Sun", "Moon", "Jupiter"), "Jupiter": ("Sun", "Moon", "Mars")}
ENEMIES = {"Sun": ("Venus", "Saturn"), "Mars": ("Mercury",), "Jupiter": ("Mercury", "Venus")}
WATERY = ("Cancer", "Scorpio", "Pisces")
FRIEND_NOTE = ("Friendly / inimical = the sign's lord is a natural friend / enemy (BPHS Ch.3): Sun - friends Moon, Mars, Jupiter, enemies Venus, Saturn; "
               "Mars - friends Sun, Moon, Jupiter, enemy Mercury; Jupiter - friends Sun, Moon, Mars, enemies Mercury, Venus. Own and exaltation come first; "
               "debilitation overrides friendship; neutral signs count for neither.")
ASPECT_NOTE_K = ("Aspect = whole-sign graha drishti (Mars 4/7/8, Jupiter 5/7/9, Saturn 3/7/10, Rahu 7, Ketu none - project convention); conjunction = same sign; "
                 "trine = 5th or 9th sign.")
CONFLICT_DIGNITY = ("Conflict: TA p.154 S34 A3 and the 2026 document's gold-bullish #2 make the Sun in Libra (its debilitation) with malefics BULLISH for gold; "
                    "TA p.156 S34 B6 makes Jupiter in Aries (a friend's sign) bearish and S34 B8 Jupiter in Sagittarius (its own sign) alone or with a benefic bearish.")
CONFLICT_RAHU = ("Conflict: the earlier user note U4 (20 Nov 2026) says Saturn or Rahu with / aspecting the Sun can crash gold; this note makes the Sun with Rahu bullish "
                 "and puts Ketu, not Rahu, among the bearish contacts. Both notes are kept and scored.")


def sign_state(s, b):
    """'own' / 'exalted' / 'friend' / 'debilitated' / 'enemy' / 'neutral' for a karaka in its sign."""
    from ..ephem import dignity_states
    sign = s[b].sign
    st = dignity_states(b, sign) or []
    if "own" in st or "exalted" in st:
        return "exalted" if "exalted" in st else "own"
    if "debilitated" in st:
        return "debilitated"
    lord = LORD[sign]
    if lord in FRIENDS[b]:
        return "friend"
    if lord in ENEMIES[b]:
        return "enemy"
    return "neutral"


def _k_dignity(good):
    def p(s):
        hits = [f"{b} in {s[b].sign} ({sign_state(s, b)})" for b in KARAKAS
                if (sign_state(s, b) in ("own", "exalted", "friend")) == good and sign_state(s, b) != "neutral"]
        return "; ".join(hits) or False
    return p


def _k_sun_benefic_aspect(s):
    hits = []
    if s["Jupiter"].sign_i != s["Sun"].sign_i and aspects(s, "Jupiter", "Sun"):
        hits.append(f"Jupiter aspects the Sun ({s.sign_dist('Jupiter', 'Sun')}th from Jupiter)")
    if s.paksha == "Shukla" and s["Moon"].sign_i != s["Sun"].sign_i and aspects(s, "Moon", "Sun"):
        hits.append("waxing Moon aspects the Sun (7th)")
    return "; ".join(hits) or False


def _k_sun_benefic_friendly(s):
    st = sign_state(s, "Sun")
    if st not in ("own", "exalted", "friend"):
        return False
    with_ = [b for b in ("Jupiter", "Venus") if s[b].sign_i == s["Sun"].sign_i]
    return f"{' and '.join(with_)} with the Sun in {s['Sun'].sign} ({st} for the Sun)" if with_ else False


def _k_retro(s):
    r = [b for b in ("Mars", "Saturn", "Jupiter") if s[b].retro]
    return f"{len(r)} retrograde: {', '.join(r)}" if r else False


def _k_in_watery(bodies):
    def p(s):
        r = [f"{b} in {s[b].sign}" for b in bodies if s[b].sign in WATERY]
        return "; ".join(r) or False
    return p


def _k_contact(malefics, how):
    """how: 'aspect' (drishti from another sign), 'conjunct', or 'trine_or_conjunct' (5th/9th sign or same sign)."""
    def p(s):
        hits = []
        for k in KARAKAS:
            for m in malefics:
                same = s[m].sign_i == s[k].sign_i
                if how == "conjunct" and same:
                    hits.append(f"{k} with {m} in {s[k].sign}")
                elif how == "aspect" and not same and aspects(s, m, k):
                    hits.append(f"{m} aspects {k} ({s.sign_dist(m, k)}th from {m})")
                elif how == "trine_or_conjunct":
                    n = s.sign_dist(m, k)
                    if same:
                        hits.append(f"{k} with {m} in {s[k].sign}")
                    elif n in (5, 9):
                        hits.append(f"{k} {n}th from {m} (trine)")
        return "; ".join(hits) or False
    return p


for _id, _title, _verdict, _rule_txt, _pred, _bodies, _quals in (
    ("user_k_b1_karaka_good_sign", "Sun, Mars or Jupiter in own, exaltation or friendly sign (user note, karakas)", "Favourable for rising gold prices (Bullish)",
     "Sun, Mars or Jupiter (the karakas of gold) in its own sign, exaltation sign or a friend's sign.", _k_dignity(True), KARAKAS, (FRIEND_NOTE, CONFLICT_DIGNITY)),
    ("user_k_b2_sun_aspected_by_benefic", "Sun aspected by a benefic: Jupiter or the waxing Moon (user note, karakas)", "Favourable for rising gold prices (Bullish)",
     "Jupiter (5th/7th/9th) or the waxing Moon (7th) aspecting the Sun from another sign; Venus can never aspect the Sun.", _k_sun_benefic_aspect, ("Sun", "Jupiter", "Moon"),
     (ASPECT_NOTE_K, "Overlaps the earlier note U2 (benefics with / aspecting the Sun), which also counts conjunctions and Mercury.")),
    ("user_k_b3_sun_with_benefic_friendly_sign", "Sun with Jupiter or Venus in a sign friendly to the Sun (user note, karakas)", "Favourable for rising gold prices (Bullish)",
     "Jupiter or Venus in the Sun's sign, where that sign is the Sun's own, exaltation or a friend's sign.", _k_sun_benefic_friendly, ("Sun", "Jupiter", "Venus"),
     (FRIEND_NOTE, "Overlaps U2's conjunction part, with the added friendly-sign condition.")),
    ("user_k_b4_mars_saturn_jupiter_retrograde", "Mars, Saturn or Jupiter retrograde (user note, karakas)", "Favourable for rising gold prices; stronger when more than one (Bullish)",
     "Any of Mars, Saturn or Jupiter retrograde; the window carries how many.", _k_retro, ("Mars", "Saturn", "Jupiter"),
     ("Agrees with TA S34 A1 / S24 #6 (Mars retrograde: gold bullish).",)),
    ("user_k_b5_rahu_or_saturn_watery", "Rahu or Saturn in a watery sign (user note, karakas)", "Favourable for rising gold prices (Bullish)",
     "Rahu or Saturn in Cancer, Scorpio or Pisces.", _k_in_watery(("Rahu", "Saturn")), ("Rahu", "Saturn"),
     ("Agrees with TA S34 A12 (Rahu in Cancer without a benefic: gold rally).",)),
    ("user_k_b6_karaka_trine_or_with_rahu", "Sun, Mars or Jupiter in trine with or conjunct Rahu (user note, karakas)", "Favourable for rising gold prices (Bullish)",
     "Sun, Mars or Jupiter in the 5th or 9th sign from Rahu, or in Rahu's sign.", _k_contact(("Rahu",), "trine_or_conjunct"), KARAKAS + ("Rahu",),
     (ASPECT_NOTE_K, CONFLICT_RAHU, "Agrees with TA S34 A4 (Rahu and Mars together: gold rally).")),
    ("user_k_s1_karaka_bad_sign", "Sun, Jupiter or Mars in debilitation or an inimical sign (user note, karakas)", "Favourable for falling or suppressed gold prices (Bearish)",
     "Sun, Mars or Jupiter in its debilitation sign or an enemy's sign.", _k_dignity(False), KARAKAS, (FRIEND_NOTE, CONFLICT_DIGNITY)),
    ("user_k_s2_karaka_aspected_by_saturn_ketu", "Sun, Mars or Jupiter aspected by Saturn or Ketu (user note, karakas)", "Favourable for falling or suppressed gold prices (Bearish)",
     "Saturn (3rd/7th/10th) aspecting the Sun, Mars or Jupiter from another sign; Ketu casts no aspect under the project convention.", _k_contact(("Saturn", "Ketu"), "aspect"),
     KARAKAS + ("Saturn",), (ASPECT_NOTE_K, "Agrees with U4 for Saturn on the Sun.")),
    ("user_k_s3_karaka_with_saturn_ketu", "Sun, Mars or Jupiter conjunct Saturn or Ketu (user note, karakas)", "Favourable for falling or suppressed gold prices (Bearish)",
     "Saturn or Ketu in the sign of the Sun, Mars or Jupiter.", _k_contact(("Saturn", "Ketu"), "conjunct"), KARAKAS + ("Saturn", "Ketu"),
     (ASPECT_NOTE_K, CONFLICT_RAHU)),
    ("user_k_s4_ketu_watery", "Ketu in a watery sign (user note, karakas)", "Favourable for falling or suppressed gold prices (Bearish)",
     "Ketu in Cancer, Scorpio or Pisces.", _k_in_watery(("Ketu",)), ("Ketu",), ("Ketu in a watery sign means Rahu in an earthy one, so K-S4 and the Rahu half of K-B5 never overlap.",)),
    ("user_k_s5_karaka_trine_or_with_ketu", "Sun, Mars or Jupiter in trine with or conjunct Ketu (user note, karakas)", "Favourable for falling or suppressed gold prices (Bearish)",
     "Sun, Mars or Jupiter in the 5th or 9th sign from Ketu, or in Ketu's sign.", _k_contact(("Ketu",), "trine_or_conjunct"), KARAKAS + ("Ketu",),
     (ASPECT_NOTE_K, CONFLICT_RAHU)),
):
    _rule(id=_id, title=_title, refs=(SRC_K,), verdict=_verdict, markets=("gold",), rule=_rule_txt, calc=SIGNCALC + " Window changes whenever the set of planets meeting it changes.",
          detector=windows(_pred, _bodies, None), quals=("Karakas of gold: Sun, Jupiter, Mars (user note, 9 Dec 2026).",) + tuple(_quals))
