"""Deterministic, prospective fresh-template bank; no inference or downloads.

References are exact Fractions and arithmetic expressions.  A separately
implemented audit checks them from generator parameters.  Novelty means new
declared generative templates relative to the inspected repository bank, not
mathematical non-isomorphism, absence from pretraining, or new arithmetic.
"""

import argparse
import ast
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

from calculator import evaluate_expression

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "config/fresh_structure_questions.json"
QUESTION_PATH = ROOT / "docs/FRESH_STRUCTURE_QUESTIONS.json"
QUESTION_DOC = ROOT / "docs/FRESH_STRUCTURE_QUESTIONS.md"
VERSION = "fresh-structure-question-bank-v1"
SEED = 20261122
FAMILIES = ("reasoning", "evidence", "algebra", "units")


class E:
    """Small exact expression builder; no simplification in emitted arithmetic."""
    def __init__(self, value, expression=None):
        self.value = Fraction(value)
        self.expression = expression if expression is not None else (
            str(self.value.numerator) if self.value.denominator == 1
            else f"({self.value.numerator}/{self.value.denominator})")

    def _op(self, other, op):
        other = other if isinstance(other, E) else E(other)
        value = {"+": lambda: self.value + other.value,
                 "-": lambda: self.value - other.value,
                 "*": lambda: self.value * other.value,
                 "/": lambda: self.value / other.value}[op]()
        return E(value, f"({self.expression}{op}{other.expression})")

    def __add__(self, other): return self._op(other, "+")
    def __sub__(self, other): return self._op(other, "-")
    def __mul__(self, other): return self._op(other, "*")
    def __truediv__(self, other): return self._op(other, "/")
    def __radd__(self, other): return E(other) + self
    def __rsub__(self, other): return E(other) - self
    def __rmul__(self, other): return E(other) * self
    def __rtruediv__(self, other): return E(other) / self


def _clean(value):
    if isinstance(value, Fraction): return str(value)
    if isinstance(value, dict): return {key: _clean(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)): return [_clean(item) for item in value]
    return value


