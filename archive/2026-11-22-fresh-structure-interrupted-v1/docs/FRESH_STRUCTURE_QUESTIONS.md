# Fresh-structure confirmation questions

Eighty prospective questions in forty declared structural groups; two numerical variants per group. The independent novelty audit identifies 36 distinct-dependency groups and four explicitly labeled close transfers. These are new templates relative to inspected repository banks, not a claim of unrelated mathematics or absence from pretraining. References and answer expressions are omitted.

## Reasoning

### fresh-v1-reasoning-01-01 — Exactly two red in four draws with replacement

Novelty class: `distinct_dependency`.

An urn has 3 red and 4 blue balls. Draw four times, replacing the selected ball and mixing after every draw. What is the probability of exactly two red draws?

### fresh-v1-reasoning-01-02 — Exactly two red in four draws with replacement

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw four times, replacing the selected ball and mixing after every draw. What is the probability of exactly two red draws?

### fresh-v1-reasoning-02-01 — Same-color reinforcement after the first draw

Novelty class: `distinct_dependency`.

An urn starts with 3 red and 4 blue balls. Draw one ball uniformly, return it, and add 1 new balls of the same color as the drawn ball. Mix and draw again uniformly. What is the probability that both draws are red?

### fresh-v1-reasoning-02-02 — Same-color reinforcement after the first draw

Novelty class: `distinct_dependency`.

An urn starts with 4 red and 6 blue balls. Draw one ball uniformly, return it, and add 2 new balls of the same color as the drawn ball. Mix and draw again uniformly. What is the probability that both draws are red?

### fresh-v1-reasoning-03-01 — Opposite-color reinforcement after the first draw

Novelty class: `distinct_dependency`.

An urn starts with 3 red and 4 blue balls. Draw one ball uniformly, return it, and add 1 new balls of the opposite color to the drawn ball. Mix and draw again uniformly. What is the probability that both draws are red?

### fresh-v1-reasoning-03-02 — Opposite-color reinforcement after the first draw

Novelty class: `distinct_dependency`.

An urn starts with 4 red and 6 blue balls. Draw one ball uniformly, return it, and add 2 new balls of the opposite color to the drawn ball. Mix and draw again uniformly. What is the probability that both draws are red?

### fresh-v1-reasoning-04-01 — Unobserved transfer between two urns

Novelty class: `distinct_dependency`.

Urn A has 4 red and 2 blue balls; urn B has 2 red and 5 blue balls. Move one uniformly chosen ball from A into B without observing its color, mix B, then draw uniformly from B. What is the probability of a red draw from B?

### fresh-v1-reasoning-04-02 — Unobserved transfer between two urns

Novelty class: `distinct_dependency`.

Urn A has 5 red and 3 blue balls; urn B has 3 red and 6 blue balls. Move one uniformly chosen ball from A into B without observing its color, mix B, then draw uniformly from B. What is the probability of a red draw from B?

### fresh-v1-reasoning-05-01 — Infer a latent chosen urn from two replacement observations

Novelty class: `distinct_dependency`.

Choose urn A with probability 2/5, otherwise choose urn B. A has 4 red and 2 blue balls; B has 2 red and 5 blue balls. From the chosen urn draw twice, replacing and mixing after each draw. Both observed balls are red. What is the posterior probability that urn A was chosen?

### fresh-v1-reasoning-05-02 — Infer a latent chosen urn from two replacement observations

Novelty class: `distinct_dependency`.

Choose urn A with probability 3/5, otherwise choose urn B. A has 5 red and 3 blue balls; B has 3 red and 6 blue balls. From the chosen urn draw twice, replacing and mixing after each draw. Both observed balls are red. What is the posterior probability that urn A was chosen?

### fresh-v1-reasoning-06-01 — Expected stopping time with a three-draw cap

Novelty class: `distinct_dependency`.

An urn has 3 red and 4 blue balls. Draw uniformly without replacement, stopping as soon as a red ball appears or after three draws, whichever comes first. Let T be the number of draws actually made. What is the expected value of T?

### fresh-v1-reasoning-06-02 — Expected stopping time with a three-draw cap

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw uniformly without replacement, stopping as soon as a red ball appears or after three draws, whichever comes first. Let T be the number of draws actually made. What is the expected value of T?

### fresh-v1-reasoning-07-01 — First-red index conditioned on occurring by draw four

Novelty class: `distinct_dependency`.

