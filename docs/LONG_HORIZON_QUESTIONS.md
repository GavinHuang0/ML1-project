# Eight-round study question list

Eighty prospectively authored questions in forty declared groups, two variants each. Close mathematical transfers are explicitly labeled. This is a curated holdout relative to both inspected repository banks, not a claim of new mathematical skills or absence from pretraining. Answers and witness expressions are omitted.

## Reasoning

### long-v1-reasoning-01-01 — Color-dependent choice of the second urn

Novelty class: `distinct_dependency`.

Urn A contains 3 red and 5 blue balls; B contains 5 red and 2 blue. Draw uniformly from A and return the ball. If it was red, draw next from B; if blue, draw next from A. All urns are mixed before a draw. What is the probability the second ball is red?

### long-v1-reasoning-01-02 — Color-dependent choice of the second urn

Novelty class: `distinct_dependency`.

Urn A contains 4 red and 6 blue balls; B contains 6 red and 3 blue. Draw uniformly from A and return the ball. If it was red, draw next from B; if blue, draw next from A. All urns are mixed before a draw. What is the probability the second ball is red?

### long-v1-reasoning-02-01 — Two unobserved transfers followed by a final draw

Novelty class: `close_transfer`.

Urn A has 3 red and 5 blue balls; B has 5 red and 2 blue. Transfer one uniformly chosen ball from A to B, mix B, then transfer one uniformly chosen ball from B back to A. Neither transferred color is observed. Mix A and draw uniformly from A. What is the probability this final ball is red?

### long-v1-reasoning-02-02 — Two unobserved transfers followed by a final draw

Novelty class: `close_transfer`.

Urn A has 4 red and 6 blue balls; B has 6 red and 3 blue. Transfer one uniformly chosen ball from A to B, mix B, then transfer one uniformly chosen ball from B back to A. Neither transferred color is observed. Mix A and draw uniformly from A. What is the probability this final ball is red?

### long-v1-reasoning-03-01 — Expected number of matching unordered sample pairs

Novelty class: `distinct_dependency`.

An urn has 3 red, 5 blue and 2 green balls. Draw uniformly four times with replacement, mixing every time. Among the six unordered pairs of draw positions, count how many pairs have matching colors. What is the expected count?

### long-v1-reasoning-03-02 — Expected number of matching unordered sample pairs

Novelty class: `distinct_dependency`.

An urn has 4 red, 6 blue and 3 green balls. Draw uniformly four times with replacement, mixing every time. Among the six unordered pairs of draw positions, count how many pairs have matching colors. What is the expected count?

### long-v1-reasoning-04-01 — Index of the second success without replacement

Novelty class: `distinct_dependency`.

An urn has 3 red and 5 blue balls. Draw uniformly without replacement until the second red ball appears. What is the probability that the second red ball appears on draw 4, counting the first draw as 1?

### long-v1-reasoning-04-02 — Index of the second success without replacement

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw uniformly without replacement until the second red ball appears. What is the probability that the second red ball appears on draw 4, counting the first draw as 1?

### long-v1-reasoning-05-01 — Infer an unobserved sample size from an all-red report

Novelty class: `close_transfer`.

An urn has 3 red and 5 blue balls. A hidden rule chooses sample size 1 with probability 2/5, otherwise size 2. The chosen sample is drawn uniformly without replacement behind a screen. An observer sends only the binary message 'all red' if every sampled ball was red, otherwise 'not all red'; the count remains hidden. Given 'all red', what is the posterior probability the size was 2?

### long-v1-reasoning-05-02 — Infer an unobserved sample size from an all-red report

Novelty class: `close_transfer`.

An urn has 4 red and 6 blue balls. A hidden rule chooses sample size 1 with probability 3/5, otherwise size 2. The chosen sample is drawn uniformly without replacement behind a screen. An observer sends only the binary message 'all red' if every sampled ball was red, otherwise 'not all red'; the count remains hidden. Given 'all red', what is the posterior probability the size was 2?

### long-v1-reasoning-06-01 — Conditional inclusion of one individually marked ball

Novelty class: `distinct_dependency`.

An urn contains 3 red and 5 blue balls. Exactly one of the red balls has a special mark; all balls are individually distinct. Draw two uniformly without replacement. Given the pair contains at least one red ball, what is the probability the marked ball is in the pair?

### long-v1-reasoning-06-02 — Conditional inclusion of one individually marked ball

Novelty class: `distinct_dependency`.