CATALOG = {
    "reasoning": [
        ("replacement_count", "Exactly two red in four draws with replacement", "moderate",
         "Independent replacement trials replace the old depletion mechanism; fixed-count event in four trials."),
        ("same_reinforcement", "Same-color reinforcement after the first draw", "moderate",
         "The first sampled color changes the next urn by adding same-color balls, unlike fixed urns."),
        ("opposite_reinforcement", "Opposite-color reinforcement after the first draw", "moderate",
         "The observed color adds balls of the other color before the next draw; negative reinforcement."),
        ("random_transfer", "Unobserved transfer between two urns", "moderate",
         "Marginalize the unobserved transferred color before sampling a second urn."),
        ("hidden_urn_posterior", "Infer a latent chosen urn from two replacement observations", "hard",
         "A hidden urn-selection variable is inferred from repeated observations, not a fixed-urn color event."),
        ("capped_first_red_expectation", "Expected stopping time with a three-draw cap", "hard",
         "Query an expectation over stopping times rather than a fixed sample's event probability."),
        ("truncated_geometric", "First-red index conditioned on occurring by draw four", "hard",
         "Replacement sampling plus a stopping-time conditioning event differs from fixed-draw depletion."),
        ("expected_distinct_colors", "Expected number of represented colors", "moderate",
         "Query the expected support size, not the probability of exactly one of each color."),
        ("selective_return", "Color-dependent return after a two-ball sample", "hard",
         "Only one sampled ball is returned under a color-dependent rule before a third draw."),
        ("weighted_without_replacement", "Nonuniform weighted sampling without replacement", "moderate",
         "Per-ball unequal selection weights replace the old uniform-draw assumption."),
    ],
    "evidence": [
        ("asymmetric_positive", "Posterior from unequal sensitivity and false-positive rate", "moderate",
         "The old single reliability forced symmetric errors; two independent error parameters change that likelihood model."),
        ("stratified_population", "Marginalize an unobserved risk stratum before a test", "hard",
         "An unobserved population stratum changes the prior; it must be marginalized before observation."),
        ("dependent_pair", "Posterior from supplied dependent joint likelihoods", "moderate",
         "Conditional independence is removed; joint event likelihoods must be used directly."),
        ("at_least_one_positive", "Coarsened OR report from two asymmetric tests", "hard",
         "Only the union event is reported, rather than a list of individual sensor readings."),
        ("exactly_one_positive", "Coarsened XOR report from two asymmetric tests", "hard",
         "The observer reports exactly one positive without identifying its source, requiring disjoint-event summation."),
        ("noisy_channel", "A test report is flipped by a transmission channel", "hard",
         "A second latent observation/channel layer must be marginalized, not counted as another independent test."),
        ("latent_sensor_type", "Infer state with an unobserved sensor type", "hard",
         "Sensor identity is a latent mixture variable with type-specific asymmetric errors."),
        ("three_state", "Three-hypothesis posterior", "moderate",
         "Three mutually exclusive hidden states replace the old binary-state model."),
        ("posterior_predictive", "Predict a future test after a first positive", "hard",
         "The query is a future observation probability, not the posterior probability of the hidden state."),
        ("markov_state", "Infer the final state after a hidden transition", "hard",
         "The hidden state changes between readings with a specified transition kernel."),
    ],
    "algebra": [
        ("ratio_transfer", "Two balances constrained before and after transfer", "moderate",
         "Two unknown amounts obey ratios at two times; the transfer changes both, unlike the old ticket-count system."),
        ("reciprocal_sum_ratio", "Reciprocal-sum and ratio constraints", "moderate",
         "Unknowns appear reciprocally and are linked by a ratio, rather than the old affine unknown."),
        ("geometric_three_sum", "Recover a geometric sequence's first term", "moderate",
         "A multiplicative recurrence and total replace the old consecutive-integer additive recurrence."),
        ("line_interpolation", "Infer a line from two points and evaluate it elsewhere", "moderate",
         "Infer both slope and intercept from observations; shares affine arithmetic but not the old supplied-equation template."),
        ("mobius_inverse", "Unknown in both numerator and denominator", "hard",
         "Invert a linear-fractional relation with the unknown in both parts, unlike old denominator-only mixture constraints."),
        ("harmonic_mean_inverse", "Recover a value from a harmonic mean", "moderate",
         "Invert a reciprocal mean with one component known; this is a different constraint/query from reciprocal-sum plus ratio."),
        ("rectangle_area_perimeter_diagonal", "Area from perimeter and diagonal", "hard",
         "Two geometric constraints include squared lengths and query area, unlike the old perimeter plus affine-side relation."),
        ("difference_of_squares_sum", "Sum from difference and difference of squares", "moderate",
         "A nonlinear identity determines the requested sum without separately solving a linear x-equation."),
        ("product_reciprocal_sum", "Sum from product and reciprocal sum", "moderate",
         "A nonlinear product and reciprocal constraint determine a symmetric quantity without recovering either root."),
        ("three_pairwise_sums", "Recover one quantity from three pairwise sums", "moderate",
         "Three unknowns and cyclic pairwise observations replace the earlier one/two-unknown templates."),
    ],
    "units": [
        ("river_current_inference", "Infer latent current from two travel times", "moderate",
         "Infer an unknown current by decomposing two observed velocities, rather than evaluating time from supplied net rates."),
        ("delayed_overtake", "Catch-up time after a delayed departure", "moderate",
         "A head-start distance and relative velocity jointly determine a time measured from the later start."),
        ("train_bridge", "Complete bridge clearance of an extended object", "moderate",
         "Two lengths determine full clearance, unlike point-object distance from a given duration."),
        ("alternating_rate_cycle", "Threshold time under repeating alternating pumps", "hard",
         "A repeating rate schedule and partial final cycle replace a single rate or one fixed stage change."),
        ("two_stage_bottleneck", "Steady-state bottleneck and final yield", "moderate",
         "Serial stage capacities constrain flow by the bottleneck, not addition of parallel inflows/workers."),
        ("parallel_resistance", "Equivalent resistance of parallel paths", "moderate",
         "Reciprocal physical capacities combine, unlike additive pump or worker rates; governing law is supplied."),
        ("divided_application", "Mass-normalized daily additive split across applications", "moderate",
         "A mass-normalized rate, daily split and stock concentration require a new dimensional composition."),
        ("rain_collection", "Collected volume from area, depth and efficiency", "moderate",
         "Area times rainfall depth yields captured volume; old tasks did not combine geometry with volume/yield."),
        ("heat_equilibrium", "Equilibrium temperature with unequal heat capacities", "hard",
         "Energy conservation uses mass times material-specific heat capacities, unlike equal-component concentration mixtures."),
        ("gas_state", "State change with absolute-temperature conversion", "hard",
         "A pressure-volume-temperature invariant requires absolute temperatures, a new physical dependency."),
    ],
}


