# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.3.1] - 2026-12-05

### Fixed

- The plain-language summary requirement (Joint Rule 1C (2)) no longer applies to
  hearings held before the joint rules were adopted on June 26, 2025. Hearing
  notice and vote posting already exempted events before that date; the summary
  rule, adopted with them, did not, so a bill heard in spring 2025 with no summary
  on the website was judged Unmet under a rule not yet in force. Such a summary is
  now Met as exempt, with the adoption date shown as its own step. In the
  December 5 data, 206 referrals on 206 bills move from Unmet to Met, and 30
  referrals (on 30 bills) become Compliant from Non-Compliant; another 2,282
  summaries already Met for pre-adoption hearings now say exempt. Ruleset
  version 13.

## [2.3.0] - 2026-12-04

### Fixed

- A House bill before a joint committee that has not yet been heard is no longer
  due by the third Wednesday in March of the second annual session (March 18,
  2026). House Rule 27 deadline runs from the hearing and a matter heard
  after the third Wednesday of December is due 60 days after it is heard or by
  the March date, whichever is later, so the March date does not bar a matter
  still to be heard. Such a matter is now due by the final day of the General
  Court unless a hearing sets an earlier date. Bills referred after the March
  date had been judged late from the day they were referred. In the December 4
  data, 316 referrals on 313 bills move from Unmet to Met or Provisional, and
  203 bills are no longer Non-Compliant.
- The plain-language summary requirement now cites Joint Rule 1C (2), where it is
  found. It was cited as Joint Rule 1B, which requires a hearing on each matter: the
  rule text loader missed the "1C (1)." heading and read all of Joint Rule 1C as part
  of 1B. The quoted rule text was already correct and no classifications change.
- A committee's recommendation that an order or resolution "ought to be adopted"
  (or "ought not to be adopted") is now recognized as its final report. Such a
  report, as on S3032 before the Joint Committee on Rules, was read as an
  unknown action, and the matter judged as never reported. "Committee
  recommended bill ought to pass and referred to …", as on H4340 before Health
  Care Financing, is now read as a report and a referral, not as a discharge.
  Where such a row refers the bill to the committee already holding it, as on
  H846 and H76 before House Ways and Means, it neither ends nor reopens that
  committee's tenure; the committee's own report that follows closes it. Bill
  histories are re-extracted (extractor version 12).

### Changed

- Report-out deadlines are now capped at the final day of the General Court
  (January 5, 2027 for the 194th), the eve of the next one convening. A late
  referral's 60 days or an extension could compute a later date, but a matter
  not reported by then never will be. The derivation shows the cap as its own
  step. No classifications change, the due dates shown for those
  matters just move earlier.
- The committees on Rules of the two branches, acting concurrently, no longer
  owe a posted roll call. Joint Rule 1D binds joint standing committees, special
  joint committees and joint special committees; the Rules committees are none of
  these, and the joint rules that do bind them (Joint Rules 10 and 30) name them
  beside joint committees, as 1D does not. Their report-out deadline under Joint
  Rule 10 still applies. In the December 4 data, 74 referrals lose an Unmet
  vote requirement and, with the report fix above, 89 of the committee's 139
  Non-Compliant referrals become Compliant. Ruleset version 12.

## [2.2.1] - 2026-12-01

### Fixed

- A committee's recommendation that a matter be placed on file is now recognized
  as its final report. Such referrals were judged Provisional, as if no report
  had been made. The chamber's own "Placed on file" is still not treated as a
  report. Bill histories are re-extracted (extractor version 11).

## [2.2.0] - 2026-11-24

### Fixed

- A bill that a committee lists only because it accompanied a study order or new
  draft the committee held, as many bills before the House and Senate Rules
  committees did, is no longer judged Provisional with no referral found. It is now
  shown as "No applicable requirements", with a link to the order or draft, which
  is checked in its place. Site bundles name that document in a new `carried_by`
  field.
- A referral to "the committee on Rules of the two branches, acting concurrently"
  is now attributed to the Joint Committee on Rules (J40) rather than House Rules,
  and the plural "committees on Rules of the two branches" is now recognized as a
  referral at all. Bill histories are re-extracted (extractor version 9).
