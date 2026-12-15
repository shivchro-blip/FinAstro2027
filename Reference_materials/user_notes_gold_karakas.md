# User notes on gold: karakas and transit rules (received 9 Dec 2026, in the project chat)

Recorded verbatim:

> This is specifically rules for gold.
>
> Primary Karakas (significators) of Gold:
> Sun, Jupiter, and Mars.
>
> Bullish Rules (Favorable for Rising Gold Prices)
>
> 1. Transit Mars, Jupiter, or Sun in their own signs, exaltation signs, or friendly signs.
> 2. Transit Sun aspected by a benefic (especially Jupiter or Venus).
> 3. Transit Sun conjunct a benefic (Jupiter or Venus) in a friendly sign.
> 4. Transit Mars, Saturn, or Jupiter retrograde — effects strengthen when more than one is retrograde simultaneously.
> 5. Transit Rahu or Saturn in watery signs (Cancer, Scorpio, Pisces).
> 6. Transit Sun, Mars, or Jupiter in trine with Rahu, or conjunct Rahu in the same sign.
>
> Bearish Rules (Favorable for Falling or Suppressed Gold Prices)
>
> 1. Transit Sun, Jupiter, or Mars in their debilitation signs or inimical signs.
> 2. Transit Sun, Mars, or Jupiter aspected by malefics (Saturn or Ketu).
> 3. Transit Sun, Mars, or Jupiter conjunct a malefic (Saturn or Ketu) in any sign.
> 4. Transit Ketu in watery signs (Cancer, Scorpio, Pisces).
> 5. Transit Sun, Mars, or Jupiter in trine with Ketu, or conjunct Ketu in any sign.

Implemented in `finastro/pdfref/user_rules.py` (rules K-B1 … K-B6 and K-S1 … K-S5) and tested in
`tools/gold_karaka_rules.py`. How each sentence was made computable, and where it agrees or conflicts with
the earlier notes U1–U4, TA Section 34 and the 2026 document, is in that module's docstring and in each rule's
qualifications.