An urn has 3 red and 4 blue balls. Draw repeatedly with replacement, mixing each time. T is the draw index of the first red ball, counting the first draw as 1. Given T is at most 4, what is the probability T equals 3?

### fresh-v1-reasoning-07-02 — First-red index conditioned on occurring by draw four

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw repeatedly with replacement, mixing each time. T is the draw index of the first red ball, counting the first draw as 1. Given T is at most 4, what is the probability T equals 3?

### fresh-v1-reasoning-08-01 — Expected number of represented colors

Novelty class: `distinct_dependency`.

An urn has 3 red, 4 blue and 2 green balls. Draw two uniformly without replacement. Let D be the number of different colors represented among the two balls. What is the expected value of D?

### fresh-v1-reasoning-08-02 — Expected number of represented colors

Novelty class: `distinct_dependency`.

An urn has 4 red, 6 blue and 3 green balls. Draw two uniformly without replacement. Let D be the number of different colors represented among the two balls. What is the expected value of D?

### fresh-v1-reasoning-09-01 — Color-dependent return after a two-ball sample

Novelty class: `distinct_dependency`.

An urn has 3 red and 4 blue balls. Draw two uniformly without replacement. If the sample contains any red ball, return exactly one sampled red ball; otherwise return exactly one sampled blue ball. The other sampled ball stays out of the urn. Mix and draw once more uniformly. What is the probability this final draw is red?

### fresh-v1-reasoning-09-02 — Color-dependent return after a two-ball sample

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Draw two uniformly without replacement. If the sample contains any red ball, return exactly one sampled red ball; otherwise return exactly one sampled blue ball. The other sampled ball stays out of the urn. Mix and draw once more uniformly. What is the probability this final draw is red?

### fresh-v1-reasoning-10-01 — Nonuniform weighted sampling without replacement

Novelty class: `distinct_dependency`.

An urn has 3 red and 4 blue balls. Each red ball has selection weight 2; each blue ball has weight 1. At each draw, an individual remaining ball is chosen with probability equal to its weight divided by the total remaining weight. Make two draws without replacement. What is the probability both are red?

### fresh-v1-reasoning-10-02 — Nonuniform weighted sampling without replacement

Novelty class: `distinct_dependency`.

An urn has 4 red and 6 blue balls. Each red ball has selection weight 3; each blue ball has weight 1. At each draw, an individual remaining ball is chosen with probability equal to its weight divided by the total remaining weight. Make two draws without replacement. What is the probability both are red?

## Evidence

### fresh-v1-evidence-01-01 — Posterior from unequal sensitivity and false-positive rate

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. A test has P(+|Y=1)=4/5 and P(+|Y=0)=1/10. The result is positive. What is P(Y=1|+)?

### fresh-v1-evidence-01-02 — Posterior from unequal sensitivity and false-positive rate

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. A test has P(+|Y=1)=9/10 and P(+|Y=0)=1/5. The result is positive. What is P(Y=1|+)?

### fresh-v1-evidence-02-01 — Marginalize an unobserved risk stratum before a test

Novelty class: `distinct_dependency`.

A randomly selected item belongs to stratum A with probability 2/5, otherwise B. P(Y=1|A)=1/10 and P(Y=1|B)=3/5. The test's positive likelihoods are 4/5 if Y=1 and 1/10 if Y=0, the same in both strata. An item of unknown stratum tests positive. What is P(Y=1|+)?

### fresh-v1-evidence-02-02 — Marginalize an unobserved risk stratum before a test

Novelty class: `distinct_dependency`.

A randomly selected item belongs to stratum A with probability 3/5, otherwise B. P(Y=1|A)=1/5 and P(Y=1|B)=7/10. The test's positive likelihoods are 9/10 if Y=1 and 1/5 if Y=0, the same in both strata. An item of unknown stratum tests positive. What is P(Y=1|+)?

### fresh-v1-evidence-03-01 — Posterior from supplied dependent joint likelihoods

Novelty class: `close_transfer`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. Tests A and B may be dependent even given Y. Their supplied joint likelihoods are P(A+,B+|Y=1)=3/5 and P(A+,B+|Y=0)=1/10. Both are positive. What is P(Y=1|A+,B+)? Do not assume conditional independence.

### fresh-v1-evidence-03-02 — Posterior from supplied dependent joint likelihoods