def reasoning(slug, variant):
    k = variant - 1
    r, b, g, c = 3 + k, 4 + 2*k, 2 + k, 1 + k
    n = r + b
    p = {"red": r, "blue": b}
    if slug == "replacement_count":
        p.update(draws=4, requested_red=2)
        prompt = f"An urn has {r} red and {b} blue balls. Draw four times, replacing the selected ball and mixing after every draw. What is the probability of exactly two red draws?"
        answer = 6*(E(r)/n)*(E(r)/n)*(E(b)/n)*(E(b)/n)
        probability = True
    elif slug in ("same_reinforcement", "opposite_reinforcement"):
        p["added_balls"] = c
        color = "same color as" if slug == "same_reinforcement" else "opposite color to"
        prompt = f"An urn starts with {r} red and {b} blue balls. Draw one ball uniformly, return it, and add {c} new balls of the {color} the drawn ball. Mix and draw again uniformly. What is the probability that both draws are red?"
        answer = (E(r)/n)*(E(r+c if slug == "same_reinforcement" else r)/(n+c))
        probability = True
    elif slug == "random_transfer":
        ra, ba, rb, bb = 4+k, 2+k, 2+k, 5+k
        p = {"red_a": ra, "blue_a": ba, "red_b": rb, "blue_b": bb}
        prompt = f"Urn A has {ra} red and {ba} blue balls; urn B has {rb} red and {bb} blue balls. Move one uniformly chosen ball from A into B without observing its color, mix B, then draw uniformly from B. What is the probability of a red draw from B?"
        answer = (E(ra)/(ra+ba))*((E(rb)+1)/(rb+bb+1)) + (E(ba)/(ra+ba))*(E(rb)/(rb+bb+1))
        probability = True
    elif slug == "hidden_urn_posterior":
        ra, ba, rb, bb, prior = 4+k, 2+k, 2+k, 5+k, Fraction(2+k,5)
        p = {"red_a": ra, "blue_a": ba, "red_b": rb, "blue_b": bb, "prior_a": prior}
        prompt = f"Choose urn A with probability {prior}, otherwise choose urn B. A has {ra} red and {ba} blue balls; B has {rb} red and {bb} blue balls. From the chosen urn draw twice, replacing and mixing after each draw. Both observed balls are red. What is the posterior probability that urn A was chosen?"
        a = E(prior)*(E(ra)/(ra+ba))*(E(ra)/(ra+ba))
        z = (1-E(prior))*(E(rb)/(rb+bb))*(E(rb)/(rb+bb))
        answer = a/(a+z)
        probability = True
    elif slug == "capped_first_red_expectation":
        p["cap"] = 3
        prompt = f"An urn has {r} red and {b} blue balls. Draw uniformly without replacement, stopping as soon as a red ball appears or after three draws, whichever comes first. Let T be the number of draws actually made. What is the expected value of T?"
        answer = 1+E(b)/n + (E(b)/n)*(E(b-1)/(n-1))
        probability = False
    elif slug == "truncated_geometric":
        p.update(queried_first_red_index=3, conditioning_max_index=4)
        prompt = f"An urn has {r} red and {b} blue balls. Draw repeatedly with replacement, mixing each time. T is the draw index of the first red ball, counting the first draw as 1. Given T is at most 4, what is the probability T equals 3?"
        q = E(b)/n
        answer = (q*q*(E(r)/n))/(1-q*q*q*q)
        probability = True
    elif slug == "expected_distinct_colors":
        n += g; p.update(green=g, draws=2)
        prompt = f"An urn has {r} red, {b} blue and {g} green balls. Draw two uniformly without replacement. Let D be the number of different colors represented among the two balls. What is the expected value of D?"
        answer = 3 - (E(b+g)*(b+g-1)+E(r+g)*(r+g-1)+E(r+b)*(r+b-1))/(E(n)*(n-1))
        probability = False
    elif slug == "selective_return":
        prompt = f"An urn has {r} red and {b} blue balls. Draw two uniformly without replacement. If the sample contains any red ball, return exactly one sampled red ball; otherwise return exactly one sampled blue ball. The other sampled ball stays out of the urn. Mix and draw once more uniformly. What is the probability this final draw is red?"
        rr = (E(r)/n)*(E(r-1)/(n-1))
        answer = (E(r)-rr)/(n-1)
        probability = True
    else:
        w = 2+k; p["red_weight"] = w; p["blue_weight"] = 1
        prompt = f"An urn has {r} red and {b} blue balls. Each red ball has selection weight {w}; each blue ball has weight 1. At each draw, an individual remaining ball is chosen with probability equal to its weight divided by the total remaining weight. Make two draws without replacement. What is the probability both are red?"
        answer = (E(r)*w/(E(r)*w+b))*(E(r-1)*w/(E(r-1)*w+b))
        probability = True
    return prompt, p, answer, probability


