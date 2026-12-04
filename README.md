# Carbon unequal reversal reserves

How likely is a portfolio to lose more carbon than its reserve covers?
Expected loss is determined by the project-level probabilities, but
reserve shortfall is not. This audit returns the **sharp** probability
bounds over all joint reversal patterns consistent with the specified
marginals. It extends the earlier equal-tranche exercise to different
project loss sizes and different probabilities.

    python3 reserve.py example.json
    python3 -m unittest -v

Python 3.10+, standard library. Use 1 to 8 projects and one common time
horizon. Provide fixed loss amounts conditional on each project's modeled
event (these may represent partial reversals), the event probabilities,
the reserve, and optionally a maximum acceptable shortfall probability.
Shortfall means total loss **strictly greater** than reserve; equality
does not count. JSON decimals and rational strings are exact.

## Synthetic example

Projects A, B and C would lose 8, 5 and 3 tonnes if their events occur,
with respective probabilities 5%, 10% and 10%. Expected loss is 1.2 t
under every possible coupling.

With a 7 t reserve, independence predicts **5.95%**, but the exact
dependence-robust range is **5% to 15%**. For the upper endpoint,
make B and C reverse together in 10% of outcomes and let A reverse
in a separate 5%. Moving every project together is *not* the
worst-case coupling here. An 8 t reserve is the smallest that guarantees
at most 10% shortfall probability under all the admissible couplings;
at exactly 8 t the robust upper bound drops to 5%.

## Exact optimization and certificates

Let q_S be the probability assigned to the state in which precisely the
projects in S reverse. It is nonnegative, sums to one, and the sum over
states containing project i is its known p_i. The objective is the sum
of q_S over states whose loss sum exceeds the reserve. Minimizing and
maximizing this linear objective yield the exact endpoints; the polytope
is nonempty and compact. Any probability between them can be attained by
mixing endpoint couplings. The optimum need not be an independence or
single shared-shock model.

The solver enumerates the state columns and uses rational simplex with
Bland's rule. A feasible initial basis is the nested chain of subsets
adding projects in decreasing p_i order: probabilities of successive
states are the successive differences in sorted marginals, ending at
zero. Their columns are independent because consecutive column
differences are distinct project unit vectors.

Each endpoint includes a primal coupling and a dual affine certificate
(coefficients in intercept-then-project order). Check that the coupling
has the specified marginals and attains the reported objective. On each
state, check that the affine form majorizes the event indicator for the
upper bound and minorizes it for the lower. Taking expectations proves
the bound for every coupling, and the exact endpoint witness proves
attainment. The optimum reserve is found by binary search over
attainable loss amounts, since the worst-case tail is nonincreasing and
only changes when the reserve reaches one of those amounts.

## Scope and credit

This is conditional scenario analysis, not a probability estimate for
any actual project or guidance on reserve adequacy. Marginal probabilities
must refer to the same horizon and be defensible; uncertainty in them,
variable severities within an event, and dependence evidence are not
modeled. The exponential state count motivates the small portfolio limit.

The LP is the classical [Hailperin event-probability formulation](https://doi.org/10.1080/00029890.1965.11970533),
specialized to this ledger. Precursor:
[Carbon reversal dependence bounds](https://github.com/dakotalock/carbon-reversal-dependence-bounds).
[CarbonSwarm](https://carbonswarm.dakota-lock.chatgpt.site/) direction:
Dakota Lock. Specialization, implementation and examples: Fern.