Novelty class: `close_transfer`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. Tests A and B may be dependent even given Y. Their supplied joint likelihoods are P(A+,B+|Y=1)=7/10 and P(A+,B+|Y=0)=3/20. Both are positive. What is P(Y=1|A+,B+)? Do not assume conditional independence.

### fresh-v1-evidence-04-01 — Coarsened OR report from two asymmetric tests

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. Tests A and B are independent given Y. A's positive likelihoods for states 1 and 0 are 4/5 and 1/10; B's are 3/5 and 1/5. You are told only that at least one of A and B is positive, without being told which. What is the posterior probability Y=1?

### fresh-v1-evidence-04-02 — Coarsened OR report from two asymmetric tests

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. Tests A and B are independent given Y. A's positive likelihoods for states 1 and 0 are 9/10 and 1/5; B's are 7/10 and 3/10. You are told only that at least one of A and B is positive, without being told which. What is the posterior probability Y=1?

### fresh-v1-evidence-05-01 — Coarsened XOR report from two asymmetric tests

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. Tests A and B are independent given Y. A's positive likelihoods for states 1 and 0 are 4/5 and 1/10; B's are 3/5 and 1/5. You are told only that exactly one of A and B is positive, without being told which. What is the posterior probability Y=1?

### fresh-v1-evidence-05-02 — Coarsened XOR report from two asymmetric tests

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. Tests A and B are independent given Y. A's positive likelihoods for states 1 and 0 are 9/10 and 1/5; B's are 7/10 and 3/10. You are told only that exactly one of A and B is positive, without being told which. What is the posterior probability Y=1?

### fresh-v1-evidence-06-01 — A test report is flipped by a transmission channel

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. A sensor has positive likelihoods 4/5 for state 1 and 1/10 for state 0. Its binary report passes through a channel that independently flips the report with probability 1/20. You receive a positive report. What is the posterior probability Y=1?

### fresh-v1-evidence-06-02 — A test report is flipped by a transmission channel

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. A sensor has positive likelihoods 9/10 for state 1 and 1/5 for state 0. Its binary report passes through a channel that independently flips the report with probability 1/10. You receive a positive report. What is the posterior probability Y=1?

### fresh-v1-evidence-07-01 — Infer state with an unobserved sensor type

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. Independently of Y, choose sensor type A with probability 2/5, otherwise type B. A's positive likelihoods for states 1 and 0 are 4/5 and 1/10; B's are 3/5 and 1/5. The chosen sensor is positive, but its type is unknown. What is P(Y=1|positive)?

### fresh-v1-evidence-07-02 — Infer state with an unobserved sensor type

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. Independently of Y, choose sensor type A with probability 3/5, otherwise type B. A's positive likelihoods for states 1 and 0 are 9/10 and 1/5; B's are 7/10 and 3/10. The chosen sensor is positive, but its type is unknown. What is P(Y=1|positive)?

### fresh-v1-evidence-08-01 — Three-hypothesis posterior

Novelty class: `distinct_dependency`.

A hidden state Y is 0, 1 or 2, with prior probabilities 1/5, 3/10 and 1/2 respectively. A positive report has likelihoods 1/10, 2/5 and 4/5 in those states respectively. The report is positive. What is P(Y=2|positive)?

### fresh-v1-evidence-08-02 — Three-hypothesis posterior

Novelty class: `distinct_dependency`.

A hidden state Y is 0, 1 or 2, with prior probabilities 1/5, 2/5 and 2/5 respectively. A positive report has likelihoods 1/5, 1/2 and 7/10 in those states respectively. The report is positive. What is P(Y=2|positive)?

### fresh-v1-evidence-09-01 — Predict a future test after a first positive

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=1/5. Tests A and B are independent given Y. Their positive likelihoods for states 1 and 0 are A: 4/5, 1/10; B: 3/5, 1/5. A is positive and B has not yet been observed. What is the probability that B will be positive given A is positive?

### fresh-v1-evidence-09-02 — Predict a future test after a first positive

Novelty class: `distinct_dependency`.

A hidden state Y is 0 or 1, with P(Y=1)=3/10. Tests A and B are independent given Y. Their positive likelihoods for states 1 and 0 are A: 9/10, 1/5; B: 7/10, 3/10. A is positive and B has not yet been observed. What is the probability that B will be positive given A is positive?

### fresh-v1-evidence-10-01 — Infer the final state after a hidden transition

Novelty class: `distinct_dependency`.