def evidence(slug, variant):
    k = variant - 1
    prior, s1, f1, s2, f2 = Fraction(2+k,10), Fraction(8+k,10), Fraction(1+k,10), Fraction(6+k,10), Fraction(2+k,10)
    p = {"prior_y1": prior, "sensitivity_1": s1, "false_positive_1": f1}
    opening = f"A hidden state Y is 0 or 1, with P(Y=1)={prior}. "
    if slug == "asymmetric_positive":
        prompt = opening + f"A test has P(+|Y=1)={s1} and P(+|Y=0)={f1}. The result is positive. What is P(Y=1|+)?"
        answer = E(prior)*s1/(E(prior)*s1+(1-E(prior))*f1)
    elif slug == "stratified_population":
        w, pa, pb = Fraction(2+k,5), Fraction(1+k,10), Fraction(6+k,10)
        p = {"stratum_a_weight": w, "prior_y1_a": pa, "prior_y1_b": pb, "sensitivity_1": s1, "false_positive_1": f1}
        prompt = f"A randomly selected item belongs to stratum A with probability {w}, otherwise B. P(Y=1|A)={pa} and P(Y=1|B)={pb}. The test's positive likelihoods are {s1} if Y=1 and {f1} if Y=0, the same in both strata. An item of unknown stratum tests positive. What is P(Y=1|+)?"
        q = E(w)*pa+(1-E(w))*pb
        answer = q*s1/(q*s1+(1-q)*f1)
    elif slug == "dependent_pair":
        j1,j0 = Fraction(6+k,10),Fraction(2+k,20)
        p = {"prior_y1":prior,"joint_positive_y1":j1,"joint_positive_y0":j0}
        prompt = opening + f"Tests A and B may be dependent even given Y. Their supplied joint likelihoods are P(A+,B+|Y=1)={j1} and P(A+,B+|Y=0)={j0}. Both are positive. What is P(Y=1|A+,B+)? Do not assume conditional independence."
        answer = E(prior)*j1/(E(prior)*j1+(1-E(prior))*j0)
    elif slug in ("at_least_one_positive","exactly_one_positive"):
        p.update(sensitivity_2=s2,false_positive_2=f2)
        event = "at least one" if slug=="at_least_one_positive" else "exactly one"
        prompt = opening + f"Tests A and B are independent given Y. A's positive likelihoods for states 1 and 0 are {s1} and {f1}; B's are {s2} and {f2}. You are told only that {event} of A and B is positive, without being told which. What is the posterior probability Y=1?"
        if slug=="at_least_one_positive":
            l1,l0=1-(1-E(s1))*(1-E(s2)),1-(1-E(f1))*(1-E(f2))
        else:
            l1,l0=E(s1)*(1-E(s2))+(1-E(s1))*s2,E(f1)*(1-E(f2))+(1-E(f1))*f2
        answer=E(prior)*l1/(E(prior)*l1+(1-E(prior))*l0)
    elif slug == "noisy_channel":
        flip=Fraction(1+k,20);p["channel_flip_probability"]=flip
        prompt=opening+f"A sensor has positive likelihoods {s1} for state 1 and {f1} for state 0. Its binary report passes through a channel that independently flips the report with probability {flip}. You receive a positive report. What is the posterior probability Y=1?"
        l1=E(s1)*(1-E(flip))+(1-E(s1))*flip;l0=E(f1)*(1-E(flip))+(1-E(f1))*flip
        answer=E(prior)*l1/(E(prior)*l1+(1-E(prior))*l0)
    elif slug == "latent_sensor_type":
        w=Fraction(2+k,5);p.update(type_a_probability=w,sensitivity_2=s2,false_positive_2=f2)
        prompt=opening+f"Independently of Y, choose sensor type A with probability {w}, otherwise type B. A's positive likelihoods for states 1 and 0 are {s1} and {f1}; B's are {s2} and {f2}. The chosen sensor is positive, but its type is unknown. What is P(Y=1|positive)?"
        l1=E(w)*s1+(1-E(w))*s2;l0=E(w)*f1+(1-E(w))*f2
        answer=E(prior)*l1/(E(prior)*l1+(1-E(prior))*l0)
    elif slug == "three_state":
        priors=[Fraction(2,10),Fraction(3+k,10),Fraction(5-k,10)];ls=[Fraction(1+k,10),Fraction(4+k,10),Fraction(8-k,10)]
        p={"priors":priors,"positive_likelihoods":ls,"query_state":2}
        prompt=f"A hidden state Y is 0, 1 or 2, with prior probabilities {priors[0]}, {priors[1]} and {priors[2]} respectively. A positive report has likelihoods {ls[0]}, {ls[1]} and {ls[2]} in those states respectively. The report is positive. What is P(Y=2|positive)?"
        answer=E(priors[2])*ls[2]/(E(priors[0])*ls[0]+E(priors[1])*ls[1]+E(priors[2])*ls[2])
    elif slug == "posterior_predictive":
        p.update(sensitivity_2=s2,false_positive_2=f2)
        prompt=opening+f"Tests A and B are independent given Y. Their positive likelihoods for states 1 and 0 are A: {s1}, {f1}; B: {s2}, {f2}. A is positive and B has not yet been observed. What is the probability that B will be positive given A is positive?"
        a,b=E(prior)*s1,(1-E(prior))*f1
        answer=(a*s2+b*f2)/(a+b)
    else:
        t11,t01=Fraction(8-k,10),Fraction(2+k,10)
        p.update(sensitivity_2=s2,false_positive_2=f2,transition_11=t11,transition_01=t01)
        prompt=f"Y1 is binary with P(Y1=1)={prior}. The binary state then changes: P(Y2=1|Y1=1)={t11}, P(Y2=1|Y1=0)={t01}. Test A measures Y1 with positive likelihoods {s1} for state 1 and {f1} for state 0. Test B measures Y2 with positive likelihoods {s2} and {f2}. Given the states, the two test noises and transition noise are independent. Both tests are positive. What is P(Y2=1|A+,B+)?"
        a,b=E(prior)*s1,(1-E(prior))*f1
        final1=a*t11+b*t01;final0=a*(1-E(t11))+b*(1-E(t01))
        answer=final1*s2/(final1*s2+final0*f2)
    return prompt,p,answer,True