An urn contains 4 red and 6 blue balls. Exactly one of the red balls has a special mark; all balls are individually distinct. Draw two uniformly without replacement. Given the pair contains at least one red ball, what is the probability the marked ball is in the pair?

### long-v1-reasoning-07-01 — Expected time to see both colors with a cap

Novelty class: `distinct_dependency`.

An urn has 3 red and 5 blue balls. Draw uniformly with replacement, mixing each time, until both colors have appeared or three draws have been made, whichever comes first. What is the expected number of draws actually made?

### long-v1-reasoning-07-02 — Expected time to see both colors with a cap

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw uniformly with replacement, mixing each time, until both colors have appeared or three draws have been made, whichever comes first. What is the expected number of draws actually made?

### long-v1-reasoning-08-01 — Expected number of individual balls seen

Novelty class: `close_transfer`.

An urn contains 8 individually labeled balls. Draw uniformly three times with replacement, mixing each time. What is the expected number of distinct individual labels observed?

### long-v1-reasoning-08-02 — Expected number of individual balls seen

Novelty class: `close_transfer`.

An urn contains 10 individually labeled balls. Draw uniformly three times with replacement, mixing each time. What is the expected number of distinct individual labels observed?

### long-v1-reasoning-09-01 — Infer the sampling protocol from a red pair

Novelty class: `close_transfer`.

An urn has 3 red and 5 blue balls. Choose protocol W with probability 2/5, otherwise N. W draws twice with replacement and mixing; N draws twice without replacement. All draws are uniform. The protocol is hidden. Both observed balls are red. What is the posterior probability protocol W was used?

### long-v1-reasoning-09-02 — Infer the sampling protocol from a red pair

Novelty class: `close_transfer`.

An urn has 4 red and 6 blue balls. Choose protocol W with probability 3/5, otherwise N. W draws twice with replacement and mixing; N draws twice without replacement. All draws are uniform. The protocol is hidden. Both observed balls are red. What is the posterior probability protocol W was used?

### long-v1-reasoning-10-01 — Position event conditional on a whole-sample count

Novelty class: `distinct_dependency`.

An urn has 3 red and 5 blue balls. Draw 4 balls uniformly without replacement, retaining their order. You are told exactly two of the 4 drawn balls are red. What is the probability the first two drawn balls are both red?

### long-v1-reasoning-10-02 — Position event conditional on a whole-sample count

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw 5 balls uniformly without replacement, retaining their order. You are told exactly two of the 5 drawn balls are red. What is the probability the first two drawn balls are both red?

## Evidence

### long-v1-evidence-01-01 — Posterior after an informative non-report

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=3/10. A test has positive likelihood 4/5 if Y=1 and 1/10 if Y=0. A positive test result is reported with probability 4/5; a negative result is reported with probability 1/5. Reporting is otherwise independent of Y given the test result. No report is received. What is P(Y=1|no report)?

### long-v1-evidence-01-02 — Posterior after an informative non-report

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=2/5. A test has positive likelihood 9/10 if Y=1 and 1/5 if Y=0. A positive test result is reported with probability 4/5; a negative result is reported with probability 3/10. Reporting is otherwise independent of Y given the test result. No report is received. What is P(Y=1|no report)?

### long-v1-evidence-02-01 — Infer a common fault from two positive reports

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=3/10. Independently of Y, a shared fault occurs with probability 1/10; if it occurs both tests report positive with certainty. Without the fault the tests are independent given Y, with P(A+|Y=1)=4/5, P(A+|Y=0)=1/10, P(B+|Y=1)=7/10, and P(B+|Y=0)=1/5. Both reports are positive. What is the posterior probability the shared fault occurred?

### long-v1-evidence-02-02 — Infer a common fault from two positive reports

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=2/5. Independently of Y, a shared fault occurs with probability 1/5; if it occurs both tests report positive with certainty. Without the fault the tests are independent given Y, with P(A+|Y=1)=9/10, P(A+|Y=0)=1/5, P(B+|Y=1)=4/5, and P(B+|Y=0)=3/10. Both reports are positive. What is the posterior probability the shared fault occurred?

### long-v1-evidence-03-01 — Joint posterior of hidden state and sensor type

Novelty class: `close_transfer`.

A hidden binary state Y has P(Y=1)=3/10. Independently choose sensor type A with probability 2/5, otherwise B. A has P(+|Y=1)=4/5 and P(+|Y=0)=1/10; B has P(+|Y=1)=3/5 and P(+|Y=0)=3/10. The chosen sensor is positive but its type is hidden. What is the posterior probability that BOTH Y=1 and type A was chosen?

