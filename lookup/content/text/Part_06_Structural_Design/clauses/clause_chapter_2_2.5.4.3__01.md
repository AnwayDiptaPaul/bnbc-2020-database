---
clause: "2.5.4.3"
title: "Design response spectrum"
part: 6
chapter: "2"
chapter_title: "Loads on Buildings and Structures"
record_id: "bnbc:2020:p06:chapter:2:clause:2.5.4.3"
official_reference_id: "bnbc:2020:p06:chapter:2:clause:2.5.4.3"
source_numbering_ambiguity: false
source_pdf: "Sources/BNBC_2020_Part-VI.pdf"
source_pdf_sha256: "4072046f211b93a109d9bf73512e6ddbe4fc06fe49f13de3c571adc1d8ae2416"
pdf_page_start: 144
pdf_page_end: 149
printed_page_start: null
extraction_status: "machine_extracted"
review_status: "unreviewed"
availability: "available_as_unreviewed_locator"
related_tables: []
related_diagrams: []
related_flowcharts: []
validation_warnings: ["candidate_segmentation_not_reviewed", "assets_not_reconstructed", "equations_not_verified"]
---

2.5.4.3 Design response spectrum
The earthquake ground motion for which the building has to be designed is
represented by the design response spectrum. Both static and dynamic analysis
methods are based on this response spectrum. This spectrum represents the
spectral acceleration for which the building has to be designed as a function of
the building period, taking into account the ground motion intensity. The
spectrum is based on elastic analysis but in order to account for energy
dissipation due to inelastic deformation and benefits of structural redundancy,
the spectral accelerations are reduced by the response modification factorR .
For important structures, the spectral accelerations are increased by the
importance factorI . The design basis earthquake (DBE) ground motion is
selected at a ground shaking level that is 2/3 of the maximum considered
earthquake (MCE) ground motion. The effect of local soil conditions on the
response spectrum is incorporated in the normalized acceleration response
spectrum Cs. The spectral acceleration for the design earthquake is given by the
following equation: 2 ZI
S  C
a s
3 R
(6.2.34)
Where,
C' 5 Design spectral acceleration (in units of Q) which shall not be less
than 0.67cK.C
c 5 Coefficient used to calculate lower bound for C'. Recommended
value for c is 0.11
K 5 Seismic zone coefficient, as defined in Sec 2.5.4.2
. 5 Structure importance factor, as defined in Sec 2.5.5.1
@ 5 Response reduction factor which depends on thµe type of
structural system given in Table 6.2.19. The ratio S cannot be
greater than one.
(cid:30)(cid:26) 5 Normalized acceleration response spectrum, which is a function
of structure (building) period and soil type (site class) as defined
by Equations 6.2.35a to 6.2.35d.
 
       
 T η 
Cs S 1 2.5 1  for 0 T T
B
(6.2.35a)
T
B
  
η
Cs 2.5S for T
B
T T
C
(6.2.35b)
 
Cs  2.5S η    T C    for T
C
 T  T
D
(6.2.35c)
T
 
Cs  2.5S η    T C T
2
D    for T
D
 T  4sec (6.2.35d)
T
(cid:30)(cid:26) depends onS and values ofT B,T C andT D, (Figure 6.2.25) which are all
functions of the site class. Constant Cs value between periods TB and TC
represents constant spectral acceleration.
S 5 Soil factor which depends on site class and is given in Table 6.2.16
T 5 Structure (building) period as defined in Sec 2.5.7.2
TB 5 Lower limit of the period of the constant spectral acceleration
branch given in Table 6.2.16 as a function of site class.
U
TC 5 pper limit of the period of the constant spectral acceleration
branch given in Table 6.2.16 as a function of site class
TD 5 Lower limit of the period of the constant spectral displacement
branch given in Table 6.2.16 as a function of site class
η
5 Damping correction factor as a function of damping with a
η
reference value of 51 for 5% viscous damping. It is given by the
following expression:
 10/(5)0.55