def algebra(slug,variant):
    k=variant-1
    if slug=="ratio_transfer":
        a,b,u,v,t=3+k,1+k,1,1,4+2*k
        p={"initial_ratio_a":a,"initial_ratio_b":b,"final_ratio_a":u,"final_ratio_b":v,"transfer":t}
        prompt=f"Two containers initially hold amounts in the ratio A:B={a}:{b}. Transfer {t} litres from A to B, after which their amounts are in the ratio {u}:{v}. No liquid is lost. How many litres were initially in A?"
        answer=E(a)*t*(u+v)/(E(a)*v-E(u)*b)
    elif slug=="reciprocal_sum_ratio":
        y=3+k;r=2+k;x=r*y;s=Fraction(1,x)+Fraction(1,y)
        p={"reciprocal_sum":s,"ratio_x_to_y":r}
        prompt=f"Positive numbers x and y satisfy 1/x + 1/y = {s} and x/y = {r}. Find x."
        answer=(E(r)+1)/E(s)
    elif slug=="geometric_three_sum":
        a,r=3+k,2+k;total=a*(1+r+r*r);p={"ratio":r,"sum":total}
        prompt=f"Three successive terms of a geometric sequence have common ratio {r} and sum {total}. What is the first term?"
        answer=E(total)/(1+E(r)+E(r)*r)
    elif slug=="line_interpolation":
        x1,x2,y1,y2,target=1+k,5+k,3+k,11+3*k,3+2*k
        p={"x1":x1,"y1":y1,"x2":x2,"y2":y2,"target_x":target}
        prompt=f"A straight line passes through ({x1},{y1}) and ({x2},{y2}). What is its y-coordinate at x={target}?"
        answer=E(y1)+(E(y2)-y1)*(E(target)-x1)/(E(x2)-x1)
    elif slug=="mobius_inverse":
        a,b,c,d,x=2+k,3+k,1,4+k,5+k;y=Fraction(a*x+b,c*x+d)
        p={"a":a,"b":b,"c":c,"d":d,"y":y}
        prompt=f"A positive number x satisfies ({a}*x+{b})/({c}*x+{d}) = {y}. Find x."
        answer=(E(b)-E(d)*y)/(E(c)*y-a)
    elif slug=="harmonic_mean_inverse":
        known,x=6+2*k,3+3*k;h=2/(Fraction(1,known)+Fraction(1,x));p={"known_value":known,"harmonic_mean":h}
        prompt=f"The harmonic mean of a positive number x and {known} is {h}. The harmonic mean of a and b is defined as 2/(1/a+1/b). Find x."
        answer=E(h)*known/(2*E(known)-h)
    elif slug=="rectangle_area_perimeter_diagonal":
        length,width,diagonal=(3,4,5) if k==0 else (5,12,13);perimeter=2*(length+width)
        p={"perimeter":perimeter,"diagonal":diagonal}
        prompt=f"A rectangle has perimeter {perimeter} centimetres and diagonal length {diagonal} centimetres. What is its area in square centimetres?"
        half=E(perimeter)/2;answer=(half*half-E(diagonal)*diagonal)/2
    elif slug=="difference_of_squares_sum":
        x,y=9+k,4+2*k;d=x-y;d2=x*x-y*y;p={"difference":d,"difference_of_squares":d2}
        prompt=f"Two real numbers satisfy x-y={d} and x*x-y*y={d2}. What is x+y?"
        answer=E(d2)/d
    elif slug=="product_reciprocal_sum":
        x,y=4+k,7+2*k;product=x*y;s=Fraction(1,x)+Fraction(1,y);p={"product":product,"reciprocal_sum":s}
        prompt=f"Two positive numbers satisfy x*y={product} and 1/x+1/y={s}. What is x+y?"
        answer=E(product)*s
    else:
        x,y,z=4+k,6+k,9+2*k;a,b,c=x+y,y+z,z+x;p={"sum_xy":a,"sum_yz":b,"sum_zx":c}
        prompt=f"Three numbers satisfy x+y={a}, y+z={b}, and z+x={c}. Find x."
        answer=(E(a)+c-b)/2
    return prompt,p,answer,False


