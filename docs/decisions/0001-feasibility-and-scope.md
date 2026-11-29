# Decision 0001: feasibility gate, one-class framing and staged application

Date: 2026-11-29. Status: accepted.

## Context
A review of the foundation documents found the safeguards sound but identified three gaps: nothing tested whether the Vermeer case is answerable with obtainable data; the case was framed as classification among named contemporaries although the alternative in the literature is an unidentified studio hand; and the application specification was far larger than the evidence it would have to display.

## Decisions
1. **Feasibility gate before the case.** Explicit stop rules for source-institution confounding, leave-one-institution-out, trivial baselines, an analogue task and sample adequacy. A failed gate is reported as a result.
2. **One-class framing.** The case asks whether challenge works are outliers relative to accepted Vermeers. Contemporaries validate the method only. The smallest attainable p-value is stated with every result.
3. **Analogue validation.** Add master-versus-studio groups with settled attributions, selected with art-historical review.
4. **Mandatory physical scale.** All features computed at a common pixels-per-millimetre; minimum scale per feature family.
5. **Period matching.** Each challenge work is compared with the full accepted corpus and a prespecified period-matched subset.
6. **One confirmatory analysis.** A single prespecified feature set, model and decision language; everything else exploratory.
7. **Preregistration before unlock**, and a lock enforced in code.
8. **Staged application.** First release is a static viewer over computed results using institutional IIIF. Interactive laboratory later. User uploads deferred.
9. **Data.** Add Staatliche Museen zu Berlin as a source; target current Rijksmuseum data services; record photograph date and restoration state; complete a rights census before modelling.
10. **Licensing.** Documentation, manifests and schemas under CC BY 4.0; code remains Apache-2.0.

## Consequences
The Vermeer case may be declared infeasible with open data. The roadmap is reordered so that this is discovered before application work begins. The first code in the repository is the manifest schema, the challenge lock and the scale utility.

## Open items
- Numerical thresholds for the gate (to be fixed at preregistration).
- Choice of analogue groups.
- ORCID for the named author in CITATION.cff.
