---
clause: "2.5.12.3"
title: "Effective period and target displacement (NSA)"
part: 6
chapter: "2"
chapter_title: "Loads on Buildings and Structures"
record_id: "bnbc:2020:p06:chapter:2:clause:2.5.12.3"
official_reference_id: "bnbc:2020:p06:chapter:2:clause:2.5.12.3"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 175
pdf_page_end: 176
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

2.5.12.3 Effective period and target displacement (NSA)
A bilinear curve shall be fitted to the capacity curve, such that the first segment
of the bilinear curve coincides with the capacity curve at 60 percent of the
effective yield strength, the second segment coincides with the capacity curve at
the target displacement, and the area under the bilinear curve equals the area
under the capacity curve, between the origin and the target displacement. The
effective yield strength, (cid:21)H corresponds to the total applied lateral force at the
intersection of the two line segments. The effective yield displacement, (cid:23)H
corresponds to the control point displacement at the intersection of the two line
segments. The effective fundamental period, E< of the structure in the direction
under consideration shall be determined using Eq. 6.2.51 as follows:
V 
T T 1 1
e 1
V 
y y (6.2.51)
Where, (cid:21)1, (cid:23)1, and E1 are determined for the first increment of lateral load. The
target displacement of the control point, (cid:23)e shall be determined as follows:
2
T 
 C C S  e  g
T 0 1 a
2
(6.2.52)
Where, the spectral acceleration, S , is determined at the effective fundamental
a
period, T , using Eq. 6.2.34, g is the acceleration due to gravity. The coefficient C
e o
shall be calculated as :
n
w
i i
C  i1
o n
w 2 (6.2.53)
i i
i1
Where,
= the portion of the seismic weight, W, at level i, and
[(cid:11)
= the amplitude of the shape vector at level i.
k(cid:11)
Where the effective fundamental period, T , is greater than T (defined in Sec.
e C
2.5.4.3), the coefficient C shall be taken as 1.0. Otherwise, the value of the
1
coefficient C shall be calculated as follows:
1
1   R 1  T 
C  1 d s 
1  
R T
d  e  (6.2.54)
Where, R is given as follows:
d
S
R  a (6.2.55)
d
V W
y