- A new draft substituted on the Senate floor for a bill ordered to a third
  reading is no longer judged Provisional with no referral found under the Senate
  Committee on Bills in the Third Reading. The committee held only the bill it
  replaced, which is linked and checked instead.
- Referrals worded "the House committee on …" or "the temporary committee on …",
  and two misspelled committee names, are now recognized. Bill histories are
  re-extracted (extractor version 10).
- Referrals to the retired Joint Committee on Elder Affairs are now recognized,
  as those to the retired Joint Committee on Agriculture already were.

### Changed

- Committee votes taken before the posting rule took effect are exempt, as
  hearings announced before the joint rules already were: House votes before
  February 25, 2025 (the House rules) and joint committee votes before June 26,
  2025 (the joint rules). Ruleset version 10.
- Where the legislative record itself leaves out how a bill came before a
  committee, a gap reviewed by hand, the referral is shown as "No applicable
  requirements" with a note explaining what the record omits. Site bundles carry
  the new `record_incomplete` reason and a `note` field. One referral the history
  omits, but that the committee's recorded vote demonstrates, is now judged.

## [2.1.0] - 2026-11-23

### Added

- Referrals that owe nothing under the tracked rules are now reported as "No
  applicable requirements", with why: no tracked rule applies (as with the committees
  on Bills in the Third Reading), or nothing is owed until the committee reports (as
  with an open House referral, which owes a posted vote once reported). They have no
  label and count toward no total; site bundles carry them in a new
  `no_requirements` section, and the browser runner lists them under their own
  filter. Previously these referrals were left out.

### Changed

- Reporting extensions on Senate bills in joint committees now count when the Senate
  orders them before the deadline has passed (Joint Rule 30).
- Hearing notice is now judged once per hearing on the announcement that set its
  date (ruleset s194 v8).
- The House Committee on Bills in the Third Reading is no longer checked for posted
  votes. It examines and corrects bills ordered to a third reading (House Rule 22) and
  takes no vote on them for House Rule 17B to record (ruleset s194 v9).

### Fixed

- A committee whose referrals all owed nothing now still gets a report and a site
  bundle. Previously its last published results were never replaced.
- A bill ordered to a third reading is now tracked as referred to that chamber's
  committee on Bills in the Third Reading (House Rule 22, Senate Rule 33), until it is
  read third or the committee's report is accepted. Previously only an explicit
  "Referred to the committee on Bills in the Third Reading" counted, which the
  histories rarely record; most bills listed by those committees were judged
  Provisional with no referral found.
- A committee vote posted on the bill that reported another in part, as with
  "Reported, in part, by H4000" or "Reported on a part of H4931", now counts for the
  bill reported. Previously only the bill's own Committee Vote tab and bills it
  accompanied were searched; these bills were judged to have no posted vote.
- A bill recommitted to a committee that had already reported on it is now tracked as a
  new referral to that committee. Previously the recommittal was not recognized.
- A hearing announced again for the same date, as the Legislature's site does when it
  adjusts an end time, no longer restarts the notice clock. Previously the repeat was
  judged as a new hearing date with a day or two of notice.
- A correction to a hearing posted after the bill moved to another committee now stays
  with the committee that held the hearing. Previously the next committee was charged
  with a hearing it never held with negative days of notice.

## [2.0.1] - 2026-11-22

### Changed

- The House Committee on Rules is no longer checked for hearing notice. House Rule 7B
  exempts it from the notice provisions of House Rule 17A.
- Ruleset s194, version 7.

### Fixed

- Committees that hold no hearings, such as the House Committee on Rules, can now have
  their vote records judged. Previously their empty hearings list was not recorded,
  and the search for a vote record never counted as complete. Bills those committees
  reported stayed Provisional indefinitely, even when no vote record was ever posted.
  Such bills may now move from "Provisional" to "Non-Compliant" under House Rule 17B.
- A bill history entry that lists extra procedural steps before the final referral, such
  as "rules suspended, question divided (on motion of ...), and referred (on motion of ...)
  to the committee on ...", is now read as a referral to that last committee.