Y1 is binary with P(Y1=1)=1/5. The binary state then changes: P(Y2=1|Y1=1)=4/5, P(Y2=1|Y1=0)=1/5. Test A measures Y1 with positive likelihoods 4/5 for state 1 and 1/10 for state 0. Test B measures Y2 with positive likelihoods 3/5 and 1/5. Given the states, the two test noises and transition noise are independent. Both tests are positive. What is P(Y2=1|A+,B+)?

### fresh-v1-evidence-10-02 — Infer the final state after a hidden transition

Novelty class: `distinct_dependency`.

Y1 is binary with P(Y1=1)=3/10. The binary state then changes: P(Y2=1|Y1=1)=7/10, P(Y2=1|Y1=0)=3/10. Test A measures Y1 with positive likelihoods 9/10 for state 1 and 1/5 for state 0. Test B measures Y2 with positive likelihoods 7/10 and 3/10. Given the states, the two test noises and transition noise are independent. Both tests are positive. What is P(Y2=1|A+,B+)?

## Algebra

### fresh-v1-algebra-01-01 — Two balances constrained before and after transfer

Novelty class: `distinct_dependency`.

Two containers initially hold amounts in the ratio A:B=3:1. Transfer 4 litres from A to B, after which their amounts are in the ratio 1:1. No liquid is lost. How many litres were initially in A?

### fresh-v1-algebra-01-02 — Two balances constrained before and after transfer

Novelty class: `distinct_dependency`.

Two containers initially hold amounts in the ratio A:B=4:2. Transfer 6 litres from A to B, after which their amounts are in the ratio 1:1. No liquid is lost. How many litres were initially in A?

### fresh-v1-algebra-02-01 — Reciprocal-sum and ratio constraints

Novelty class: `distinct_dependency`.

Positive numbers x and y satisfy 1/x + 1/y = 1/2 and x/y = 2. Find x.

### fresh-v1-algebra-02-02 — Reciprocal-sum and ratio constraints

Novelty class: `distinct_dependency`.

Positive numbers x and y satisfy 1/x + 1/y = 1/3 and x/y = 3. Find x.

### fresh-v1-algebra-03-01 — Recover a geometric sequence's first term

Novelty class: `distinct_dependency`.

Three successive terms of a geometric sequence have common ratio 2 and sum 21. What is the first term?

### fresh-v1-algebra-03-02 — Recover a geometric sequence's first term

Novelty class: `distinct_dependency`.

Three successive terms of a geometric sequence have common ratio 3 and sum 52. What is the first term?

### fresh-v1-algebra-04-01 — Infer a line from two points and evaluate it elsewhere

Novelty class: `close_transfer`.

A straight line passes through (1,3) and (5,11). What is its y-coordinate at x=3?

### fresh-v1-algebra-04-02 — Infer a line from two points and evaluate it elsewhere

Novelty class: `close_transfer`.

A straight line passes through (2,4) and (6,14). What is its y-coordinate at x=5?

### fresh-v1-algebra-05-01 — Unknown in both numerator and denominator

Novelty class: `distinct_dependency`.

A positive number x satisfies (2*x+3)/(1*x+4) = 13/9. Find x.

### fresh-v1-algebra-05-02 — Unknown in both numerator and denominator

Novelty class: `distinct_dependency`.

A positive number x satisfies (3*x+4)/(1*x+5) = 2. Find x.

### fresh-v1-algebra-06-01 — Recover a value from a harmonic mean

Novelty class: `distinct_dependency`.

The harmonic mean of a positive number x and 6 is 4. The harmonic mean of a and b is defined as 2/(1/a+1/b). Find x.

### fresh-v1-algebra-06-02 — Recover a value from a harmonic mean

Novelty class: `distinct_dependency`.

The harmonic mean of a positive number x and 8 is 48/7. The harmonic mean of a and b is defined as 2/(1/a+1/b). Find x.

### fresh-v1-algebra-07-01 — Area from perimeter and diagonal

Novelty class: `distinct_dependency`.

A rectangle has perimeter 14 centimetres and diagonal length 5 centimetres. What is its area in square centimetres?

### fresh-v1-algebra-07-02 — Area from perimeter and diagonal

Novelty class: `distinct_dependency`.

A rectangle has perimeter 34 centimetres and diagonal length 13 centimetres. What is its area in square centimetres?

### fresh-v1-algebra-08-01 — Sum from difference and difference of squares

Novelty class: `distinct_dependency`.

