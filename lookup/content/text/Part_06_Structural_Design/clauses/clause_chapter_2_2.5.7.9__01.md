---
clause: "2.5.7.9"
title: "P-delta effects"
part: 6
chapter: "2"
chapter_title: "Loads on Buildings and Structures"
record_id: "bnbc:2020:p06:chapter:2:clause:2.5.7.9"
official_reference_id: "bnbc:2020:p06:chapter:2:clause:2.5.7.9"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 165
pdf_page_end: 166
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

2.5.7.9 P-delta effects
The P-delta effects on story shears and moments, the resulting member forces
and moments, and the story drifts induced by these effects are not required to
be considered if the stability coefficient θ( ) determined by the following
equation is not more than 0.10:
P 
 x
V h C
x sx d (6.2.48)
Where,
;(cid:27) 5 Total vertical design load at and above level (cid:28); where
computing ;(cid:27), no individual load factor need exceed 1.0
∆ 5 Design story drift occurring simultaneously with (cid:21)(cid:27)
(cid:21)(cid:27) 5 Storey shear force acting between levels (cid:28) and (cid:28)−1
ℎ(cid:26)(cid:27) 5 Storey height below level (cid:28)
(cid:30)(cid:31) 5 Deflection amplification factor given in Table 6.2.19
The stability coefficient g shall not exceed g\' (cid:27)determined as follows:
0.5
  0.25
max
C
d (6.2.49)
Where, c is the ratio of shear demand to shear capacity for the story between
levels (cid:28) and (cid:28)−1. This ratio is permitted to be conservatively taken as 1.0.
Where, the stability coefficient g is greater than 0.10 but less than or equal
to g\'(cid:27), the incremental factor related to P-delta effects on displacements and
member forces shall be determined by rational analysis. Alternatively, it is
1
permitted to multiply displacements and member forces by (1−g).
Where, g is greater than g\'(cid:27), the structure is potentially unstable and shall be
redesigned.
Where, the P-delta effect is included in an automated analysis, Eq. 6.2.49 shall
still be satisfied, however, the value of g computed from Eq. 6.2.48 using the
results of the P-delta analysis is permitted to be divided by (1+g) before
checking Eq. 6.2.49.