- A bill history entry reading "Reported date extended to ..." is now read as a
  reporting deadline extension. Previously it was read as the committee reporting
  the bill; the extension date was taken as the report date. Affected bills may
  move from "Non-Compliant" to "Provisional" or "Compliant".
- A bill history entry reading "Reporting date extended until ..." is now read as a
  reporting deadline extension. Previously it was not recognized, and the bill was
  judged against its original deadline.

## [2.0.0] - 2026-11-19

### Added

- Findings can be published to the Tracker website. Each committee's latest results are
  uploaded together and appear on the site at the same moment.
- These release notes are published on the Tracker website alongside the findings.
- Vote records and bill summaries that a committee posts on its Documents tab, such as
  poll results, now count as posted. Several committees publish their votes only there.
- Checks each bill referred to a committee in the 194th General Court against four
  requirements: reporting by the deadline (Joint Rule 10, House Rule 27), announcing
  hearings in advance (Joint Rule 1D, Senate Rule 12, House Rule 17A), posting a
  plain-language summary (Joint Rule 1B), and posting committee votes (Joint Rule 1D,
  House Rule 17B).
- Ruleset s194, version 5.
- Every finding cites the verbatim rule text it was judged against and the evidence
  found on malegislature.gov.
- Findings judged against an older version of a rule's text are flagged.
- A per-committee audit report showing how each finding was derived.
- Checks can now cover every committee of one chamber at once: every joint committee,
  every House committee, or every Senate committee.

### Changed

- Whether a summary or vote record was posted on time is now judged by the date
  malegislature.gov lists it as posted, when the site shows one, rather than the date
  the file was created. That is when the public could first see it. If the same
  document appeared earlier elsewhere on the site, the earlier date counts.
- Ruleset s194, version 6.

### Fixed

- Committee vote records attached to a hearing now count as posted votes. Previously
  they were mistaken for the bill's summary, which could show a summary as posted when
  it was not.


## [1.4.7] - 2026-06-08

### Fixed
- Bill history table reporting date extensions will no longer be factored in for Senate bills in Joint committees. This may cause some bills to drop from "Provisional" to "Non-Compliant" if the original deadline passed and compliance requirements were still unmet.


## [1.4.6] - 2026-05-24

### Added
- Extended the accompanied-bill traversal pattern (used to recover votes and committee summaries packaged with a related bill) to also follow "Accompanied a new draft, see H/Sxxx" cross-references, in addition to the existing study order traversal.
- Parsers which traverse bill pages to find documentation may now execute a sub-search with the other available parser types to find matching bill patterns corresponding with the origin committee.
- Bills whose hearing action carries no committee name (typically "Resolves" and cross-branch bills that were never explicitly referred) will now have their hearing date recovered when the bill had only a single committee tenure and no other committee has a labelled hearing. Previously these resolved as "no hearing scheduled" and were left as Provisional, or in rare cases, Non-Compliant if other compliance-gating factors were present.


## [1.4.5] - 2026-05-23

### Added
- In cases where a bill is accompanied by a study order and the study order's Committee Summary tab contains a summary file specifically for that bill (identified by bill ID in the document row), the parser will now retrieve and extract that document as the bill's committee summary.

### Fixed
- Corrected a display-only bug introduced with a recent caching system upgrade that caused the "Top Movers" dashboard widget to superficially report thousands of "newly discovered" bills each night. (No actual compliance determinations were affected; this was purely a visual bug isolated to that one widget.)


## [1.4.4] - 2026-05-18

### Fixed
- Senate bills in Joint Committees that receive a study order before any hearing is held are now correctly evaluated for deadline compliance rather than being classified as Provisional. Previously, the absence of a hearing date caused these bills to fall through to an early-exit Provisional path, even though referral -> study order is a complete terminal disposition under Joint Rule 10.


## [1.4.3] - 2026-05-12

### Fixed
- Added logic to differentiate between "discharged *from*" and "discharged *to*" in bill action timelines, rather than always assuming the former.
- In cases where two sets of votes are present in the same "Committee Vote" tab, the vote parser will now traverse both sets to detect a vote posting for the current committee being processsed.
- Addressed a compound pattern regex issue (reported, referred, reported, referred) which prevented the final action from superseding all previous actions.


