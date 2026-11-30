# Design rules and the reasons behind them

Every wording, colour and layout choice in the template rests on a reason a designer or brand team would accept. Keep
them when you adapt the pages. If a project has its own design system, its rules win, but keep the contrast, legibility
and wording rules.

| Choice | Reason |
|---|---|
| Atkinson Hyperlegible for text, JetBrains Mono for code | Designed by the Braille Institute so similar characters (I, l, 1, O, 0) cannot be mistaken; the mono face is made for long code reading |
| 17px text, 1.65 line height, lines under about 75 characters | Comfortable reading length and spacing; long lines and tight leading slow reading and cause line skips |
| Soft off-white ground, blue-grey ink (about 13:1) | Less glare than pure black on white over a long read, still well above WCAG AA |
| One calm blue accent; no red | Blue reads as trust and focus. Red reads as error or danger and raises anxiety, which is wrong for a colleague's work |
| Amber only for real warnings, such as a call that writes data | A warning colour keeps its meaning only if it is rare |
| Done is green with a tick | Never colour alone, for colour-blind readers; visible progress motivates |
| Every text pair meets WCAG AA, light and dark | Legibility for everyone, in either theme |
| Numbered steps, chunks of 4 to 7 | People follow sequences well and hold about 4 to 7 items in working memory |
| Detail behind accordions and "fine to skip" lists | Progressive disclosure: skimmers see the essentials, readers can open the rest |
| One main action per view, nav fixed in place | Fewer choices are faster to act on (Hick's law); a constant nav keeps people oriented |
| Effort dots, never minutes or hours | Avoids time pressure and arguments over estimates; relative effort is enough to plan a sitting |
| Peer wording: "Worth a close look", "Mark as read", "Fine to skip" | Reviewers are colleagues, not students. No quizzes and no questions to answer |
| Each chart's heading states its finding; the source is cited under it | People read the heading first; the citation lets them check the number |
| Diagrams shrink only while text stays at least 12px, then scroll in their own box | A diagram whose text is a smudge is worse than one that scrolls |
| Before/after drawn in HTML, not Mermaid | It stays sharp and legible at any width, and stacks on a phone |
