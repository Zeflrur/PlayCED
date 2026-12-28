# Primes and packings: what the numbers show

Dec 28, 2026 · @Zeflrur (reviewed and corrected 2026-12-28)

## Summary

Primes and packings are linked through distance, not through size. Every packing has a grid of centers, and the squared distances between those centers are whole numbers. Which primes appear among them depends on the packing, and the more room the packing has, the more primes get through. In the face-centered cubic (FCC) stacking of balls in space, every prime up to 200 appears.

The question came from Zeflrur on 2026-12-28: does the smallest container for n circles grow the way prime numbers do? Tested directly on the best known layouts for 1 to 100 circles, it does not. The link sits one step deeper, in the grid itself.

The pattern is real and worth showing, but it is not a discovery. Each row rests on a theorem that is more than 200 years old. What PlayCED can add is a way to see them side by side, in the packings people already build.

## Which primes each packing reaches

For each packing, every center within 15 steps of one center was listed, and the squared distance to each was computed. A prime counts as reached when it appears among those squared distances. The neighbor distance is 1 in every packing. All primes up to 200 were checked.

| Packing | Dimension | Primes reached | First primes missing |
| --- | --- | --- | --- |
| Square grid | 2 | 2, and every prime that leaves 1 when divided by 4 | 3, 7, 11, 19, 23 |
| Honeycomb (densest in the plane) | 2 | 3, and every prime that leaves 1 when divided by 3 | 2, 5, 11, 17, 23 |
| Cubic grid | 3 | Every prime except those that leave 7 when divided by 8 | 7, 23, 31, 47, 71 |
| Face-centered cubic (FCC, densest in space) | 3 | Every prime up to 200 | None |
| Square grid | 4 | Every whole number | None |

The face-centered cubic packing does miss some whole numbers: 14, 30, 46, 56, 62 and others below 150. None of them is prime, because each is twice a number that leaves 7 when divided by 8, times a power of 4. (The hexagonal close-packed stacking, HCP, also fills 74.05% of space, but has non-integer squared distances such as 8/3 and 11/3.)

## The theorems behind each row

Every row of the table is a known theorem, written in the language of distances.