## [1.4.2] - 2026-04-16

### Fixed

- Corrected an issue where scraping on-page bill summaries would no longer properly render the summary as posted, which broke regular detection.
- Improved on-page vote detection for cases where the underlying format looks slightly different than usual.


## [1.4.1] - 2026-04-02

### Fixed
- Days of the week in dates for which there is no comma after the day of the week, as in "Friday April 3, 2026" (as opposed to "Friday**,** April 3, 2026") will now be properly extracted from bill timelines.


## [1.4.0] - 2026-02-18

### Changed
- The presence of a single vote for a bill will no longer automatically count towards compliance for all committees that handled it. That behavior will only persist in the event the committee cannot be extracted from the vote content. Instead, the vote tracker will attempt to match only the committee that posted the vote to the committee being analyzed.


## [1.3.2] - 2026-02-11

### Added
- In cases where a bill does not have a vote posted, but it accompanied a study order, and the corresponding bill page does have a vote posted, the parser will traverse the latter bill page to search for vote postings.


## [1.3.1] - 2026-01-09

### Added
- Expanded the title formats the vote document parser will use to find valid vote packets in hearing "Documents" tabs, allowing for increased vote packet detection accuracy where applicable.


## [1.3.0] - 2025-12-23

### Changed
- Senate-origin bills in joint committees now begin the report-out countdown at the referral date, per Joint Rule 10, even when no hearing date has been announced yet.
- Senate deadlines have been formally computed and encoded in the ruleset engine for the current session in accordance with Joint Rule 10.


## [1.2.2] - 2025-12-13

### Added
- New logic for differentiating between "hearing announced", "hearing rescheduled", "hearing time changed", and "hearing location changed" with sub-conditions for evaluating a bill's chain of custody within a committee tenure window.

### Changed
- Clerical timeline updates (such as retroactive end-time adjustments to reflect the record as it happened) will not count as hearing reannouncements that reset the hearing notice timer. Reschedules without original announcements will count as non-compliant.
- Per a functional reading of the Joint Rules, changes to the hearing location and/or time (but not the date) are allowed outside of a 72-hour window prior to the hearing; material changes to the format of a hearing within that window will count as non-compliant.


## [1.2.1] - 2025-12-07

### Changed
- The reason audit log for individual bill non-compliance will now list all valid non-compliance factors within the given deadline window, rather than just deal-breakers (such as hearing notice). This only affects display text, not compliance logic or user-facing presence checks.


## [1.2.0] - 2025-12-05

### Added
- New timeline engine for stricter report-out, hearing, and referral parsing.
- Smarter deadline compliance inference and calculation.
- Report-out compliance logic now bundles the reported-out date alongside the binary presence check, which will enrich datasets, unlock additional insights, and allow for future UI elements.
- Expanding report-out logic to be conscious of rules-based deadlines beyond basic 60/90 day compliance by incorporating October, December, January, and March deadlines as prescribed in Joint Rules for 2026 preparedness.
- Added support for vote date detection, allowing further compliance granularity checking (not yet counted for compliance)

### Deprecated
- Old bill action parser which handled report-outs, hearing announcements, and hearing date anchors.

### Fixed
- Carved out report-out deadline exception for the Joint Committee on Health Care Financing based on Joint Rule 19.


## [1.1.10] - 2025-11-21

### Changed
- Hearing notice compliance calculations will only revolve around announcements, rather than using known hearing dates as a fallback, to better align with the principle of citizens' being properly alerted of hearings.

### Fixed
- Improved reported-out parsing in cases where bills were reported out of many committees and heard multiple times (addressess some edge cases, but negligible overall impact on compliance percentage).
- Improved hearing notice assignments when bills have had multiple hearings and hearing reschedules.


## [1.1.9] - 2025-11-20

### Added
- I added a RULESET194.md file to the GitHub repo for plain-English auditiability of the current Session's ruleset. Binary compliance checks aren't subjective, but categorization of ambiguous or incomplete data demands a common, transparent rationale.