def units(slug,variant):
    k=variant-1
    if slug=="river_current_inference":
        distance,down,up=12+3*k,30+6*k,60+12*k
        p={"distance_km":distance,"downstream_minutes":down,"upstream_minutes":up}
        prompt=f"A boat travels {distance} kilometres downstream in {down} minutes, then the same distance upstream in {up} minutes. Its speed in still water and the river current are both unknown but constant. Downstream speed is still-water speed plus current; upstream speed is still-water speed minus current. What is the current in metres/second? Use 1000 metres=1 kilometre and 3600 seconds=1 hour."
        answer=(E(distance)/(E(down)/60)-E(distance)/(E(up)/60))/2*1000/3600
    elif slug=="delayed_overtake":
        slow,fast,delay=24+6*k,36+12*k,10+5*k;p={"slow_kmh":slow,"fast_kmh":fast,"headstart_minutes":delay}
        prompt=f"A cyclist leaves a point at {slow} km/h. Another leaves the same point {delay} minutes later, travelling in the same direction at {fast} km/h. Speeds remain constant. How many minutes after the second cyclist starts will the second catch the first?"
        answer=(E(slow)*delay/60)/(E(fast)-slow)*60
    elif slug=="train_bridge":
        train,bridge,speed=120+30*k,180+60*k,54+18*k;p={"train_metres":train,"bridge_metres":bridge,"speed_kmh":speed}
        prompt=f"A {train}-metre train travels at a constant {speed} km/h across a {bridge}-metre bridge. From the instant its front reaches the near end, how many seconds until its rear clears the far end? Use 1000 metres=1 kilometre and 3600 seconds=1 hour."
        answer=(E(train)+bridge)/(E(speed)*1000/3600)
    elif slug=="alternating_rate_cycle":
        a,b=10+5*k,1+k;partial=Fraction(1+k,2+k);percycle=Fraction(a*60,1000)+b;target=2*percycle+Fraction(a*60,1000)*partial
        p={"pump_a_ml_per_second":a,"pump_b_litres_per_minute":b,"target_litres":target,"switch_minutes":1}
        prompt=f"An empty tank is filled by alternating pumps: A runs alone for one minute, then B alone for one minute, repeating this order without gaps. A delivers {a} millilitres/second and B delivers {b} litres/minute. Starting with A, how many minutes until the tank first contains {target} litres? There is no drain. Use 1000 millilitres=1 litre."
        av=E(a)*60/1000;answer=4+(E(target)-2*(av+b))/av
    elif slug=="two_stage_bottleneck":
        a,b,duration,yield_=(90,2,20,Fraction(4,5)) if k==0 else (240,3,30,Fraction(9,10))
        p={"stage_a_items_per_hour":a,"stage_b_items_per_minute":b,"duration_minutes":duration,"final_yield":yield_}
        prompt=f"A continuous two-stage production line is already in steady state with sufficient work in progress; ignore start-up and end delays. Every item passes through A then B. A can process {a} items/hour; B can process {b} items/minute. Throughput is limited by the slower stage. After both stages, fraction {yield_} pass final inspection. How many passing items are produced in {duration} minutes?"
        rate=E(a)/60 if k==0 else E(b);answer=rate*duration*yield_
    elif slug=="parallel_resistance":
        r1,r2=6+3*k,3+3*k;p={"resistance_1_ohms":r1,"resistance_2_ohms":r2}
        prompt=f"Two resistors of {r1} ohms and {r2} ohms are connected in parallel. Their equivalent resistance R is defined by 1/R=1/{r1}+1/{r2}. What is R in ohms?"
        answer=1/(1/E(r1)+1/E(r2))
    elif slug=="divided_application":
        mass,dose,applications,stock=24000+6000*k,12+6*k,3+k,6+3*k
        p={"substrate_grams":mass,"additive_mg_per_kg_per_day":dose,"applications_per_day":applications,"stock_mg_per_ml":stock}
        prompt=f"A coating protocol applies {dose} milligrams of additive per kilogram of substrate per day, split equally into {applications} applications. There are {mass} grams of substrate. The stock contains {stock} milligrams of additive per millilitre. How many millilitres of stock are needed for one application? Use 1000 grams=1 kilogram."
        answer=(E(mass)/1000)*dose/applications/stock
    elif slug=="rain_collection":
        width,length,rain,eff=8+2*k,12+3*k,5+2*k,Fraction(8+k,10)
        p={"width_metres":width,"length_metres":length,"rain_millimetres":rain,"capture_fraction":eff}
        prompt=f"A horizontal rectangular roof is {width} metres wide and {length} metres long. Rainfall is {rain} millimetres deep. A system captures fraction {eff} of the rain landing on the roof, with no other loss. How many litres are collected? Use 1000 millimetres=1 metre and 1000 litres=1 cubic metre."
        answer=E(width)*length*(E(rain)/1000)*1000*eff
    elif slug=="heat_equilibrium":
        m1,m2,c1,c2,t1,t2=2+k,3+k,2+k,4-k,80-10*k,20+5*k
        p={"mass_1_kg":m1,"mass_2_kg":m2,"heat_capacity_1":c1,"heat_capacity_2":c2,"temperature_1_c":t1,"temperature_2_c":t2}
        prompt=f"Two materials of masses {m1} kg and {m2} kg start at {t1} C and {t2} C. Their specific heat capacities are {c1} and {c2} kJ/(kg*C). They reach a common temperature with no heat loss or phase change. Heat for a temperature change is mass times specific heat capacity times temperature change. What is the final temperature in C?"
        answer=(E(m1)*c1*t1+E(m2)*c2*t2)/(E(m1)*c1+E(m2)*c2)
    else:
        p1,v1,t1,v2,t2=100+20*k,3+k,20+5*k,2+k,50+10*k
        p={"initial_pressure_kpa":p1,"initial_volume_litres":v1,"initial_temperature_c":t1,"final_volume_litres":v2,"final_temperature_c":t2,"kelvin_offset":Fraction(27315,100)}
        prompt=f"A fixed amount of ideal gas has pressure {p1} kPa, volume {v1} litres and temperature {t1} C. Its final volume is {v2} litres and temperature {t2} C. For this process pressure times volume divided by absolute temperature is constant; absolute temperature in kelvin is C+273.15. What is the final pressure in kPa?"
        answer=E(p1)*v1*(E(t2)+Fraction(27315,100))/(E(v2)*(E(t1)+Fraction(27315,100)))
    return prompt,p,answer,False