### long-v1-evidence-03-02 — Joint posterior of hidden state and sensor type

Novelty class: `close_transfer`.

A hidden binary state Y has P(Y=1)=2/5. Independently choose sensor type A with probability 3/5, otherwise B. A has P(+|Y=1)=9/10 and P(+|Y=0)=1/5; B has P(+|Y=1)=7/10 and P(+|Y=0)=3/10. The chosen sensor is positive but its type is hidden. What is the posterior probability that BOTH Y=1 and type A was chosen?

### long-v1-evidence-04-01 — Posterior in a two-parent hidden-state network

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=3/10. Another binary state Z is independent of Y, with P(Z=1)=2/5. Let X=1 when Y and Z differ, otherwise X=0. A report has positive likelihood 4/5 if X=1 and 1/10 if X=0. The report is positive. What is P(Y=1|positive)?

### long-v1-evidence-04-02 — Posterior in a two-parent hidden-state network

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=2/5. Another binary state Z is independent of Y, with P(Z=1)=1/2. Let X=1 when Y and Z differ, otherwise X=0. A report has positive likelihood 9/10 if X=1 and 1/5 if X=0. The report is positive. What is P(Y=1|positive)?

### long-v1-evidence-05-01 — Unconditional accuracy of a three-test voting rule

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=3/10. Three tests are independent given Y, each with P(+|Y=1)=4/5 and P(+|Y=0)=1/10. Before observing any reports, a decision rule predicts state 1 if at least two reports are positive, otherwise 0. What is the probability this rule predicts the true state?

### long-v1-evidence-05-02 — Unconditional accuracy of a three-test voting rule

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=2/5. Three tests are independent given Y, each with P(+|Y=1)=9/10 and P(+|Y=0)=1/5. Before observing any reports, a decision rule predicts state 1 if at least two reports are positive, otherwise 0. What is the probability this rule predicts the true state?

### long-v1-evidence-06-01 — Posterior from a coarsened categorical measurement

Novelty class: `close_transfer`.

A hidden binary state Y has P(Y=1)=3/10. A measurement takes category 0, 1 or 2. Given Y=1, these probabilities are 1/10, 3/10, 3/5; given Y=0, they are 3/5, 3/10, 1/10. You learn only that the category is at least 1. What is P(Y=1|category at least 1)?

### long-v1-evidence-06-02 — Posterior from a coarsened categorical measurement

Novelty class: `close_transfer`.

A hidden binary state Y has P(Y=1)=2/5. A measurement takes category 0, 1 or 2. Given Y=1, these probabilities are 1/5, 3/10, 1/2; given Y=0, they are 1/2, 2/5, 1/10. You learn only that the category is at least 1. What is P(Y=1|category at least 1)?

### long-v1-evidence-07-01 — Infer a population base rate from the positive rate

Novelty class: `distinct_dependency`.

A binary-state population has unknown P(Y=1). A test has P(+|Y=1)=4/5 and P(+|Y=0)=1/10. Its overall positive probability in that population is exactly 31/100. What is P(Y=1)?

### long-v1-evidence-07-02 — Infer a population base rate from the positive rate

Novelty class: `distinct_dependency`.

A binary-state population has unknown P(Y=1). A test has P(+|Y=1)=9/10 and P(+|Y=0)=1/5. Its overall positive probability in that population is exactly 12/25. What is P(Y=1)?

### long-v1-evidence-08-01 — Infer an unknown sensitivity from a posterior target

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=3/10. A test has known P(+|Y=0)=1/10, but unknown sensitivity P(+|Y=1). The posterior probability P(Y=1|+) is exactly 3/4. What is the sensitivity?

### long-v1-evidence-08-02 — Infer an unknown sensitivity from a posterior target

Novelty class: `distinct_dependency`.

A hidden binary state Y has P(Y=1)=2/5. A test has known P(+|Y=0)=1/5, but unknown sensitivity P(+|Y=1). The posterior probability P(Y=1|+) is exactly 8/11. What is the sensitivity?

### long-v1-evidence-09-01 — Joint posterior event for two separate hidden items

Novelty class: `distinct_dependency`.

Two items have independent binary states Y_A and Y_B, each with probability 3/10 of state 1. Test noises are independent given both states. Each test has positive likelihood 4/5 in state 1 and 1/10 in state 0. Item A tests positive and item B tests negative. What is the posterior probability their true states differ?