(6.2.36)
ξ
Where, is the viscous damping ratio of the structure, expressed as a percentage
η
of critical damping. The value of cannot be smaller than 0.55.
The anticipated (design basis earthquake) peak ground acceleration (PGA) for
(cid:15)
rock or very stiff soil (site class SA) is K. However, for design, the ground
2
motion is modified through the use of respo(cid:24)nse reduction factor R and
(cid:15) µ
importance factor I, resulting in ;,(cid:1)7(cid:2)+l 5 ¸ ¹. Figure 6.2.26 shows the
2 S
normalized acceleration response spectrum Cs for 5% damping, which may be
defined as the 5% damped spectral acceleration (obtained by Eq. 6.2.34)
normalized with respect to ;,(cid:1)7(cid:2)+l . This Figure demonstrates the significant
influence of site class on the response spectrum.
Design Spectrum for Elastic Analysis
For site classes SA to SE, the design acceleration response spectrum for elastic
analysis methods is obtained using Eq. 6.2.34 to compute Sa (in units of g) as a
function of period T. The design acceleration response spectrum represents the
expected ground motion (Design Basis Earthquake) divided by the factor R/I.
Design Spectrum for Inelastic Analysis
For inelastic analysis methods, the anticipated ground motion (Design Basis
Earthquake) is directly used. Corresponding real design acceleration response
spectrum is used, which is obtained by usingR 51 andI 51 in Eq. 6.2.34. The
‘ ‘
real design acceleration response spectrum’ is equal to design acceleration
response spectrum’ multiplied byR I/ .
Site-Specific Design Spectrum
For site class S1 and S2, site-specific studies are needed to obtain design
response spectrum. For important projects, site-specific studies may also be
carried out to determine spectrum instead of using Eq. 6.2.34. The objective of
such site-specific ground-motion analysis is to determine ground motions for
local seismic and site conditions with higher confidence than is possible using
simplified equations.
Figure 6.2.24 Seismic zoning map of Bangladesh
Table 6.2.14: Description of Seismic Zones
Seismic Seismic Seismic Zone
Location
Zone Intensity CoefficientZ,
1 Southwestern part including Barisal, Khulna, Low 0.12
J
essore, Rajshahi
2 Lower Central and Northwestern part including Moderate 0.20
Noakhali, Dhaka, Pabna, Dinajpur, as well as
Southwestern corner including Sundarbans
U
3 pper Central and Northwestern part including Severe 0.28
Brahmanbaria, Sirajganj, Rangpur
4 Northeastern part including Sylhet, Very Severe 0.36
Mymensingh, Kurigram
Table 6.2.15: Seismic Zone CoefficientZ for Some Important Towns of Bangladesh
Town Z Town Z Town Z Town Z
Bagerhat 0.12 Gaibandha 0.28 Magura 0.12 Patuakhali 0.12
Bandarban 0.28 Gazipur 0.20 Manikganj 0.20 Pirojpur 0.12
Barguna 0.12 Gopalganj 0.12 Maulvibazar 0.36 Rajbari 0.20
Barisal 0.12 Habiganj 0.36 Meherpur 0.12 Rajshahi 0.12
J
Bhola 0.12 aipurhat 0.20 Mongla 0.12 Rangamati 0.28
J
Bogra 0.28 amalpur 0.36 Munshiganj 0.20 Rangpur 0.28
J
Brahmanbaria 0.28 essore 0.12 Mymensingh 0.36 Satkhira 0.12
J
Chandpur 0.20 halokati 0.12 Narail 0.12 Shariatpur 0.20
J
Chapainababganj 0.12 henaidah 0.12 Narayanganj 0.20 Sherpur 0.36
Chittagong 0.28 Khagrachari 0.28 Narsingdi 0.28 Sirajganj 0.28
Chuadanga 0.12 Khulna 0.12 Natore 0.20 Srimangal 0.36
Comilla 0.20 Kishoreganj 0.36 Naogaon 0.20 Sunamganj 0.36
'
Coxs Bazar 0.28 Kurigram 0.36 Netrakona 0.36 Sylhet 0.36
Dhaka 0.20 Kushtia 0.20 Nilphamari 0.12 Tangail 0.28
Dinajpur 0.20 Lakshmipur 0.20 Noakhali 0.20 Thakurgaon 0.20
Faridpur 0.20 Lalmanirhat 0.28 Pabna 0.20
Feni 0.20 Madaripur 0.20 Panchagarh 0.20
Figure 6.2.25 Typical shape of the elastic response spectrum coefficient Cs
Table 6.2.16: Site Dependent Soil Factor and Other Parameters Defining Elastic Response
Spectrum
Soil type S TB(s) TC (s) TD (s)
SA 1.0 0.15 0.40 2.0
SB 1.2 0.15 0.50 2.0
SC 1.15 0.20 0.60 2.0
SD 1.35 0.20 0.80 2.0
SE 1.4 0.15 0.50 2.0
Figure 6.2.26 Normalized design acceleration response spectrum for different site classes.
