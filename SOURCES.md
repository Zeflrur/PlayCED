# PlayCED - An FDIP Engine: Sources

What PlayCED takes from other people's work, and where it is used. The code around it is our own. Every reference was looked up
on 2026-12-25 unless a line says otherwise. If a credit is missing or wrong, please [open an issue](https://github.com/Zeflrur/PlayCED/issues).

**Three kinds of numbers.** *Proven* means someone published a proof. *Best known* means nobody has published anything better; it can still be beaten.
*Worked out here* means PlayCED computed it, and the tests check it.

## Numbers we show

| What | Kind | Source | Used in |
|---|---|---|---|
| Best layouts of 1 to 100 circles in a circle | Best known | Eckard Specht, [Packomania](https://www.packomania.com/cci/cci.html) ([ratios](https://www.packomania.com/cci/txt/ratio.txt), [densities](https://www.packomania.com/cci/txt/density.txt)) | `data/circles_in_circle.json`, "How good is it?" |
| The most units a container can ever hold | Proven | N. Oler, "An inequality in the geometry of numbers", *Acta Mathematica* 105 (1961) 19-48, [doi:10.1007/BF02559533](https://doi.org/10.1007/BF02559533). Also J. H. Folkman and R. L. Graham, "A packing inequality for compact convex subsets of the plane", *Canadian Mathematical Bulletin* 12 (1969) 745-752, [doi:10.4153/CMB-1969-096-7](https://doi.org/10.4153/CMB-1969-096-7) | `core/fdip_limits.js` |
| Equal circles cover at most 90.69% of an endless plane | Proven | A. Thue (1910) and L. Fejes Tóth (1942). A short modern proof: H.-C. Chang and L.-C. Wang, "A Simple Proof of Thue's Theorem on Circle Packing", [arXiv:1009.4322](https://arxiv.org/abs/1009.4322) | The graph, `core/fdip_limits.js` |
| With small fillers, 95.03% | Proven | N. Bédaride and T. Fernique, "Density of Binary Disc Packings: The 9 Compact Packings", [arXiv:2002.07168](https://arxiv.org/abs/2002.07168). This ratio was settled before them; they cite A. Heppes (2000, 2003) and T. Kennedy, [arXiv:math/0412418](https://arxiv.org/abs/math/0412418) | The graph, `core/fdip_limits.js` |

| How densely one shape repeats on an endless plane | Proven for patterns; for shapes that look the same upside down, for every layout | L. Fejes Tóth, "Some packing and covering theorems", *Acta Scientiarum Mathematicarum* 12A (1950) 62-67; C. A. Rogers, "The closest packing of convex two-dimensional domains", *Acta Mathematica* 86 (1951) 309-321. PlayCED works its patterns out itself; the tests compare octagons and heptagons with J. Baez, [Visual Insight](https://math.ucr.edu/home/baez/visual_insight/20141015%20-%20Packing%20Regular%20Octagons.html) | "In Rows" with other shapes, `tests/test_shapes.py` |
| Pentagons cover at most (5 - √5)/3 = 92.13% | Proven in a preprint, with a computer | T. Hales and W. Kusner, "Packings of Regular Pentagons in the Plane" (2016), [arXiv:1602.07220](https://arxiv.org/abs/1602.07220) | `tests/test_shapes.py` |
| No walls are shorter than those of the honeycomb, for any way to part a plane into equal areas | Proven | T. C. Hales, "The Honeycomb Conjecture", *Discrete & Computational Geometry* 25 (2001) 1-22, [doi:10.1007/s004540010071](https://doi.org/10.1007/s004540010071), [arXiv:math/9906042](https://arxiv.org/abs/math/9906042) | the example "Why do bees build hexagons?", `data/works.json` |
| Equal balls fill at most 74.05% of endless space (π/√18), and no box can be fuller | Proven, and checked by computer; the step to a box is worked out here | T. Hales and 21 others, "A formal proof of the Kepler conjecture", *Forum of Mathematics, Pi* 5 (2017) e2, [doi:10.1017/fmp.2017.1](https://doi.org/10.1017/fmp.2017.1). Looked up 2026-12-26 | "How good is it?" in Space, `core/fdip_space.js` |
| Balls that are poured in and shaken fill about 63.7%, only poured in about 60.8% | Measured with steel balls | G. D. Scott and D. M. Kilgour, "The density of random close packing of spheres", *Journal of Physics D* 2 (1969) 863-866, [doi:10.1088/0022-3727/2/6/311](https://doi.org/10.1088/0022-3727/2/6/311); both numbers as given by C. Radin, "Random Close Packing of Granular Matter", [arXiv:0710.2463](https://arxiv.org/abs/0710.2463). Looked up 2026-12-26 | the same |
| A ball touches at most 12 others of its size | Proven | K. Schütte and B. L. van der Waerden, "Das Problem der dreizehn Kugeln", *Mathematische Annalen* 125 (1953) 325-334, [doi:10.1007/BF01343127](https://doi.org/10.1007/BF01343127). Looked up 2026-12-26 | the same |
| Best packings of 2 to 32 balls in a cube | Proven for 2 to 6 and 8 to 10, else best known then | Th. Gensane, "Dense Packings of Equal Spheres in a Cube", *Electronic Journal of Combinatorics* 11 (2004) R33, [doi:10.37236/1786](https://doi.org/10.37236/1786). Looked up 2026-12-26 | `tests/test_space.py`, to test the search |
| Primes as sums of two squares (square grid, 2D): 2, and those leaving 1 divided by 4 | Proven | Fermat (1640), first proven by Euler; [Primes as sums of squares](https://mathweb.ucsd.edu/~alina/oldcourses/2013/104a/fermatprimes.pdf), UC San Diego course notes (2013). Looked up 2026-12-28 | `core/fdip_ideas.js`, `faces/ideas.html` |
| Primes of the form a² + ab + b² (honeycomb, 2D): 3, and those leaving 1 divided by 3 | Proven | B. Battseren and B. Gombodorj, "A quadratic form of p = 3k + 1 primes", [arXiv:2511.19763](https://arxiv.org/abs/2511.19763) (classical result, Eisenstein integers). Looked up 2026-12-28 | `core/fdip_ideas.js`, `faces/ideas.html` |
| Sums of three squares (cubic grid, 3D, and FCC 3D): every whole number except 4ᵃ(8b + 7) | Proven | A.-M. Legendre (1797-1798), as cited in [Factorials and Legendre's three-square theorem](https://arxiv.org/abs/2101.01567), [arXiv:2101.01567](https://arxiv.org/abs/2101.01567) (Theorem 2.1). Looked up 2026-12-28 | `core/fdip_ideas.js`, `faces/ideas.html` |
| Sums of four squares (square grid, 4D): every whole number | Proven | J.-L. Lagrange (1770), treated alongside the three-square theorem in [The three-square theorem of Gauss and Legendre](https://www.cambridge.org/core/journals/mathematical-gazette/article/threesquare-theorem-of-gauss-and-legendre/F5E4C8F7CD8BEC11CCB4F89488414648), *Mathematical Gazette* (2020). Looked up 2026-12-28 | `core/fdip_ideas.js`, `faces/ideas.html` |
| D4 is the densest lattice packing in four dimensions (61.69%) | Proven for lattices (general packing claim in a 2026 preprint, not peer-reviewed) | A. Korkine and G. Zolotarev (1872), cited in [An extension of the semidefinite programming bound for spherical codes](https://arxiv.org/abs/1903.05767), [arXiv:1903.05767](https://arxiv.org/abs/1903.05767). Looked up 2026-12-28 | `core/fdip_ideas.js`, `faces/ideas.html` |

The smallest circle around 2 to 14 and 19 circles is proven, by these people:

| Circles | Source |
|---|---|
| Up to 7 | R. L. Graham, "Sets of points with given minimum separation (Solution to Problem E1921)", *American Mathematical Monthly* 75 (1968) 192-193 |
| 8, 9, 10 | U. Pirl, "Der Mindestabstand von n in der Einheitskreisscheibe gelegenen Punkten", *Mathematische Nachrichten* 40 (1969) 111-124 |
| 11 | H. Melissen, "Densest packings of eleven congruent circles in a circle", *Geometriae Dedicata* 50 (1994) 15-25 |
| 12, 13, 19 | F. Fodor, "The Densest Packing of 12 Congruent Circles in a Circle", *Beiträge zur Algebra und Geometrie* 41 (2000) 401-409; "... 13 ...", the same journal 44 (2003) 431-440; "... 19 ...", *Geometriae Dedicata* 74 (1999) 139-145 |
| 14 | D. Ekanayake and D. LaFountain, "[Tight partitions for packing circles in a circle](https://ijpam.uniud.it/online_issue/202451/10%20Ekanayake-LaFountain.pdf)", *Italian Journal of Pure and Applied Mathematics* 51 (2024) 115-136 |

Sizes in the examples:

| What | Source | Used in |
|---|---|---|
| A quarter is 24.26 mm across | [United States Mint](https://www.usmint.gov/learn/coins-and-medals/circulating-coins/quarter) | `plugins/examples.js`, "Quarters on a round tray" |
| An A4 sheet is 210 by 297 mm; Letter is 216 by 279 mm, which is 8.5 by 11 inches | ISO 216 and ANSI X3.151, as given by M. Kuhn, "[International standard paper sizes](https://www.cl.cam.ac.uk/~mgk25/iso-paper.html)" | `faces/home.json`, the ready-made things |
| Room between wind turbines: 5 to 9 rotor widths along the wind, 3 to 5 across; the example uses 7 and 4 | [University of Strathclyde](https://www.esru.strath.ac.uk/EandE/Web_sites/05-06/wind_resource/wind/wind04.html), a teaching page without a reference of its own. Real farms, such as Nysted with 10.3 and 5.8: R. J. A. M. Stevens, "Dependence of optimal wind turbine spacing on wind farm length", *Wind Energy* 19 (2016) 651-663, [arXiv:1707.01808](https://arxiv.org/abs/1707.01808) | `plugins/examples.js`, "A wind farm at sea" |

## Methods we use

| What | Source | Used in |
|---|---|---|
| The swirl: unit n at distance √n, turned by the golden angle | H. Vogel, "A better way to construct the sunflower head", *Mathematical Biosciences* 44 (1979) 179-189, [doi:10.1016/0025-5564(79)90080-4](https://doi.org/10.1016/0025-5564%2879%2990080-4) | The "Swirl" formula. Snapping, gap filling and clumping are our own |
| Balls that fall and roll over the others until they lie still | W. M. Visscher and M. Bolsterli, "Random Packing of Equal and Unequal Spheres in Two and Three Dimensions", *Nature* 239 (1972) 504-507, [doi:10.1038/239504a0](https://doi.org/10.1038/239504a0). The idea; how it is worked out here is our own. Looked up 2026-12-26 | "Poured in", `core/fdip_space.js` |
| Shifts and directions that spread evenly when rows, layers and balls try other places | M. Roberts, "[The Unreasonable Effectiveness of Quasirandom Sequences](https://extremelearning.com.au/unreasonable-effectiveness-of-quasirandom-sequences/)" (2018) | `rowArrangement` in `core/fdip_kernel.js`, `core/fdip_space.js`, `arrange` in `core/fdip_shapes.js` |
| Where one shape may touch another: the "no-fit polygon", from sums of their corners | J. A. Bennell and J. F. Oliveira, "The geometry of nesting problems: A tutorial", *European Journal of Operational Research* 184 (2008) 397-415, [doi:10.1016/j.ejor.2006.11.038](https://doi.org/10.1016/j.ejor.2006.11.038); they credit Y. Stoyan and L. Ponomarenko (1977) | `noGo` in `core/fdip_shapes.js` |
| Different things in one box: each as low as it can go, into gaps between others too, and many orders tried | E. K. Burke, R. S. R. Hellier, G. Kendall and G. Whitwell, "A New Bottom-Left-Fill Heuristic Algorithm for the Two-Dimensional Irregular Packing Problem", *Operations Research* 54 (2006) 587-601, [doi:10.1287/opre.1060.0293](https://doi.org/10.1287/opre.1060.0293). Only the idea; the columns and the search are our own. Looked up 2026-12-26 | `core/fdip_box.js` |
| Blocks: ready-made ones first, few kinds, and choices set apart from arithmetic by color | Google, "[Block design](https://developers.google.com/blockly/guides/design/blocks)", from the guides of Blockly. Only the advice; no code of it is used. Looked up 2026-12-26 | `core/fdip_blocks.js`, `faces/blocks.html` |
| 25 mm of foam along the walls to start with | Pelican, "[1062 Pick N Pluck Foam Insert](https://business.pelican.com/us/en/product/Accessories/1062)": at least one inch between equipment and case. Looked up 2026-12-26 | `core/fdip_box.js` |
| Rows in which every second unit stands upside down | G. Kuperberg and W. Kuperberg, "Double-lattice packings of convex bodies in the plane", *Discrete & Computational Geometry* 5 (1990) 389-397, [doi:10.1007/BF02187800](https://doi.org/10.1007/BF02187800). The search for the best one is our own | `pattern` in `core/fdip_shapes.js` |
| Cutting a drawn shape into convex pieces | Cutting off ears: G. H. Meisters, "Polygons Have Ears", *American Mathematical Monthly* 82 (1975) 648-651, [doi:10.2307/2319703](https://doi.org/10.2307/2319703). Joining the triangles again: S. Hertel and K. Mehlhorn, "[Fast triangulation of the plane with respect to simple polygons](https://hdl.handle.net/11858/00-001M-0000-0024-4040-4)", *Information and Control* 64 (1985) 52-76 | `core/fdip_shapes.js` |
| Smallest circle around a layout | E. Welzl, "Smallest enclosing disks (balls and ellipsoids)", *Lecture Notes in Computer Science* 555 (1991) 359-370, [doi:10.1007/BFb0038202](https://doi.org/10.1007/BFb0038202) | `circleAround` in `fdip_host.py`, `around` in `core/fdip_coins.js` |
| Hull around a drawn border | A. M. Andrew, "Another efficient algorithm for convex hulls in two dimensions", *Information Processing Letters* 9 (1979) 216-219 | `core/fdip_limits.js`, `core/fdip_shapes.js` |
| Fewer corners on a line drawn by hand or found in a picture | U. Ramer, *Computer Graphics and Image Processing* 1 (1972) 244-256, [doi:10.1016/S0146-664X(72)80017-0](https://doi.org/10.1016/S0146-664X%2872%2980017-0); D. H. Douglas and T. K. Peucker, *Cartographica* 10 (1973) 112-122, [doi:10.3138/FM57-6770-U75U-7727](https://doi.org/10.3138/FM57-6770-U75U-7727) | `core/fdip_board.js` |
| Bodies as a rule that gives a distance: joining, cutting and following a line of sight until it meets one | J. C. Hart, "Sphere tracing: a geometric method for the antialiased ray tracing of implicit surfaces", *The Visual Computer* 12 (1996) 527-545, [doi:10.1007/s003710050084](https://doi.org/10.1007/s003710050084). Looked up 2026-12-27 | `core/fdip_solid.js` |
| The surface of a body as faces, with sharp edges | T. Ju, F. Losasso, S. Schaefer and J. Warren, "[Dual contouring of Hermite data](https://people.engr.tamu.edu/schaefer/research/dualcontour.pdf)", *ACM Transactions on Graphics* 21 (2002) 339-346. Looked up 2026-12-27 | `surface` in `core/fdip_solid.js` |
| Air on a grid of cells, with how far each face between two cells is open | Y. T. Ng, C. Min and F. Gibou, "An efficient fluid-solid coupling algorithm for single-phase flows", *Journal of Computational Physics* 228 (2009) 8807-8829, [doi:10.1016/j.jcp.2009.08.032](https://doi.org/10.1016/j.jcp.2009.08.032). Looked up 2026-12-27 | `flow` in `core/fdip_air.js` |
| Solving for the air in steps | M. R. Hestenes and E. Stiefel, "[Methods of Conjugate Gradients for Solving Linear Systems](https://nvlpubs.nist.gov/nistpubs/jres/049/jresv49n6p409_A1b.pdf)", *Journal of Research of the National Bureau of Standards* 49 (1952) 409-436. Looked up 2026-12-27 | the same |
| When a graphics chip pays, and how to use it from a page: data that stays there, groups of 256, sums read back only now and then, and a check because it rounds differently | Google, "[Running parallel computations on the GPU](https://developer.chrome.com/docs/modern-web-guidance/guides/performance/data-parallel-computation)", Chrome for Developers. Only the advice; no code of it is used. Looked up 2026-12-27 | `core/fdip_lanes.js` |
| Machine code in a browser gives the same bits on every computer, except inside "not a number" | WebAssembly, "[Nondeterminism in WebAssembly](https://www.webassembly.org/docs/nondeterminism/)". Looked up 2026-12-27 | `core/fdip_lanes.js`, `core/fdip_sums.js` |
| Long sums that keep what rounding loses | A. Klein, "A Generalized Kahan-Babuška-Summation-Algorithm", *Computing* 76 (2006) 279-293, [doi:10.1007/s00607-005-0139-x](https://doi.org/10.1007/s00607-005-0139-x), after W. Kahan, I. Babuška and A. Neumaier. Looked up 2026-12-27 | `core/fdip_sums.js` |
| Ideal air around a ball, the case with a known answer: at its side the pressure is 1 - 9/4, so the air runs 1.5 times as fast | S. Hayashibara, [lecture note on flow over a sphere](https://eaglepubs.erau.edu/app/uploads/sites/21/2025/03/KEY-CONCEPT-C-4-2.pdf), Embry-Riddle Aeronautical University (2025). Looked up 2026-12-27 | `tests/test_bodies.py`, to test the air |
| Firing orders 1-3-4-2 and 1-5-3-6-2-4 | Wikipedia, "[Firing order](https://en.wikipedia.org/wiki/Firing_order)". Looked up 2026-12-27 | "As in a car engine", `core/fdip_wheel.js` |
| Words on the strings of a web, and one question in its middle | J. D. Novak and A. J. Cañas, "[The Theory Underlying Concept Maps and How to Construct and Use Them](http://cmap.ihmc.us/Publications/ResearchPapers/TheoryUnderlyingConceptMaps.pdf)", Technical Report IHMC CmapTools 2006-01 (2008). Looked up 2026-12-27 | `core/fdip_work.js` |
| A walk through the web that shows where a thing belongs and moves no more than that | S. T. Moulton, S. Türkay and S. M. Kosslyn, "Does a presentation's medium affect its message? PowerPoint, Prezi, and oral presentations", *PLoS ONE* 12 (2017) e0178774, [doi:10.1371/journal.pone.0178774](https://doi.org/10.1371/journal.pone.0178774). Studied only; paid for by the maker of one of the programs | "Presentation" in Report |
| A number in a text that knows its calculation, because numbers copied by hand often do not agree | M. B. Nuijten, C. H. J. Hartgerink, M. A. L. M. van Assen, S. Epskamp and J. M. Wicherts, "The prevalence of statistical reporting errors in psychology (1985-2013)", *Behavior Research Methods* 48 (2016) 1205-1226, [doi:10.3758/s13428-015-0664-2](https://doi.org/10.3758/s13428-015-0664-2). Studied only | `numbers` in `core/fdip_work.js` |
| Circles that stay where they are until a person moves them | L. Findlater and J. McGrenere, "[A Comparison of Static, Adaptive, and Adaptable Menus](https://www.cs.ubc.ca/labs/edapt/papers/findlater2004.pdf)", *Proceedings of CHI 2004*, 89-96. Studied only | Planned: U.43 |
| A handle that can be seen instead of a hidden menu | K. Pernice and R. Budiu, "[Hamburger Menus and Hidden Navigation Hurt UX Metrics](https://www.nngroup.com/articles/hamburger-menus/)", Nielsen Norman Group (2016), and P. Laubheimer, "[Bottom Sheets](https://www.nngroup.com/articles/bottom-sheet/)", the same (2023). Studied only | `core/fdip_bar.js`, `faces/home.html` (U.42) |
| A rule beside what the machine makes of it | M. Godbolt, [Compiler Explorer](https://godbolt.org), open source since 2012. Studied only | `core/fdip_card.js`, `faces/home.html` (U.39, "Read") |
| Random numbers that can be repeated | Tommy Ettinger, [mulberry32](https://gist.github.com/tommyettinger/46a874533244883189143505d203312c) | `core/fdip_kernel.js` |
| Simulated annealing | S. Kirkpatrick, C. D. Gelatt and M. P. Vecchi, "Optimization by Simulated Annealing", *Science* 220 (1983) 671-680, [doi:10.1126/science.220.4598.671](https://doi.org/10.1126/science.220.4598.671) | `experiments/qubo_ref/qubo_ref.py` |
| Colors that stay apart for eyes that see red and green alike | M. Okabe and K. Ito, [Color Universal Design](https://jfly.uni-koeln.de/color/) (2002, revised 2008). Looked up 2026-12-26 | `faces/face.css`, some of them lighter or darker to be read on their ground |
| What such eyes see, to test those colors | G. M. Machado, M. M. Oliveira and L. A. F. Fernandes, "A Physiologically-based Model for Simulation of Color Vision Deficiency", *IEEE Transactions on Visualization and Computer Graphics* 15 (2009) 1291-1298, [tables](https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html). Looked up 2026-12-26 | `tests/test_look.py`, `core/fdip_palette.js` |
| Red and green look alike to about 8 in 100 men of European descent, and to fewer elsewhere | J. Birch, "Worldwide prevalence of red-green color deficiency", *Journal of the Optical Society of America A* 29 (2012) 313-320, [abstract](https://pubmed.ncbi.nlm.nih.gov/22472762/). Looked up 2026-12-26 | The tips of "Your own colors", `core/fdip_palette.js` |

## Standards and file formats

| What | Source | Used in |
|---|---|---|
| One exact way to write JSON, so files can be compared | [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785), JSON Canonicalization Scheme | `core/fdip_kernel.js`, `tools/canonical.py` |
| SHA-256 checksums | NIST, [FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) | `core/fdip_kernel.js` |
| STL, faces for a 3D printer | [STL file format family](https://loc.gov/preservation/digital/formats/fdd/fdd000504.shtml), Library of Congress. Looked up 2026-12-27 | `stl` in `core/fdip_solid.js` |
| DXF, the format of AutoCAD release 12 | Autodesk's [DXF reference](https://help.autodesk.com/cloudhelp/2018/ENU/AutoCAD-DXF/files/index.htm) for later releases, and files read back with [ezdxf](https://ezdxf.readthedocs.io/) | `core/fdip_cut.js` |
| How much brighter text has to be than its ground | W3C, [Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/), 1.4.3 and 1.4.11, and the limit for flashing in 2.3.1 | `faces/face.css`, `tests/test_look.py`, `core/fdip_palette.js` |
| SVG | W3C, [Scalable Vector Graphics](https://www.w3.org/TR/SVG11/) | `core/fdip_cut.js` |

## Ideas in the experiments

| What | Source | Used in |
|---|---|---|
| The MIU puzzle | Douglas R. Hofstadter, *Gödel, Escher, Bach* (1979). From memory, not looked up | `experiments/systems/miu.py` |
| Radiation in quantum chips | Seven papers, listed in [IDEAS 19.7](IDEAS.md#197-references-looked-up-2026-12-21) | `experiments/shielding/`, a toy model |

## Tools

PlayCED itself needs only Python and a browser. Development also uses [Playwright](https://playwright.dev/), [Pillow](https://python-pillow.github.io/) and [Node.js](https://nodejs.org/),
to test it and to take the pictures. Who helped to build it, with the model and the releases, is on the citation page (Home, "Citations") and in [IDEAS.md](IDEAS.md). Ongoing prompt, idea, model, and `built_on` lineage entries live in `data/prompt_log.json` (managed with `tools/log_prompt.py`).

## Adding a source

Whoever adds a number, a table or a method from someone else adds a line here in the same change: who, what, when, a link, and where it is used.
Say whether it is proven or best known. Data files name their source inside as well. A test checks that every link in `core/` and `data/` is also here.
The same work goes to the citation page as a reference (`data/citations.json`), also when a method was only studied. No release is made while the two differ.