### long-v1-evidence-09-02 — Joint posterior event for two separate hidden items

Novelty class: `distinct_dependency`.

Two items have independent binary states Y_A and Y_B, each with probability 2/5 of state 1. Test noises are independent given both states. Each test has positive likelihood 9/10 in state 1 and 1/5 in state 0. Item A tests positive and item B tests negative. What is the posterior probability their true states differ?

### long-v1-evidence-10-01 — Infer a past state using a later observation

Novelty class: `close_transfer`.

Y1 has P(Y1=1)=3/10. A binary state evolves with P(Y2=1|Y1=1)=4/5 and P(Y2=1|Y1=0)=1/5. A measures Y1 with P(A+|Y1=1)=4/5 and P(A+|Y1=0)=1/10. B measures Y2 with P(B+|Y2=1)=7/10 and P(B+|Y2=0)=1/5. Given the two states, reports are independent and each depends only on its measured state. Both reports are positive. What is P(Y1=1|A+,B+)?

### long-v1-evidence-10-02 — Infer a past state using a later observation

Novelty class: `close_transfer`.

Y1 has P(Y1=1)=2/5. A binary state evolves with P(Y2=1|Y1=1)=7/10 and P(Y2=1|Y1=0)=3/10. A measures Y1 with P(A+|Y1=1)=9/10 and P(A+|Y1=0)=1/5. B measures Y2 with P(B+|Y2=1)=4/5 and P(B+|Y2=0)=3/10. Given the two states, reports are independent and each depends only on its measured state. Both reports are positive. What is P(Y1=1|A+,B+)?

## Algebra

### long-v1-algebra-01-01 — Product from a difference and reciprocal difference

Novelty class: `close_transfer`.

Positive numbers x and y satisfy x-y=5 and 1/y-1/x=5/36. What is x*y?

### long-v1-algebra-01-02 — Product from a difference and reciprocal difference

Novelty class: `close_transfer`.

Positive numbers x and y satisfy x-y=5 and 1/y-1/x=1/10. What is x*y?

### long-v1-algebra-02-01 — Squared sum of components from symmetric constraints

Novelty class: `distinct_dependency`.

Two real numbers satisfy x+y=10 and x*y=21. What is x*x+y*y?

### long-v1-algebra-02-02 — Squared sum of components from symmetric constraints

Novelty class: `distinct_dependency`.

Two real numbers satisfy x+y=13 and x*y=36. What is x*x+y*y?

### long-v1-algebra-03-01 — Squared variable from three pairwise products

Novelty class: `distinct_dependency`.

Positive x,y,z satisfy x*y=15, x*z=21, and y*z=35. What is x*x?

### long-v1-algebra-03-02 — Squared variable from three pairwise products

Novelty class: `distinct_dependency`.

Positive x,y,z satisfy x*y=24, x*z=36, and y*z=54. What is x*x?

### long-v1-algebra-04-01 — Recover two latent initial terms from two later recurrence values

Novelty class: `distinct_dependency`.

A sequence obeys a_(n+2)=2*a_(n+1)+3*a_n. Its third term is 26 and fourth term is 73. Both initial terms are unknown. What is its first term?

### long-v1-algebra-04-02 — Recover two latent initial terms from two later recurrence values

Novelty class: `distinct_dependency`.

A sequence obeys a_(n+2)=3*a_(n+1)+4*a_n. Its third term is 44 and fourth term is 164. Both initial terms are unknown. What is its first term?

### long-v1-algebra-05-01 — Recover a component from a general two-by-two system

Novelty class: `close_transfer`.

Solve the simultaneous equations 2*x+3*y=16 and 4*x+1*y=22. What is x?

### long-v1-algebra-05-02 — Recover a component from a general two-by-two system

Novelty class: `close_transfer`.

Solve the simultaneous equations 3*x+3*y=27 and 4*x+2*y=30. What is x?

### long-v1-algebra-06-01 — Recover the ratio from an infinite sum

Novelty class: `distinct_dependency`.

An infinite geometric series has first term 3, sum 12, and ratio r with 0<r<1. What is r?

### long-v1-algebra-06-02 — Recover the ratio from an infinite sum

Novelty class: `distinct_dependency`.

An infinite geometric series has first term 4, sum 20, and ratio r with 0<r<1. What is r?

### long-v1-algebra-07-01 — Invert a composed linear-fractional map

Novelty class: `close_transfer`.

Define f(t)=(2*t+3)/(1*t+4). A positive number x satisfies f(f(x))=53/49. Find x.