BUILDERS={"reasoning":reasoning,"evidence":evidence,"algebra":algebra,"units":units}
CLOSE_TRANSFERS={
    ("evidence","dependent_pair"): ["full-v1-evidence-two_positive","full-v1-evidence-two_conflict"],
    ("algebra","line_interpolation"): ["full-v1-algebra-affine","full-v1-algebra-both_sides"],
    ("units","delayed_overtake"): ["full-v1-units-staged_pump","full-v1-units-two_inflows_and_drain"],
    ("units","rain_collection"): ["full-v1-units-area_cm_to_m","full-v1-units-density_mass"],
}


def required_operations(expression):
    names={ast.Add:"addition",ast.Sub:"subtraction",ast.Mult:"multiplication",ast.Div:"division"}
    operations=set()
    for node in ast.walk(ast.parse(expression,mode="eval")):
        if isinstance(node,ast.BinOp):operations.add(names[type(node.op)])
        elif isinstance(node,ast.UnaryOp):operations.add("unary_sign")
    return sorted(operations)


def generate_manifest():
    tasks=[];inventory=[]
    for family in FAMILIES:
        for index,(slug,signature,difficulty,novelty) in enumerate(CATALOG[family],1):
            group_id=f"fresh-v1-{family}-{slug}"
            related=CLOSE_TRANSFERS.get((family,slug),[])
            novelty_class="close_transfer" if related else "distinct_dependency"
            inventory.append({"group_id":group_id,"family":family,"template_id":slug,
                "structural_signature":signature,"planned_difficulty":difficulty,"variants":2,
                "required_operations":[],
                "novelty_class":novelty_class,"related_old_group_ids":related,
                "novelty_rationale":novelty,"novelty_scope":"new_declared_template_not_mathematical_nonisomorphism"})
            for variant in (1,2):
                prompt,params,answer,probability=BUILDERS[family](slug,variant)
                operations=required_operations(answer.expression)
                inventory[-1]["required_operations"]=sorted(set(inventory[-1]["required_operations"])|set(operations))
                tasks.append({"id":f"fresh-v1-{family}-{index:02d}-{variant:02d}",
                    "family":family,"split":"confirmation","group_id":group_id,
                    "template_id":slug,"template_index":index,"variant_index":variant,
                    "prompt":prompt,"probability":probability,"gold_fraction":str(answer.value),
                    "reference_expression":answer.expression,"generator_params":_clean(params),
                    "difficulty":difficulty,"structural_signature":signature,
                    "required_operations":operations,
                    "novelty_class":novelty_class,
                    "novelty":{"rationale":novelty,"scope":"new_declared_template_relative_to_inspected_repository_bank",
                               "related_old_group_ids":related}})
    return {"schema_version":1,"manifest_id":VERSION,"source":{"generator":"experiments/fresh_structure_study/bank.py",
        "generator_version":VERSION,"seed":SEED,"kind":"prospectively_declared_synthetic_confirmation_no_model_feedback",
        "variants_per_group":2,"families":list(FAMILIES),"structural_groups":40,
        "novelty_class_group_counts":{"distinct_dependency":36,"close_transfer":4},
        "reference_policy":"exact_Fraction_construction_plus_independent_parameter_audit_and_unchanged_calculator_check",
        "novelty_policy":"New declared dependency, assumption or query templates relative to the 52 inspected full-bank groups and legacy banks; shared core mathematics and close transfers are explicitly acknowledged. No claim of absence from pretraining or mathematical non-isomorphism.",
        "inference_policy":"No model inference during bank construction or audit; all80questions belong to one confirmation cohort.",
        "template_inventory":inventory},"tasks":tasks}


