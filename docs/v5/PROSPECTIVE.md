# Prospective test of the locked v5 rules · plan written before any read

This plan was committed on 22 December 2026, before Patram read any page of this cohort.

- **System.** v4 and v5 exactly as hashed in [locked.sha256](locked.sha256), on the same reads. No rule, prompt or threshold will change after seeing a result.
- **Pages.** The cohort in [cohort.sha256](cohort.sha256): 540 Indian and 540 international synthetic pages, three related pages per invoice. Neither v4 nor v5 was developed on them. The generators and layout families were used before, so this tests new content and not new layouts.
- **Order.** [prospective-order.txt](prospective-order.txt) alternates the two populations in manifest order, which is sorted by file hash and carries no information about the answer.
- **Stopping.** Pages are read in that order on one Modal L4 until all 1,080 are read or the owner's spending limit is reached. Only cost can stop the run. Answer keys stay closed until reading has ended.
- **Pages skipped by a per-run call limit** go back to the front of the queue. If the run stops with some still unread, their number is reported.
- **Backend.** The locked command expects local CUDA. Reads will instead use the same `PatramReader`, prompts and weights revision inside Modal, then the locked code decides from those reads offline.
- **Report.** For each population separately: accepts, wrong accepts, reviews, abstentions, coverage, silent error with 95% intervals by page and by source invoice, and paired v4 to v5 changes. Every wrong accept is listed. A partial run is labelled partial.

**Primary question.** Does v5 raise coverage over v4 without adding wrong accepts?