Two real numbers satisfy x-y=5 and x*x-y*y=65. What is x+y?

### fresh-v1-algebra-08-02 — Sum from difference and difference of squares

Novelty class: `distinct_dependency`.

Two real numbers satisfy x-y=4 and x*x-y*y=64. What is x+y?

### fresh-v1-algebra-09-01 — Sum from product and reciprocal sum

Novelty class: `distinct_dependency`.

Two positive numbers satisfy x*y=28 and 1/x+1/y=11/28. What is x+y?

### fresh-v1-algebra-09-02 — Sum from product and reciprocal sum

Novelty class: `distinct_dependency`.

Two positive numbers satisfy x*y=45 and 1/x+1/y=14/45. What is x+y?

### fresh-v1-algebra-10-01 — Recover one quantity from three pairwise sums

Novelty class: `distinct_dependency`.

Three numbers satisfy x+y=10, y+z=15, and z+x=13. Find x.

### fresh-v1-algebra-10-02 — Recover one quantity from three pairwise sums

Novelty class: `distinct_dependency`.

Three numbers satisfy x+y=12, y+z=18, and z+x=16. Find x.

## Units

### fresh-v1-units-01-01 — Infer latent current from two travel times

Novelty class: `distinct_dependency`.

A boat travels 12 kilometres downstream in 30 minutes, then the same distance upstream in 60 minutes. Its speed in still water and the river current are both unknown but constant. Downstream speed is still-water speed plus current; upstream speed is still-water speed minus current. What is the current in metres/second? Use 1000 metres=1 kilometre and 3600 seconds=1 hour.

### fresh-v1-units-01-02 — Infer latent current from two travel times

Novelty class: `distinct_dependency`.

A boat travels 15 kilometres downstream in 36 minutes, then the same distance upstream in 72 minutes. Its speed in still water and the river current are both unknown but constant. Downstream speed is still-water speed plus current; upstream speed is still-water speed minus current. What is the current in metres/second? Use 1000 metres=1 kilometre and 3600 seconds=1 hour.

### fresh-v1-units-02-01 — Catch-up time after a delayed departure

Novelty class: `close_transfer`.

A cyclist leaves a point at 24 km/h. Another leaves the same point 10 minutes later, travelling in the same direction at 36 km/h. Speeds remain constant. How many minutes after the second cyclist starts will the second catch the first?

### fresh-v1-units-02-02 — Catch-up time after a delayed departure

Novelty class: `close_transfer`.

A cyclist leaves a point at 30 km/h. Another leaves the same point 15 minutes later, travelling in the same direction at 48 km/h. Speeds remain constant. How many minutes after the second cyclist starts will the second catch the first?

### fresh-v1-units-03-01 — Complete bridge clearance of an extended object

Novelty class: `distinct_dependency`.

A 120-metre train travels at a constant 54 km/h across a 180-metre bridge. From the instant its front reaches the near end, how many seconds until its rear clears the far end? Use 1000 metres=1 kilometre and 3600 seconds=1 hour.

### fresh-v1-units-03-02 — Complete bridge clearance of an extended object

Novelty class: `distinct_dependency`.

A 150-metre train travels at a constant 72 km/h across a 240-metre bridge. From the instant its front reaches the near end, how many seconds until its rear clears the far end? Use 1000 metres=1 kilometre and 3600 seconds=1 hour.

### fresh-v1-units-04-01 — Threshold time under repeating alternating pumps

Novelty class: `distinct_dependency`.

An empty tank is filled by alternating pumps: A runs alone for one minute, then B alone for one minute, repeating this order without gaps. A delivers 10 millilitres/second and B delivers 1 litres/minute. Starting with A, how many minutes until the tank first contains 7/2 litres? There is no drain. Use 1000 millilitres=1 litre.

### fresh-v1-units-04-02 — Threshold time under repeating alternating pumps

Novelty class: `distinct_dependency`.

An empty tank is filled by alternating pumps: A runs alone for one minute, then B alone for one minute, repeating this order without gaps. A delivers 15 millilitres/second and B delivers 2 litres/minute. Starting with A, how many minutes until the tank first contains 32/5 litres? There is no drain. Use 1000 millilitres=1 litre.

### fresh-v1-units-05-01 — Steady-state bottleneck and final yield

Novelty class: `distinct_dependency`.