### long-v1-algebra-07-02 — Invert a composed linear-fractional map

Novelty class: `close_transfer`.

Define f(t)=(3*t+4)/(1*t+5). A positive number x satisfies f(f(x))=10/7. Find x.

### long-v1-algebra-08-01 — Predict a quadratic from three values

Novelty class: `distinct_dependency`.

A polynomial of degree at most two satisfies p(0)=2, p(1)=6, p(2)=12. What is p(3)?

### long-v1-algebra-08-02 — Predict a quadratic from three values

Novelty class: `distinct_dependency`.

A polynomial of degree at most two satisfies p(0)=3, p(1)=9, p(2)=19. What is p(3)?

### long-v1-algebra-09-01 — Product from a sum and sum of cubes

Novelty class: `distinct_dependency`.

Two real numbers satisfy x+y=9 and x*x*x+y*y*y=243. What is x*y?

### long-v1-algebra-09-02 — Product from a sum and sum of cubes

Novelty class: `distinct_dependency`.

Two real numbers satisfy x+y=12 and x*x*x+y*y*y=576. What is x*y?

### long-v1-algebra-10-01 — Sum of positive solutions of an absolute-value equation

Novelty class: `distinct_dependency`.

Find all real solutions of |x-3|=5, where | | denotes absolute value. What is the sum of only the strictly positive solutions?

### long-v1-algebra-10-02 — Sum of positive solutions of an absolute-value equation

Novelty class: `distinct_dependency`.

Find all real solutions of |x-7|=2, where | | denotes absolute value. What is the sum of only the strictly positive solutions?

## Units

### long-v1-units-01-01 — Series-plus-parallel resistance topology

Novelty class: `close_transfer`.

A 2-ohm resistor is in series with a parallel pair of 6 and 3 ohms. Series resistances add; the parallel pair has reciprocal resistance 1/6+1/3. What is the total resistance in ohms?

### long-v1-units-01-02 — Series-plus-parallel resistance topology

Novelty class: `close_transfer`.

A 3-ohm resistor is in series with a parallel pair of 9 and 6 ohms. Series resistances add; the parallel pair has reciprocal resistance 1/9+1/6. What is the total resistance in ohms?

### long-v1-units-02-01 — Gauge pressure after an isothermal compression

Novelty class: `close_transfer`.

A sealed gas initially has gauge pressure 50 kPa and volume 6 litres. Atmospheric pressure is 100 kPa; absolute pressure equals gauge plus atmospheric pressure. It is compressed isothermally to 3 litres, with absolute pressure times volume constant. What is the final gauge pressure in kPa?

### long-v1-units-02-02 — Gauge pressure after an isothermal compression

Novelty class: `close_transfer`.

A sealed gas initially has gauge pressure 60 kPa and volume 8 litres. Atmospheric pressure is 100 kPa; absolute pressure equals gauge plus atmospheric pressure. It is compressed isothermally to 4 litres, with absolute pressure times volume constant. What is the final gauge pressure in kPa?

### long-v1-units-03-01 — Charging time between two state-of-charge fractions

Novelty class: `distinct_dependency`.

A battery stores 600 Wh when full. It starts at fraction 1/10 full and is charged to fraction 4/5. The charger draws constant 120 W and fraction 4/5 of this input becomes stored energy. There are no other losses. How many minutes does charging take? Use energy in Wh=power in W times hours.

### long-v1-units-03-02 — Charging time between two state-of-charge fractions

Novelty class: `distinct_dependency`.

A battery stores 800 Wh when full. It starts at fraction 1/5 full and is charged to fraction 4/5. The charger draws constant 160 W and fraction 9/10 of this input becomes stored energy. There are no other losses. How many minutes does charging take? Use energy in Wh=power in W times hours.

### long-v1-units-04-01 — Concentration after two homogeneous removal/refill cycles

Novelty class: `close_transfer`.

A tank holds 20 litres of a homogeneous solution with solute volume fraction 3/10. Drain 4 litres and replace it with pure water to restore the volume; mix completely. Then drain 5 litres and replace it with pure water; mix again. Assuming volumes add and no solute is created or lost except through draining, what is the final solute fraction?

### long-v1-units-04-02 — Concentration after two homogeneous removal/refill cycles

Novelty class: `close_transfer`.

A tank holds 30 litres of a homogeneous solution with solute volume fraction 2/5. Drain 6 litres and replace it with pure water to restore the volume; mix completely. Then drain 10 litres and replace it with pure water; mix again. Assuming volumes add and no solute is created or lost except through draining, what is the final solute fraction?

