---
clause: "10.20.9.6"
title: "Column-beam moment ratio"
part: 6
chapter: "10"
chapter_title: "Steel Structures"
record_id: "bnbc:2020:p06:chapter:10:clause:10.20.9.6"
official_reference_id: "bnbc:2020:p06:chapter:10:clause:10.20.9.6"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 978
pdf_page_end: 980
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

10.20.9.6 Column-beam moment ratio
The following relationship shall be satisfied at beam-to-column connections:
∑"“ ∗ ’ (6.10.300)
∑"“ ∗ Ð >1.0
the sum of the moments in the column above and below the joint at the
∗
∑(cid:23)(cid:14)(cid:5) =
intersection of the beam and column centerlines. is determined by summing the
∗
∑(cid:23)(cid:14)(cid:5)
projections of the nominal flexural strengths of the columns (including haunches where
used) above and below the joint to the beam centerline with a reduction for the axial force
in the column. It is permitted to take (LRFD) or
∗
∑(cid:23)(cid:14)(cid:5) =∑T(cid:5)Ã %(cid:5)−H(cid:24)(cid:5)⁄(cid:1)(cid:10)Ä
(ASD), as appropriate. When the centerlines of opposing beams
∑T(cid:5)Ã %(cid:5)⁄1.5−H(cid:26)(cid:5)⁄(cid:1)(cid:10)Ä
in the same joint do not coincide, the mid-line between centerlines shall be used.
the sum of the moments in the beams at the intersection of the beam and column
∗
∑(cid:23)(cid:14)(cid:2) =
centerlines. is determined by summing the projections of the expected flexural
∗
∑(cid:23)(cid:14)(cid:2)
strengths of the beams at the plastic hinge locations to the column centerline. It is permitted
to take (LRFD) or
∗ ∗
∑(cid:23)(cid:14)(cid:2) =∑Ã1.1J% %(cid:2)T(cid:2)+(cid:23)(cid:24)(cid:13)Ä ∑(cid:23)(cid:14)(cid:2) =∑ð(1.1/1.5)J% %(cid:2)T(cid:2)+
(ASD), as appropriate. Alternatively, it is permitted to determine consistent
∗
(cid:23)(cid:26)(cid:13)ò ∑(cid:23)(cid:14)(cid:2)
with a prequalified connection design as designated in ANSI/AISC 358, or as otherwise
determined in a connection prequalification in accordance with Appendix N, or in a
program of qualification testing in accordance with Appendix Q. When connections with
reduced beam sections are used, it is permitted to take
∗
∑(cid:23)(cid:14)(cid:2) =∑Ã1.1J% %(cid:2)T,!++
(LRFD) or (ASD), as appropriate.
∗
(cid:23)(cid:24)(cid:13)Ä ∑(cid:23)(cid:14)(cid:2) =∑ð(1.1/1.5)J% %(cid:2)T,!++(cid:23)(cid:26)(cid:13)ò
Where,
= gross area of column, mm
(cid:1)(cid:10)
= specified minimum yield stress of column, MPa
%(cid:5)
= the additional moment due to shear amplification from the location of the plastic
(cid:23)(cid:26)(cid:13) hinge to the column centerline, based on ASD load combinations,
N-mm.
= the additional moment due to shear amplification from the location of the
(cid:23)(cid:24)(cid:13) plastic hinge to the column centerline, based on LRFD load combinations, N-
mm
= required compressive strength using ASD load combinations, (positive
H(cid:26)(cid:5) number) N.
= required compressive strength using LRFD load combinations, (positive
H(cid:24)(cid:5) number) N
= plastic section modulus of the beam, mm3
T(cid:2)
= plastic section modulus of the column, mm3
T(cid:5)
= minimum plastic section modulus at the reduced beam section, mm3
T,!+
Exception:
This requirement does not apply if either of the following two conditions is satisfied:
(a) Columns with for all load combinations other than those determined
using the amp H li(cid:29)f(cid:5)ie ž d 0 se .3 is H m(cid:5)ic load that satisfy either of the following:
(i) Columns used in a one-story building or the top story of a multistory building.
(ii) Columns where: (1) the sum of the available shear strengths of all exempted
columns in the story is less than 20 percent of the sum of the available shear
strengths of all moment frame columns in the story acting in the same direction;
and (2) the sum of the available shear strengths of all exempted columns on
each moment frame column line within that story is less than 33 percent of the
available shear strength of all moment frame columns on that column line. For
the purpose of this exception, a column line is defined as a single line of columns
or parallel lines of columns located within 10 percent of the plan dimension
perpendicular to the line of columns.
Where,
For design according to Specification Sec 10.2.3.3 (LRFD),
, N
H(cid:5) = %(cid:5)(cid:1)(cid:10)
required compressive strength, using LRFD load combinations, N
H(cid:29)(cid:5) =H(cid:24)(cid:5),
For design according to Specification Sec 10.2.3.4 (ASD),
, N
H(cid:5) = %(cid:5)(cid:1)(cid:10)/1.5
, required compressive strength, using ASD load combinations, N
H(cid:29)(cid:5) =H(cid:26)(cid:5)
(b) Columns in any story that has a ratio of available shear strength to required shear
strength that is 50 percent greater than the story above.
