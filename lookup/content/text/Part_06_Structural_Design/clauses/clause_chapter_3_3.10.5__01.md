---
clause: "3.10.5"
title: "Settlement of Driven and Bored Piles"
part: 6
chapter: "3"
chapter_title: "Soils And Foundations"
record_id: "bnbc:2020:p06:chapter:3:clause:3.10.5"
official_reference_id: "bnbc:2020:p06:chapter:3:clause:3.10.5"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 299
pdf_page_end: 303
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

3.10.5 Settlement of Driven and Bored Piles
The settlement of axially loaded piles and pile groups at the allowable loads shall be
estimated. Elastic analysis, load transfer and/or finite element techniques may be
used. The settlement of the pile or pile group shall not exceed the tolerable
movement limits as recommended for shallow foundations (Table 6.3.7). When a pile
is loaded, two things would happen involving settlement.
 The pile would settle into the soil
 The pile material would compress due to load
The settlement of a single pile can be broken down into three distinct parts.
 Settlement due to axial deformation,
 Settlement at the pile tip,
C'(cid:27)
 Settlement due to skin fric
C
t
!
io
"
n,
C(cid:26)(cid:25)
(6.3.35a)
(cid:15)
C"( (cid:11))(cid:7)Ð<) 5C'(cid:27)+C!"+C(cid:26)(cid:25)
Moreover, piles acting in a group could undergo long term consolidation settlement.
Settlement due to axial deformation of a single pile can be estimated as :
ÔRT³'R(cid:13)ÕB (6.3.35b)
C'(cid:27) 5
w
HU
Where, = Load transferred to the soil at tip level
?!
= Total skin friction load
?(cid:26)
= Length of the pile
L
= Cross section area of the pile
A
= Young’s modulus of pile material
A
%
= 0.5 for clay and silt soils
L
= 0.67 for sandy soil
Pile tip settlement, can be estimated as :
C!"
+T T (6.3.35c)
R
C!" 5 3>
Ý
Where, = Load transferred to the soil at tip level
?!
= Diameter of the pile
#
= Ultimate end bearing capacity
X(cid:2)
= Empirical coefficient as given in Table 6.3.13
(cid:30)!
Table 6.3.13: Typical Values of for Settlement Calculation of Single Pile
"V
Soil Type Values of
"V
Driven Pile Bored Pile
Dense Sand 0.02 0.09
Loose Sand 0.04 0.18
Stiff Clay 0.02 0.03
Soft Clay 0.03 0.06
Dense Silt 0.03 0.09
Loose Silt 0.05 0.12
Skin friction acting along the shaft would stress the surrounding soil. Skin friction
acts upward direction along the pile. The force due to pile on surrounding soil would
be in downward direction. When the pile is loaded, the pile would slightly move
down. The pile would drag the surrounding soil with it. Hence, the pile settlement
would occur due to skin friction as given by :
+(cid:13) (cid:13) (6.3.36)
R
C(cid:26)(cid:25) 5 3>
Ý
Where, = Empirical coefficient
B
(cid:30)(cid:26) 5¸0.93+0.163¹(cid:30)!
= Empirical coefficient as given in Table 6.3.9
(cid:30)!
= Total skin friction load
?(cid:26)
= Diameter of the pile
#
= Ultimate end bearing capacity
X(cid:2)
Short Term Pile Group Settlement
Short term or elastic pile group settlement can be estimated using the following
relation.
A =.r
(6.3.37)
C(cid:7) 5C"((cid:26)(cid:11))(cid:7)Ð<)¸3¹
Where,
= Settlement of the pile group
C(cid:7)
= Total settlement of a single pile
C"((cid:26)(cid:11))(cid:7)Ð<)
= Smallest dimension of the pile group
(cid:29)
= Diameter of the pile
#
Interestingly, geometry of the group does not have much of an influence on the
settlement. As such, Group Settlement Ratio, of a pile group consisting of n
number of piles can be approximated as follows :@ (cid:26)
(cid:15) (6.3.38)
Þ =.r
@(cid:26) 5(cid:15)*(cid:13)(cid:31) WX 5(*)
( Ú Þ )
The settlement of the group can be estimated as the highest value as obtained from
Equations 6.3.37 and 6.3.38.
Long Term Settlement for Pile Group
For pile groups, settlement due to consolidation is more important than for single
piles. Consolidation settlement of pile group in clay soil is computed using the
following simplified assumptions.
 The pile group is assumed to be a solid foundation with a depth 2/3rd the
length of the piles
 Effective stress at mid-point of the clay layer is used to compute
settlement
If soil properties are available, the consolidation settlement (S) may be obtained from
the following equation. The depth of significant stress increase (10%) or the depth of
bed rock whichever is less should be taken for computation of settlement. Stress
distribution may be considered as 2 vertical to 1 horizontal.
σ′ σ′
+(cid:14)G
S Ýσ³′
T (6.3.39)
C 5 V Q
1³<Ý Ý
Where,
= Compression index of soil
(cid:30)+
= initial void ratio
P(cid:2)
= Thickness of the clay layer
- σ′ = Initial effective stress at mid-point of the clay layer
σ
(cid:2)′
= Increase in effective stress at mid-point of the clay layer due to pile
lo!ad.
In absence of soil properties the following empirical equations may be used to
estimate the long term consolidation settlement of clay soils.
For clay:
σ′
G (cid:22) (6.3.40)
σ′Í
C 5 2Ln ¸ ¹
Ý
For sand:
σ′ σ′
G (cid:22) (cid:22) (6.3.41)
(cid:15) Y σÍ′ σÝ′ Z
C 5 2 ¸ )¹ −¸ )¹
Where,
= Thickness of the clay layer
-
σ′ = Initial effective stress at mid-point of the clay layer
σ
(cid:2)′
= New effective stress at mid-point of the clay layer after pile load.
σ
1′
= Reference stress (100 kPa)
7
= Dimensionless modulus number as obtained from Table 6.3.14
9
= Stress exponent as obtained from Table 6.3.14.
d
Table 6.3.14: Settlement Parameters
Soil Density Modulus Stress
Number, M Exponent, j
Till V. Dense to Dense 1000 - 300 1.0
Gravel - 400 - 40 0.5
Sand Dense 400 - 250 0.5
Sand Medium Dense 250 - 150 0.5
Sand Loose 150 - 100 0.5
Silt Dense 200 - 80 0.5
Silt Medium Dense 80 - 60 0.5
Silt Loose 60 - 40 0.5
Silty Clay Stiff 60 - 40 0.5
Silty Clay Medium Stiff 20 - 10 0.5
Silty Clay Soft 10 - 5 0.5
Marine Clay Soft 20 - 5 0.0
Organic Clay Soft 20 - 5 0.0
Peat - 5 - 1 0.0
