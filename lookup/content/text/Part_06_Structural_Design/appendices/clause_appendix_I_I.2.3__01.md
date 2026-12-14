---
clause: "I.2.3"
title: "The dimensions of the struts, ties, and nodal zones shall be taken into account in"
part: 6
chapter: null
chapter_title: "Strut-and-Tie Models"
record_id: "bnbc:2020:p06:appendix:I:clause:I.2.3"
official_reference_id: "bnbc:2020:p06:appendix:I:clause:I.2.3"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 1220
pdf_page_end: 1221
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

I.2.3 The dimensions of the struts, ties, and nodal zones shall be taken into account in
determining the geometry of the truss,
Clarification for Section I.2.3: The components of the strut-and-tie model, i.e. the struts,
ties, and nodal zones, all have finite widths that should be taken into account in selecting
the dimensions of the truss. Figure 6.I.9(a) shows a node and the corresponding nodal
zone. The vertical and horizontal forces equilibrate the force in the inclined strut. If the
stresses are equal in all three struts, a hydrostatic nodal zone can be used and the widths
of the struts will be in proportion to the forces in the struts.
Figure 6.I.8 Bottle-shaped strut: Figure 6.I.9 Resolution of forces on a nodal
(a) cracking of a bottle- zone
shaped strut; and (b)
strut-and-tie model of a
bottle-shaped strut
When more than three forces act on a nodal zone in a two-dimensional structure, as
shown in Figure 6.I.9(b), it is generally necessary to resolve some of the forces to end up
with three intersecting forces. The strut forces acting on Faces A-E and C-E in Figure
6.I.9(b) can be replaced with one force acting on Face A-C. This force passes through the
node at D.
Alternatively, the strut-and-tie model could be analyzed assuming all the strut forces
acted through the node at D, as shown in Figure 6.I.9(c). In this case, the forces in the
two struts on the right side of Node D can be resolved into a single force acting through
Point D, as shown in Figure 6.I.9(d).
Transverse reinforcement may be required to restrain vertical splitting in the plane of the
node when the width of the support in the direction perpendicular to the member is less
than the width of the member. This can be modeled using a transverse strut-and-tie
model.