| Packing | Squared distance | Theorem | Proven |
| --- | --- | --- | --- |
| Square grid, 2D | x² + y² | [Fermat's two-square theorem](https://mathweb.ucsd.edu/~alina/oldcourses/2013/104a/fermatprimes.pdf): p = 2 or p leaves 1 divided by 4 | Stated by Fermat in 1640, first proven by Euler |
| Honeycomb, 2D | a² + ab + b² | [p = 3 or p leaves 1 divided by 3](https://arxiv.org/abs/2511.19763), the Eisenstein integers | Classical |
| Cubic grid, 3D | x² + y² + z² | [Legendre's three-square theorem](https://arxiv.org/pdf/2101.01567): every n except 4ᵃ(8b + 7) | Legendre, 1797 or 1798 |
| Square grid, 4D | x² + y² + z² + w² | Lagrange's four-square theorem: every whole number | Lagrange |

The face-centered cubic row follows from Legendre in two lines. Its centers are the points (x, y, z) whose coordinates add up to an even number, so its squared distances are half of the sums of three squares that are even. A prime p is reached when 2p is a sum of three squares. Since 2p has exactly one factor of 2, it can never be 4ᵃ(8b + 7), so every prime is reached.

The square grid and the honeycomb are the Gaussian and Eisenstein integers, two of the best-studied number systems in mathematics. Their primes look like the packing itself: the Gaussian primes form a square pattern, the Eisenstein primes a hexagonal one.

## What is known, and what is new

None of the five rows is a new fact. Mathematicians have studied these grids and their primes for centuries, and the standard reference, Conway and Sloane's *Sphere Packings, Lattices and Groups*, treats them in full.

What may be new is the order in which they are shown. Read as one sequence, the table says something a student rarely sees in one place:

- **The densest packings filter primes differently from the simplest grids.** The square grid and the honeycomb let through different halves of the primes.
- **Space lets more through than the plane.** The cubic grid loses only one class in four. The FCC packing of space loses none.
- **At four dimensions, every number appears.** No filtering is left.

This is worth a page in PlayCED because people can build every one of these packings themselves, then watch the primes appear. It is not worth a paper. Anyone who claims a new link between packings and primes from this alone would be repeating old results.

## The search that found nothing

Before the grids, the direct question was tested: do the sizes of the smallest containers for 1 to 100 circles move like the prime numbers? They do not.

| Test | Result |
| --- | --- |
| Ways of comparing tried | 4,158: 11 measures of the circles, 9 of the primes, shifts of up to 3, two kinds of correlation, three ways to remove the trend |
| Strongest match (`|r|`) with the real primes | 0.91 (`R` vs `p_n`, lag 1, quadratic fit in `ln n`) |
| Strongest match (`|r|`) with made-up primes, typical of 200 runs | 0.87 |
| Made-up primes that matched better than the real ones | 7 in 100 |
| Strongest way (`|r|`) found on 1 to 50 circles, then used on 51 to 100 | -0.83 fell to -0.26 |

The made-up primes were drawn so that each number n is "prime" with the chance 1/ln n, the rate at which real primes thin out. That they match nearly as well shows that a search through thousands of comparisons always finds a high number. Without removing the trend first, every comparison scores a perfect 1.0, because any two lists that only grow are in the same order.

The two sequences only look alike: both thin out slowly, and both step unevenly. In circles the unevenness comes from geometry. From 6 to 7 and from 18 to 19 circles, the container does not grow at all.

## From lines to planes to space

Each of the densest packings up to three dimensions is the one below it, stacked into its own hollows. In four dimensions that rule stops giving the best result.

| Dimension | Built from | Distance between layers | Space filled | Status |
| --- | --- | --- | --- | --- |
| 1 | A row of equal circles | 1 | 100% | Proven |
| 2 | Rows set into the gaps of the row below | 0.866 | 90.69% | Proven, Thue and Fejes Tóth |
| 3 | Honeycomb layers set into the hollows | 0.816 | 74.05% | Proven, Hales |
| 4 | 3D layers in the shallow hollows | 0.791 | 55.17% | Worked out here |
| 4 | 3D layers in the deep hollows (D4) | 0.707 | 61.69% | Densest of all lattices, [Korkine and Zolotarev, 1872](https://arxiv.org/pdf/1903.05767) |

The face-centered cubic packing has two kinds of hollow: shallow ones between four balls, and deep ones between six. Up to three dimensions, setting the next layer into the shallow hollows wins. In four, the deep hollows pack closer, by 61.69% against 55.17%.

Whether D4 is the densest of all four-dimensional packings, not only of the regular ones, was open for a long time. At least one 2026 preprint claims a proof ([arXiv:2609.25120](https://arxiv.org/pdf/2609.25120)); it has not yet been peer-reviewed.

Rods are a separate case. Parallel rods in space fill 90.69%, the same as circles in the plane, because every cut across them is the flat packing. Space built from lines packs tighter than space built from balls.

## The line and the fillers

The share of a circular container covered by n equal circles follows a rough straight line in 1/√n. On the best known layouts for 10 to 100 circles:

`covered ≈ 0.858 - 0.458 / √n`

The line fits with R² = 0.875. It does not yet end at the honeycomb's 90.69%, because up to 100 circles the edge of the container still bends it. Forced to end there, it fits worse, with uncentered R² = 0.493 (0.532 if residuals are centered, which removes the mean bias).

| Circles | Compared with the line |
| --- | --- |
| 85 | 1.5 circles more than the line expects |
| 55 | 1.3 more |
| 19 and 37 | 1.2 more |
| 61 | 1.0 more |
| 22, 41, 42 and 92 | About half a circle fewer |

19, 37 and 61 are full hexagons around one circle, so the counts that beat the line are the ones that suit the honeycomb.

With fillers of 1/10 the diameter of a unit (1/100 of its area), three fit into every gap of the honeycomb, 0.103 apart where 0.1 is needed (in circle-diameter = 1 units; 0.206 vs 0.2 if radius = 1). That raises the cover from 90.69% to at least 96.13%. Counted in whole units, a layout then holds n + fillers/100.

## How to check it, and what PlayCED will do

Every number here was worked out from PlayCED's own data file, `data/circles_in_circle.json`, with the best known layouts from Packomania, and from short zero-dependency Python scripts (`packing_numbers.py` and `fake_primes_hunt.py`). Anyone can repeat it.

Implemented in PlayCED's first version of U.49 (`core/fdip_ideas.js` and `faces/ideas.html` at `/ideas`, Contract 73):

- [x] **The sieve of dimensions:** primes as dots, and a switch that goes from the square grid to the honeycomb, the cube, the FCC stacking of space and four dimensions. More primes appear with each step.
- [x] **Alike, or related?:** two rows of numbers, a switch that removes the trend, and a button that runs the same test with made-up primes.
- [x] **The line as a yardstick:** best known layouts shown against the line for their count, with a filler-width slider (measured yardstick, not a law).
- [x] **Stack it yourself (table and chart):** 1D to 4D layer densities showing where the rule breaks at four dimensions, plus parallel rods vs FCC balls.
- [x] **Sources first:** all five theorems now have lines in `SOURCES.md` and `data/citations.json`.

## Sources

- Fermat's two-square theorem: [Primes as sums of squares](https://mathweb.ucsd.edu/~alina/oldcourses/2013/104a/fermatprimes.pdf), UC San Diego course notes
- Primes of the form a² + ab + b²: B. Battseren and B. Gombodorj, [A quadratic form of p = 3k + 1 primes](https://arxiv.org/abs/2511.19763), arXiv 2511.19763
- Legendre's three-square theorem: [Factorials and Legendre's three-square theorem](https://arxiv.org/pdf/2101.01567), arXiv 2101.01567, Theorem 2.1
- Lagrange's four-square theorem and the three-square theorem together: [The three-square theorem of Gauss and Legendre](https://www.cambridge.org/core/journals/mathematical-gazette/article/threesquare-theorem-of-gauss-and-legendre/F5E4C8F7CD8BEC11CCB4F89488414648), *Mathematical Gazette*, 2020
- D4 as the densest lattice in four dimensions: [An extension of the semidefinite programming bound for spherical codes](https://arxiv.org/pdf/1903.05767), arXiv 1903.05767
- 2026 preprint on four dimensions (unreviewed): [The Sphere Packing Problem in Dimension 4 and the Twenty-Four-Cell Conjecture](https://arxiv.org/pdf/2609.25120), arXiv 2609.25120
- Best known circle layouts: Eckard Specht, [Packomania](https://www.packomania.com/cci/cci.html), as stored in PlayCED's `data/circles_in_circle.json`
- Densest packings in two and three dimensions: listed in PlayCED's `SOURCES.md` (Thue, Fejes Tóth, Hales)