### long-v1-units-05-01 — Distance under constant acceleration

Novelty class: `distinct_dependency`.

An object starts at 4 m/s and accelerates constantly at 2 m/s per second for 10 seconds. Its distance in metres is initial speed times time plus half acceleration times time times time. What distance does it travel in kilometres? Use 1000 metres=1 kilometre.

### long-v1-units-05-02 — Distance under constant acceleration

Novelty class: `distinct_dependency`.

An object starts at 5 m/s and accelerates constantly at 3 m/s per second for 15 seconds. Its distance in metres is initial speed times time plus half acceleration times time times time. What distance does it travel in kilometres? Use 1000 metres=1 kilometre.

### long-v1-units-06-01 — Input turns needed for a lossy lifting mechanism

Novelty class: `distinct_dependency`.

A lifting mechanism raises 12 kg through 5 metres. Gravitational energy required is mass times g times height, with g=10 m/s per second. Each input turn supplies 100 joules, of which fraction 3/5 reaches the load. Treat turns as a continuous quantity. How many turns supply the required energy?

### long-v1-units-06-02 — Input turns needed for a lossy lifting mechanism

Novelty class: `distinct_dependency`.

A lifting mechanism raises 15 kg through 6 metres. Gravitational energy required is mass times g times height, with g=10 m/s per second. Each input turn supplies 120 joules, of which fraction 4/5 reaches the load. Treat turns as a continuous quantity. How many turns supply the required energy?

### long-v1-units-07-01 — Rotation rate through two gear engagements

Novelty class: `distinct_dependency`.

Gear 1 with 12 teeth turns at 120 rpm and drives gear 2 with 36 teeth. Gear 3 with 18 teeth shares gear 2's shaft and drives gear 4 with 30 teeth. Gears on one shaft have equal speed; engaged gears have speeds inversely proportional to tooth counts. What is gear 4's speed magnitude in rpm?

### long-v1-units-07-02 — Rotation rate through two gear engagements

Novelty class: `distinct_dependency`.

Gear 1 with 15 teeth turns at 150 rpm and drives gear 2 with 42 teeth. Gear 3 with 21 teeth shares gear 2's shaft and drives gear 4 with 35 teeth. Gears on one shaft have equal speed; engaged gears have speeds inversely proportional to tooth counts. What is gear 4's speed magnitude in rpm?

### long-v1-units-08-01 — Infer a second layer's thickness from a round-trip echo

Novelty class: `distinct_dependency`.

A sound pulse crosses a first layer 100 metres thick at 1000 m/s, then a second layer of unknown thickness at 1500 m/s, reflects, and returns along the same path. Ignore reflection delays. The total round-trip time is 2/5 seconds. What is the second layer's thickness in metres?

### long-v1-units-08-02 — Infer a second layer's thickness from a round-trip echo

Novelty class: `distinct_dependency`.

A sound pulse crosses a first layer 120 metres thick at 1200 m/s, then a second layer of unknown thickness at 1800 m/s, reflects, and returns along the same path. Ignore reflection delays. The total round-trip time is 2/5 seconds. What is the second layer's thickness in metres?

### long-v1-units-09-01 — Energy from periodic active and idle power

Novelty class: `close_transfer`.

A device repeats a cycle of 20 seconds active at 120 W followed by 40 seconds idle at 30 W. It completes exactly 30 whole cycles. How much energy in Wh is used? Use energy in Wh=watts times seconds divided by 3600.

### long-v1-units-09-02 — Energy from periodic active and idle power

Novelty class: `close_transfer`.

A device repeats a cycle of 30 seconds active at 150 W followed by 50 seconds idle at 40 W. It completes exactly 40 whole cycles. How much energy in Wh is used? Use energy in Wh=watts times seconds divided by 3600.

### long-v1-units-10-01 — Power after changing speed under quadratic drag

Novelty class: `distinct_dependency`.

A vehicle's drag force obeys F=k*v*v with one constant k. At 4 m/s the drag is 40 N. The mechanical power needed to overcome drag is force times speed. What power in W is needed at 6 m/s?

### long-v1-units-10-02 — Power after changing speed under quadratic drag

Novelty class: `distinct_dependency`.

A vehicle's drag force obeys F=k*v*v with one constant k. At 5 m/s the drag is 50 N. The mechanical power needed to overcome drag is force times speed. What power in W is needed at 8 m/s?