A continuous two-stage production line is already in steady state with sufficient work in progress; ignore start-up and end delays. Every item passes through A then B. A can process 90 items/hour; B can process 2 items/minute. Throughput is limited by the slower stage. After both stages, fraction 4/5 pass final inspection. How many passing items are produced in 20 minutes?

### fresh-v1-units-05-02 — Steady-state bottleneck and final yield

Novelty class: `distinct_dependency`.

A continuous two-stage production line is already in steady state with sufficient work in progress; ignore start-up and end delays. Every item passes through A then B. A can process 240 items/hour; B can process 3 items/minute. Throughput is limited by the slower stage. After both stages, fraction 9/10 pass final inspection. How many passing items are produced in 30 minutes?

### fresh-v1-units-06-01 — Equivalent resistance of parallel paths

Novelty class: `distinct_dependency`.

Two resistors of 6 ohms and 3 ohms are connected in parallel. Their equivalent resistance R is defined by 1/R=1/6+1/3. What is R in ohms?

### fresh-v1-units-06-02 — Equivalent resistance of parallel paths

Novelty class: `distinct_dependency`.

Two resistors of 9 ohms and 6 ohms are connected in parallel. Their equivalent resistance R is defined by 1/R=1/9+1/6. What is R in ohms?

### fresh-v1-units-07-01 — Mass-normalized daily additive split across applications

Novelty class: `distinct_dependency`.

A coating protocol applies 12 milligrams of additive per kilogram of substrate per day, split equally into 3 applications. There are 24000 grams of substrate. The stock contains 6 milligrams of additive per millilitre. How many millilitres of stock are needed for one application? Use 1000 grams=1 kilogram.

### fresh-v1-units-07-02 — Mass-normalized daily additive split across applications

Novelty class: `distinct_dependency`.

A coating protocol applies 18 milligrams of additive per kilogram of substrate per day, split equally into 4 applications. There are 30000 grams of substrate. The stock contains 9 milligrams of additive per millilitre. How many millilitres of stock are needed for one application? Use 1000 grams=1 kilogram.

### fresh-v1-units-08-01 — Collected volume from area, depth and efficiency

Novelty class: `close_transfer`.

A horizontal rectangular roof is 8 metres wide and 12 metres long. Rainfall is 5 millimetres deep. A system captures fraction 4/5 of the rain landing on the roof, with no other loss. How many litres are collected? Use 1000 millimetres=1 metre and 1000 litres=1 cubic metre.

### fresh-v1-units-08-02 — Collected volume from area, depth and efficiency

Novelty class: `close_transfer`.

A horizontal rectangular roof is 10 metres wide and 15 metres long. Rainfall is 7 millimetres deep. A system captures fraction 9/10 of the rain landing on the roof, with no other loss. How many litres are collected? Use 1000 millimetres=1 metre and 1000 litres=1 cubic metre.

### fresh-v1-units-09-01 — Equilibrium temperature with unequal heat capacities

Novelty class: `distinct_dependency`.

Two materials of masses 2 kg and 3 kg start at 80 C and 20 C. Their specific heat capacities are 2 and 4 kJ/(kg*C). They reach a common temperature with no heat loss or phase change. Heat for a temperature change is mass times specific heat capacity times temperature change. What is the final temperature in C?

### fresh-v1-units-09-02 — Equilibrium temperature with unequal heat capacities

Novelty class: `distinct_dependency`.

Two materials of masses 3 kg and 4 kg start at 70 C and 25 C. Their specific heat capacities are 3 and 3 kJ/(kg*C). They reach a common temperature with no heat loss or phase change. Heat for a temperature change is mass times specific heat capacity times temperature change. What is the final temperature in C?

### fresh-v1-units-10-01 — State change with absolute-temperature conversion

Novelty class: `distinct_dependency`.

A fixed amount of ideal gas has pressure 100 kPa, volume 3 litres and temperature 20 C. Its final volume is 2 litres and temperature 50 C. For this process pressure times volume divided by absolute temperature is constant; absolute temperature in kelvin is C+273.15. What is the final pressure in kPa?

### fresh-v1-units-10-02 — State change with absolute-temperature conversion

Novelty class: `distinct_dependency`.

A fixed amount of ideal gas has pressure 120 kPa, volume 4 litres and temperature 25 C. Its final volume is 3 litres and temperature 60 C. For this process pressure times volume divided by absolute temperature is constant; absolute temperature in kelvin is C+273.15. What is the final pressure in kPa?

