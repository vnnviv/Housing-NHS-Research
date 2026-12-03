# Reading notes: the sources left unread on 2026-11-27

Written 2026-12-03. Closes the "Not read" list in `docs/prior-work-review.md`. Each entry:
what it did, what was checked, and what it changes here.

## Perkins, Rieger, Spader, Herbert (*Cityscape* 22(1), 2020), published version

Read on huduser.gov (vol22num1/ch5.pdf). The assumptions match the 2019 working paper used
in `literature_alignment.py`: 3.5% down; 31% front-end and 43% back-end; 4.5% (December
2013); 3% closing costs financed (principal 99.5% of value); state effective property tax
rates from Walczak (2015); insurance 0.35% and mortgage insurance 0.85% of property value
(p. 157, footnote 13). HOME median assistance $19,000, about 70% under $50,000 (p. 154).
Wilson and Callis and Barakova et al. figures cited as used here (p. 151).

Checks that did not resolve cleanly; verify in the exhibit before quoting:
- Price-to-income 5 or above: "fully one-third" need over $100,000 is stated in the text. The
  23% over $250,000 comes from a table whose layout did not survive extraction.
- "6.6 million" in the $25,000-$100,000 band versus 12% of 51.19 million (about 6.1 million).
- Theodos et al. is cited as 2017 in the text and 2015 in footnote 4.

**Changes here:** none to the method. Cite the published version and the page numbers above.

## Wilson and Callis (Census Bureau, H121/13-02, 2013): who could afford to buy in 2009

Read the original. A "modestly priced home" is the 25th percentile of owner-occupied values
in the respondent's state and metro or nonmetro area; financing is a conventional, fixed-rate
30-year loan with 5% down. Data: 2008 SIPP panel, May to November 2009. About 74% (+/- 1.0) of
renter families who could not afford such a home were disqualified for more than one reason.
The 1.8% (income only) and 24.8% (cash only) splits are in web table 3-5, which was not
reached; they stay attributed to Perkins et al.'s citation.

**Changes here:** the reconciliation paragraph in `docs/prior-work-review.md` holds. Add
that their unit is a household failing a qualification test at the 25th percentile, which
counts who fails, not the size of the shortfall.

## Barakova, Bostic, Calem, Wachter (*Journal of Housing Economics* 12(4), 2003)

Read the working paper. Survey of Consumer Finances 1989, 1995 and 1998, imputed credit
scores. Sample: recent movers (two years or less at the address), heads aged 21 to 50. In
1998, relaxing the wealth constraint raises predicted ownership 62%, credit 10%, income 3%
(Table 6); the wealth effect was 98% in 1989 and 74% in 1995. **The income constraint is not
statistically significant in any year.**

**Changes here:** strengthens the reconciliation. Their period, 1989-98, had price-to-income
ratios far below Compton's 4 to 5, and the income effect is measured across all recent movers,
not households at a program cap. Say both.

## Herbert and Tsen (*Cityscape* 9(2), 2007)

Hazard model of renter-to-owner transitions, 1996 SIPP panel (November 1996 to February
2000). Simulates grants of $1,000, $5,000 and $10,000 added to liquid assets. The first $1,000
of savings has the largest effect; above $20,000 none is significant. A $10,000 grant raises
low-income renters' buying over three years by about 41%. National only; favorable rates.

**Changes here:** this is the strongest statement of the opposite view (small cash help
matters most). It was true for the marginal renter in 1997-2000 at national prices. At Compton
prices the cash gap is a small share of the total (`LITERATURE-ALIGNMENT.md` section D), so the
two results describe different margins. Cite it, do not argue with it.

## Theodos et al. (Urban Institute, 2017): evaluation of shared equity programs

Nine programs, 683 applicants, June 2012 to June 2014. Applicants averaged 51% of AMI. Buyers
through shared equity (36% of applicants) **received subsidies averaging 39% of the home's
value**, put down about $11,000 (5% of market value), and financed 57% of market value.

**Changes here, and a caveat on `LITERATURE-ALIGNMENT.md` section B.** The program classes
there use Perkins et al.'s dollar band ($25,000-$100,000) for shared equity. As a share of
value, the evaluated programs delivered about 39%. At the HUD low cap and 30%, the Compton
25th-percentile gap (about $203,000) is 35% of price. In dollars it is "beyond typical shared
equity"; as a share of value it is what deep shared-equity programs have delivered. State
both. The dollar band understates what the model does in high-cost markets.

## CalHFA: Dream For All annual report FY2024-25 (January 2026) and board handout (December 2025)

Report, p. 9: "CalHFA has reviewed the estimated housing affordability at these income
levels," adding that the lower limits may be challenging in high-cost areas while median prices
are largely affordable for most of the state. Limits are approximately 120% of AMI; household
size used is not stated in the report. Statewide: average Dream For All loan $116,000, average
sales price about $602,000 (p. 14). Borrower income: nearly 30% under $100,000, nearly 60%
under $125,000, over 80% under $150,000 (p. 17). No Compton or South LA figures; LA figures in
Figure 2 could not be attributed reliably.

Board handout: the eligibility screen is county-based. Ceiling: the program limit (120% of
AMI, household size 8). **Floor: the 10th percentile of county FHA borrower income.** Data: UC
Consumer Credit Panel, ACS, HMDA; 1.54 borrowers per mortgage. No price, rate or ratio
assumptions stated.

**Changes here.** (1) CalHFA's floor is an empirical buyer-income percentile, not a
price-based affordability test. This project's required income at local prices is a different
quantity, which sharpens contribution 2 in `docs/prior-work-review.md`. (2) The statewide
average Dream For All sale (about $602,000) and loan ($116,000) are close to the Compton
25th-percentile home ($580,700) and the modeled contribution ($116,140), so the section E check
in `LITERATURE-ALIGNMENT.md` is at a representative program home, not an outlier.

## Sources

- Perkins et al. (2020), published. https://www.huduser.gov/PORTAL/periodicals/cityscpe/vol22num1/ch5.pdf
- Wilson and Callis (2013). https://www.census.gov/library/publications/2013/demo/h121_13-02.html
- Barakova et al. (2003), working paper. https://realestate.wharton.upenn.edu/wp-content/uploads/2017/03/410.pdf
- Herbert and Tsen (2007). https://www.huduser.gov/PORTAL/periodicals/cityscpe/vol9num2/ch5.pdf
- Theodos et al. (2017). https://www.urban.org/research/publication/affordable-homeownership
- CalHFA Dream For All Annual Report FY2024-25. https://cloud.calhfa.ca.gov/about/press/reports/DFA-Report-2026-01.pdf
- CalHFA board handout, 2025-12-11. https://calhfa.ca.gov/about/events/board-meetings/books/2025/20251211/202501211-handout-3.pdf
