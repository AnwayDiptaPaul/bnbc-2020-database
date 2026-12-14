---
clause: "10.3.2.1.2"
title: "Second-order analysis by amplified first-order elastic analysis"
part: 6
chapter: "10"
chapter_title: "Steel Structures"
record_id: "bnbc:2020:p06:chapter:10:clause:10.3.2.1.2"
official_reference_id: "bnbc:2020:p06:chapter:10:clause:10.3.2.1.2"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 782
pdf_page_end: 785
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

10.3.2.1.2 Second-order analysis by amplified first-order elastic analysis
The following is an approximate second-order analysis procedure for calculating the
required flexural and axial strengths in members of lateral load resisting systems. The
required second-order flexural strength, , and axial strength, , shall be determined as
follows: (cid:23)(cid:29) H(cid:29)
(6.10.3a)
(cid:23)(cid:29) =(cid:22)(cid:20)(cid:23)(cid:11)(cid:12)+(cid:22)(cid:21)(cid:23)D(cid:12)
(6.10.3b)
H(cid:29) =H(cid:11)(cid:12)+(cid:22)(cid:21)HD(cid:12)
Where,
(6.10.4)
@
(cid:22)(cid:20) =
(cid:20)E¡M¢⁄M£¤
œ1
For members subjected to axial compression, B may be calculated based on first-order
1
estimate .
H(cid:29) =H(cid:11)(cid:12)+HD(cid:12)
For members in which B ≤ 1.05, it is conservative to amplify the sum of the non-sway and
1
sway moments (as obtained, for instance, by a first-order elastic analysis) by the B
2
amplifier, in other words, M = B ( M + M ).
r 2 nt lt
(6.10.5)
(cid:20)
(cid:22)(cid:21) = ¥∑§¨› œ1
(cid:20)E ∑§£ ©
And, (LRFD) (ASD)
i =1.00 α=1.60
= required second-order flexural strength using LRFD or ASD load
(cid:23)co(cid:29)mbinations,N-mm
= first-order moment using LRFD or ASD load combinations, assuming there is
n(cid:23)o(cid:11) l(cid:12)ateral translation of the frame, N-mm
= first-order moment using LRFD or ASD load combinations caused by lateral
(cid:23)D(cid:12)
translation of the frame only, N-mm
= required second-order axial strength using LRFD or ASD load combinations, N
H(cid:29)
= first-order axial force using LRFD or ASD load combinations, assuming there
H(cid:11)(cid:12)
is no lateral translation of the frame, N
= total vertical load supported by the story using LRFD or ASD load
∑H(cid:11)(cid:12)
combinations, including gravity column loads, N
= first-order axial force using LRFD or ASD load combinations caused by lateral
HD(cid:12)
translation of the frame only, N
C = a coefficient assuming no lateral translation of the frame whose value shall be
m
taken as follows:
For beam-columns not subject to transverse loading between supports in the plane of
bending,
(6.10.6)
(cid:25)(cid:28) =0.6−0.4((cid:23)(cid:20)⁄(cid:23)(cid:21))
Where, M and M , calculated from a first-order analysis, are the smaller and larger
1 2
moments, respectively, at the ends of that portion of the member unbraced in the plane of
bending under consideration. M / M is positive when the member is bent in reverse
1 2
curvature, negative when bent in single curvature.
For beam-columns subjected to transverse loading between supports, the value of Cm shall
be determined either by analysis or conservatively taken as 1.0 for all cases.
P = elastic critical buckling resistance of the member in the plane of bending, calculated
e1
based on the assumption of zero sidesway, N
«©'L (6.10.7)
H(cid:7)(cid:20) = (¬¤))©
= elastic critical buckling resistance for the story determined by sideway buckling
∑anHal(cid:7)y(cid:21)sis, N
For moment frames, where sidesway buckling effective length factors K are determined
2
for the columns, it is permitted to calculate the elastic story sidesway buckling resistance as
«©'L (6.10.8a)
∑H(cid:7)(cid:21) =∑ (¬©))©
For all types of lateral load resisting systems, it is permitted to use
(6.10.8b)
∑.)
∑H(cid:7)(cid:21) =J"
®
Where,
= modulus of elasticity of steel = 200 000 MPa
(cid:31)
= 1.0 for braced-frame systems;
J(cid:28)
= 0.85 for moment-frame and combined systems, unless a larger value is justified
by analysis
= moment of inertia in the plane of bending, mm4
:
= story height, mm
=
= effective length factor in the plane of bending, calculated based on the
a<s(cid:20)sumption of no lateral translation, set equal to 1.0 unless analysis indicates that a
smaller value may be used
= effective length factor in the plane of bending, calculated based on a sideway
b<u(cid:21)ckling analysis
= first-order interstory drift due to lateral forces, mm. Where varies over the
pΔl.an area of the structure, shall be the average drift weighteΔd .in proportion to
vertical load or, alternativelyΔ,. the maximum drift.
= story shear produced by the lateral forces used to compute , N
∑2 Δ.