def validate_manifest(manifest):
    if manifest!=generate_manifest():raise ValueError("Fresh bank differs from its prospectively declared generator")
    tasks=manifest["tasks"]
    if len(tasks)!=80 or Counter(t["family"] for t in tasks)!=Counter({f:20 for f in FAMILIES}):raise ValueError("Fresh bank must contain80balancedquestions")
    if len({t["id"] for t in tasks})!=80 or len({t["group_id"] for t in tasks})!=40:raise ValueError("Fresh task/group identity differs")
    old=json.loads((ROOT/"config/full_benchmark.json").read_text(encoding="utf-8"))["tasks"]
    if {t["group_id"] for t in tasks}&{t["group_id"] for t in old}:raise ValueError("Fresh groups overlap prior groups")
    if {t["prompt"] for t in tasks}&{t["prompt"] for t in old}:raise ValueError("Fresh prompts duplicate prior prompts")
    for group in {t["group_id"] for t in tasks}:
        variants=[t for t in tasks if t["group_id"]==group]
        if len(variants)!=2 or {t["variant_index"] for t in variants}!={1,2} or len({t["prompt"] for t in variants})!=2:raise ValueError("Group variants are not paired")
    for task in tasks:
        gold=Fraction(task["gold_fraction"])
        if task["split"]!="confirmation" or type(task["probability"])is not bool:raise ValueError("Fresh cohort metadata invalid")
        if task["probability"] and not 0<=gold<=1:raise ValueError("Probability reference out of range")
        result=evaluate_expression(task["reference_expression"])
        value=result if isinstance(result,Fraction) else Fraction(result["fraction"] if "fraction" in result else result["value"])
        if value!=gold:raise ValueError(f"Reference calculator disagrees: {task['id']}")
    return tasks


def load_tasks(path=DEFAULT_PATH):
    return validate_manifest(json.loads(Path(path).read_text(encoding="utf-8")))


def json_bytes(value):return (json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")


def question_export(manifest):
    fields=("id","family","group_id","template_id","variant_index","prompt","probability","difficulty","structural_signature","novelty_class")
    return {"manifest_id":VERSION+"-questions-only","scope":"questions_only_no_gold_or_reference_expressions",
            "questions":[{key:t[key] for key in fields} for t in manifest["tasks"]]}


def question_markdown(manifest):
    lines=["# Fresh-structure confirmation questions","", "Eighty prospective questions in forty declared structural groups; two numerical variants per group. The independent novelty audit identifies 36 distinct-dependency groups and four explicitly labeled close transfers. These are new templates relative to inspected repository banks, not a claim of unrelated mathematics or absence from pretraining. References and answer expressions are omitted.",""]
    for family in FAMILIES:
        lines.extend(["## "+family.capitalize(),""])
        for t in manifest["tasks"]:
            if t["family"]==family:lines.extend([f"### {t['id']} — {t['structural_signature']}","",f"Novelty class: `{t['novelty_class']}`.","",t["prompt"],""])
    return ("\n".join(lines)+"\n").encode("utf-8")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");parser.add_argument("--write",action="store_true")
    args=parser.parse_args(argv)
    if args.check==args.write:parser.error("Choose exactly one of --check or --write")
    try:
        m=generate_manifest();validate_manifest(m)
        outputs={DEFAULT_PATH:json_bytes(m),QUESTION_PATH:json_bytes(question_export(m)),QUESTION_DOC:question_markdown(m)}
        for path,data in outputs.items():
            if args.check:
                if path.read_bytes()!=data:raise ValueError(f"Declared bank/export bytes differ: {path}")
            else:
                if path.exists():raise ValueError(f"Refusing to overwrite existing bank/export: {path}")
        if args.write:
            for path,data in outputs.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        print(json.dumps({"status":"verified" if args.check else "created","questions":80,"structural_groups":40,"variants_per_group":2,"model_calls":0},indent=2));return 0
    except (OSError,ValueError,TypeError,KeyError)as exc:
        print(f"Fresh bank failed: {exc}",file=sys.stderr);return 1


if __name__=="__main__":raise SystemExit(main())
