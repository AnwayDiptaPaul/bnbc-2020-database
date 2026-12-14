---
clause: "13.3.1.1"
title: "Deflections"
part: 6
chapter: "13"
chapter_title: "Steel-Concrete Composite Structural Members"
record_id: "bnbc:2020:p06:chapter:13:clause:13.3.1.1"
official_reference_id: "bnbc:2020:p06:chapter:13:clause:13.3.1.1"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 1111
pdf_page_end: 1113
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

13.3.1.1 Deflections
Calculation of deflections shall take into account the effects of creep of concrete, shrinkage
of concrete, and increased flexibility resulting from partial shear connection and from
interfacial slip. These effects shall be established by test or analysis, where practicable.
Consideration shall also be given to the effects of full or partial continuity in the steel
beams and concrete slabs in reducing calculated deflections.
In lieu of tests or analysis, the effects of partial shear connection and interfacial slip, creep,
and shrinkage may be assessed as follows:
(a) For increased flexibility resulting from partial shear connection and interfacial
slip, the deflections shall be calculated using an effective moment of inertia given
by
(6.13.18)
v.wh
jX =j(cid:23)+0.85| ;j(cid:20)−j(cid:23)<
Where,
= moment of inertia of a steel beam, or of a steel joist or truss adjusted to
j* include the effect of shear deformations, which may be taken into
account by decreasing the moment of inertia based on the cross-sectional
areas of the top and bottom chords by 15% or by a more detailed analysis
= fraction of full shear connection
|
= 1.00 for full shear connection
= transformed moment of inertia of composite beam based on the modular
j} ration .
)=(cid:1)⁄(cid:1)(cid:22)
(b) For creep, elastic deflections caused by dead loads and long-term live loads, as
calculated in Item (a), need to be increased by 15% and
(c) For shrinkage of concrete, using a selected free shrinkage strain, strain
compatibility between the steel and concrete, and an age-adjusted effective
modulus of elasticity of concrete as it shrinks and creeps, the deflection of a
simply supported composite beam, joist, or truss shall be calculated as follows:
H H (6.13.19)
e e €(cid:15)SF'
Δ(cid:23) = (cid:127) = $
x x (cid:31)T(cid:19)^T
Where,
= span of the beam, joist, or truss
l = curvature along length of the beam, joist, or truss due to shrinkage
(cid:127) of concrete
= empirical coefficient used to match theory with test results
$ (accounting for cracking of concrete in tension, the non-linear
stress-strain relationship of concrete, and other factors) free
shrinkage strain of concrete
= effective area of concrete slab
(cid:21)(cid:22)
= distance from centroid of effective area of concrete slab to
(cid:129) centroidal axis of the composite beam, joist, or truss
= modular ratio,
0
)(cid:23)
0F
G
Age-adjusted effective modulus of elasticity of concrete is given by
&
(cid:1)(cid:22)
(6.13.20)
& 0F
(cid:1)(cid:22) =
(cid:27)m‚ƒ
Where,
= aging coefficient of concrete
„
= creep coefficient of concrete
4
Effective moment of inertia of composite beam, truss, or joist based on the
modular ratio is given by
)(cid:23)
(6.13.21)
v.wh
jX(cid:23) =j(cid:23)+0.85| ;j(cid:20)(cid:23)−j(cid:23)<
Where, = transformed moment of inertia based on the modular ratio n
s
j(cid:20)(cid:23)