### Changed
- Reported-out logic didn't change, but the dictintion between "no action", "on-time action", "late action", and "date-uncertain action" did not properly propogate to the final non-compliance reasoning.
- Vote records embedded in bill page tabs will now link directly to the tab (as with summaries) rather than just to the bill page.

### Fixed
- Bills which have been reported out in the past but which are currently handled by a committee that has not yet posted a hearing may have misleadingly registered as "reported out" when technically they have not yet been acted upon by the current committee. Reflecting this on the dashboard is purely a visual change which doesn't impact compliance or violation count, but will more closely align with the intent of the tracker.


## [1.1.8] - 2025-11-19

### Added
- Votes can now be parsed from House and Senate Journal PDFs and attributed to the proper bills (may raise compliance in some cases).
- Self-tests rolled in for several document parsers to ensure functionality across updates.
- Created an internal "ruleset engine" module to improve algorithmic transparency, improve alignment with the Legislature ruleset, and track rules changes session-to-session.

### Changed
- "Hearing rescheduled" will now count as a hearing date even if "hearing scheduled" is not present (may boost compliance if a bill was previously marked as missing a hearing date, or it may drop compliance if all other requirements were met but the hearing is revealed to be non-compliant--see "Fixes").

### Fixed
- Bills which posted all requirements but never announced a hearing will be considered non-compliant with the notice gap requirement (may drop compliance for some committees).


## [1.1.7] - 2025-11-14

### Fixed
- Reported-out deadline tracking is now more aggressive, catching more instances of non-compliance. This may cause some committees to drop in compliance.


## [1.1.6] - 2025-11-13

### Added
- Caching for documentation to preserve historical Legislature records
- Legislative session tracking; will automatically reset for the 195th session and archive the 194th session data.
- Now tracking Senate with included Senate rules.

### Changed
- Tightened summary detection rules out of an abundance of caution (no change in compliance recorded)


## [1.1.5] - 2025-11-12

### Fixed
- Deduplicate bill lists when computing compliance deltas to better align the change percentage with that which is reported by the dashboard

### Added
- Retroactive deduplication for historical compliance deltas to correct percentage gains for accurate future trend analysis


## [1.1.4] - 2025-11-08

### Fixed
- Bills will not report a hearing notice number if they got reported out prior to a future committee's hearing (purely visual, no impact on compliance)


## [1.1.3] - 2025-11-06

### Added
- Implemented support for more date formats (e.g. 11/04/2025 vs. 11/4/2025 vs. 11-4-2025, etc.)

### Changed
- Bills which have announcements but aren't linked in a hearing docket yet will be considered "announced"
- Increased confidence level for on-page summaries with unusual formatting

### Fixed
- Tweaked user-facing language when a hearing gap was computed but a date was not listed


## [1.1.2] - 2025-11-05

### Added
- Fast-fail when Legislature document server is down
- Track votes in the trend analysis

### Changed
- Auto-generated analysis tweaked for grammar and verbosity
  
### Fixed
- Bills with hearings added not always updating compliance
- Trend percentage now absolute, rather than multiplicative


## [1.1.1] - 2025-10-31

### Fixed
- Streamlined auto-generated analysis blurb creation
- Reduced uncertainty in analysis and tracking


## [1.1.0] - 2025-10-30

### Added
- Day-by-day tracking of committees
- Auto-generated summary of new compliance developments
- Optional LLM-boosted analysis
- New API fields for daily tracking


## [1.0.0] - 2025-10-28

### Added
- Initial release of Beacon Hill Compliance Tracker
- Committee compliance tracking and monitoring
- Bill status collection from Massachusetts Legislature website
- Extension order tracking and management
- Hearing information collection
- Committee contact information gathering
- Automated compliance deadline calculations
- Document caching system for improved performance
- LLM-powered document parsing assistance
- Interactive and console-based review interfaces
- Comprehensive parser system for various document formats
- JSON export functionality for compliance reports
- Email notification system for compliance updates
- Version tracking and changelog system
- API endpoint for changelog distribution

### Security
- Implemented document content hashing for cache validation
- Added secure configuration management via YAML
