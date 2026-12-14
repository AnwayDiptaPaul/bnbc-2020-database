---
clause: "I.1"
title: "Scope and Definitions"
part: 6
chapter: null
chapter_title: "Strut-and-Tie Models"
record_id: "bnbc:2020:p06:appendix:I:clause:I.1"
official_reference_id: "bnbc:2020:p06:appendix:I:clause:I.1"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 1214
pdf_page_end: 1219
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

I.1 Scope and Definitions
Scope: Strut-and-Tie model is elaborated in this Appendix. Sec. I.1 introduces the basic
definitions. The design procedure by Strut-and-Tie model is described in Sec. I.2.
Strength of struts, ties and nodal zones are given in Sections I.3, I.4 and I.5 respectively.
Definitions and clauses in the above sections are followed by clarifications as necessary.
B-region: A region of a member where the plane sections assumption of flexure theory
from Sec 6.3.2.2 can be applied. In general, B-region is any portion of a member outside
of a D-region.
Discontinuity: An abrupt change in loading or geometry.
Clarification for Discontinuity: It is assumed that discontinuities extend a distance h
from the section where the load or change in geometry occurs. Figure 6.I.1(a) shows
typical geometric discontinuities, and Figure 6.I.1(b) shows combined geometrical and
loading discontinuities.
D-region: The region of a member within a distance, h, from a force discontinuity or a
geometric discontinuity.
Clarification for D-region: Typical D-regions are the shaded regions in Figure 6.I.1(a)
and Figure 6.I.1(b). The plane sections assumption of Sec 6.3.2.2 is not applicable in such
regions. Each shear span of the beam in Figure 6.I.2(a) is a D-region.
When two D-regions overlap or meet as shown in Figure 6.I.2(b), they can be considered
as a single D-region for design purposes. The maximum length-to-depth ratio of such a
D-region would be approximately 2. Thus, the smallest angle between the strut and the tie
in a D-region is arctan ½ = 26.5o, rounded to 25o.
When there is a B-region between the D-regions in a shear span, as shown in Figure
6.I.2(c), the strength of the shear span is governed by the strength of the B-region if the
B- and D-regions have similar geometry and reinforcement, as because the shear strength
of a B-region is less than the shear strength of a comparable D-region. Shear spans
containing B-regions-the usual case in beam design-are designed for shear using the
traditional shear design procedures from Sections 6.4.1 to 6.4.4 ignoring D-regions.
Deep Beam: See Sections 6.3.7.1 and 6.4.6.1.
Clarification for Deep Beam: See Figures 6.I.2(a), 6.I.2(b), and 6.I.3, and Sections 6.3.7
and 6.4.6.
Nodal Zone: The volume of concrete around a node assumed to transfer strut-and-tie
forces through the node.
Clarification for Nodal Zone: Hydrostatic nodal zones as shown in Figure 6.I.4 were
used traditionally. These were largely superseded by what are called extended nodal
zones, shown in Figure 6.I.5.
A hydrostatic nodal zone has equal stresses on the loaded faces which are perpendicular
to the axes of the struts and ties acting on the node. A C-C-C nodal zone is shown in
Figure 6.I.4(a). If the stresses on the face of the nodal zone are the same in all three struts,
the ratios of the lengths of the sides of the nodal zone, wn1: wn2: wn3 are in the same
proportions as the three forces C : C : C . The faces of a hydrostatic nodal zone are
1 2 3
perpendicular to the axes of the struts and ties acting on the nodal zone.
As the in-plane stresses are the same in all directions, these nodal zones are called
hydrostatic nodal zones. This terminology, strictly speaking, is incorrect because the in-
plane stresses are not equal to the out-of-plane stresses.
A C-C-T nodal zone can be represented as a hydrostatic nodal zone if the tie is assumed
to extend through the node to be anchored by a plate on the far side of the node, as shown
in Figure 6.I.4(b), provided that the size of the plate results in bearing stresses that are
equal to the stresses in the struts. The bearing plate on the left side of Figure 6.I.4(b) is
used to represent an actual tie anchorage. The tie force can be anchored by a plate, or
through development of straight or hooked bars, as shown in Figure 6.I.4(c).
Portion of a member bounded by the intersection of the effective strut width, w , and the
S
effective tie width, w (see Sec I.4.2) is an extended nodal zone. The shaded areas in
t
Figures 6.I.5(a) and (b) are extended nodal zones.
The reaction R equilibrates the vertical components of the forces C and C in the nodal
1 2
zone shown in Figure 6.I.6(a). Frequently, calculations are easier if the reaction R is
divided into R , which equilibrates the vertical component of C and R , which
1 1 2
equilibrates the vertical component of the force C , as shown in Figure 6.I.6(b).
2
Figure 6.I.1 D-Regions and Figure 6.I.2 Description of deep and
discontinuities slender beams
Figure 6.I.3 Description of strut-and-tie model
Node: The point in a joint in a strut-and-tie model where the axes of the struts, ties, and
concentrated forces acting on the joint intersect.
Clarification for Node: To be in equilibrium, at least three forces should act on a node in
a strut-and-tie model, as shown in Figure 6.I.7. Classification of nodes is based on signs
of these forces. A C-C-C node resists three compressive forces, a C-C-T node resists two
compressive forces and one tensile force, and so on.
Strut: A member that is in compression in a strut-and-tie model. A strut represents the
resultant of a parallel or a fan-shaped compression field.
Clarification for Strut: Struts are usually idealized in design as prismatic compression
members, as shown by the straight line outlines of the struts in Figures 6.I.2 and 6.I.3.
The strut is idealized as a uniformly tapered compression member, if the effective
compression strength f differs at the two ends of a strut, due either to different nodal
ce
zone strengths at the two ends, or to different bearing lengths.
Bottle-shaped Strut: A strut that is wider at mid-length than at its ends.
Clarification for Bottle-shaped Struts: A strut located in a part of a member where the
width of the compressed concrete at mid-length of the strut can spread laterally is a
bottle-shaped strut. The curved dashed outlines of the struts in Figure 6.I.3 and the curved
solid outlines in Figure 6.I.8 approximate the boundaries of bottle-shaped struts. A split
cylinder test is an example of a bottle-shaped strut. The internal lateral spread of the
applied compression force in such a test leads to a transverse tension that splits the
specimen.
Bottle-shaped struts are idealized either as prismatic or as uniformly tapered in design,
and crack-control reinforcement from Sec I.3.3 is provided to resist the transverse
tension. The amount of confining transverse reinforcement can be computed using the
strut-and-tie model shown in Figure 6.I.8(b) with the struts that represent the spread of
the compression force acting at a slope of 1:2 to the axis of the applied compressive
force. Alternatively for fc′ not exceeding 40 MPa, Eq. (I.4) can be used. The cross-
sectional area Ac of a bottle-shaped strut is taken as the smaller of the cross-sectional
areas at the two ends of the strut. See Figure 6.I.8(a).
Strut-and-tie Model: A truss model of a structural member, or of a D-region in such a
member, made up of struts and ties connected at nodes, capable of transferring the
factored loads to the supports or to adjacent B-regions.
Clarification for Strut-and-tie Model: In Figure 6.I.3, the components of a strut-and-tie
model of a single-span deep beam loaded with a concentrated load are identified. The
thickness and width, both perpendicular to the axis of the strut or tie are designated as the
cross-sectional dimensions of a strut or tie. Thickness is perpendicular to the plane of the
truss model, and width is in the plane of the truss model.
Tie: A member that is in tension in a strut-and-tie model.
Clarification for Tie: A tie is a member consisting of reinforcement or pre-stressing
steel plus a portion of the surrounding concrete that is concentric with the axis of the tie.
The surrounding concrete is included to define the zone in which the forces in the struts
and ties are to be anchored. The concrete in a tie is not used to resist the axial force in the
tie. Although not considered in design, the surrounding concrete will reduce the
elongations of the tie, especially at service loads.
Figure 6.I.4 Hydrostatic nodes Figure 6.I.5 Extended nodal zone showing the
effect of the distribution of the force
Figure 6.I.6 Subdivision of nodal zone Figure 6.I.7 Classification of nodes
