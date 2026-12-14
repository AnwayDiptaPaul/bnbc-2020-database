---
clause: "10.14.3"
title: "Design-Analysis Constraints"
part: 6
chapter: "10"
chapter_title: "Steel Structures"
record_id: "bnbc:2020:p06:chapter:10:clause:10.14.3"
official_reference_id: "bnbc:2020:p06:chapter:10:clause:10.14.3"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 920
pdf_page_end: 922
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

10.14.3 Design-Analysis Constraints
(1) The second-order analysis shall consider both P -δ and P -Δ effects. It is permitted to
perform the analysis using any general second-order analysis method, or by the
amplified first-order analysis method of Sec 10.3.2, provided that the B and B
1 2
factors are based on the reduced stiffnesses defined in Eq. 6.10.263 and 6.10.264.
Analyses shall be conducted according to the design and loading requirements
specified in either Sec 10.2.3.3 (LRFD) or Sec 10.2.3.4 (ASD). For ASD, the second-
order analysis shall be carried out under 1.6 times the ASD load combinations and the
results shall be divided by 1.6 to obtain the required strengths.
Methods of analysis that neglect the effects of P - δ on the lateral displacement of
the structure are permitted where the axial loads in all members whose flexural
stiffnesses are considered to contribute to the lateral stability of the structure satisfy
the following limit:
(6.10.262)
iH(cid:29) ž 0.15 H(cid:7))
Where,
= required axial compressive strength under LRFD or ASD load combinations,
NH(cid:29)
evaluated in the plane of bending
(cid:21) (cid:21)
H(cid:7)) =ë (cid:31):/=
And, = 1.0 (LRFD) α = 1.6 (ASD)
i
(2) A notional load, , applied independently in two orthogonal directions,
3(cid:3) =0.002S(cid:3)
shall be applied as a lateral load in all load combinations. This load shall be in addition
to other lateral loads, if any,
Where,
= notional lateral load applied at level , N
3(cid:3) (cid:19)
= gravity load from LRFD load combination or 1.6 times the ASD load
S(cid:3)
combination applied at level i, N
The notional load coefficient of 0.002 is based on an assumed initial story out-of-
plumbness ratio of 1/500. Where a smaller assumed out-of-plumbness is justified, the
notional load coefficient may be adjusted proportionally.
For frames where the ratio of second-order drift to first-order drift is equal to or less
than 1.5, it is permissible to apply the notional load, N , as a minimum lateral load for
i
the gravity-only load combinations and not in combination with other lateral loads.
For all cases, it is permissible to use the assumed out-of-plumbness geometry in the
analysis of the structure in lieu of applying a notional load or a minimum lateral load
as defined above.
(3) A reduced flexural stiffness, ,
∗
(cid:31):
(6.10.263)
∗
(cid:31): =0.8 (cid:2)(cid:31):
>
shall be used for all members whose flexural stiffness is considered to contribute to
the lateral stability of the structure,
Where,
= moment of inertia about the axis of bending, mm4
:
= 1.0 for
(cid:2) iH(cid:29)/H% —0.5
>
= for
4ðiH(cid:29)⁄H%Ã1−iH(cid:29)⁄H%Äò iH(cid:29)/H% >0.5
= required axial compressive strength under LRFD or ASD load combinations, N
H(cid:29)
, member yield strength, N
H% =(cid:1) %
And α = 1.0 (LRFD) α = 1.6 (ASD)
In lieu of using where, , may be used for all
(cid:2) ž1.0, iH(cid:29)/H% >0.5 (cid:2) =1.0
members, provided> that an additive notional load of 0>.001Y is added to the notional
i
load required in (2).
(4) A reduced axial stiffness, EA*,
(6.10.264)
∗
(cid:31)(cid:1) = 0.8 (cid:31)(cid:1)
shall be used for members whose axial stiffness is considered to contribute to the
lateral stability of the structure, where A is the cross-sectional member area.
