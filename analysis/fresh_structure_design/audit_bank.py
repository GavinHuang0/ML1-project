"""Independent exact-reference and declared-template audit, without inference.

This module never imports the bank generator or reads its witness expression
when deriving an answer. Calculator execution is a separate grammar/resource
check after the independent probabilistic/algebraic/dimensional derivation.
"""

import argparse
import ast
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "config/fresh_structure_questions.json"
OUTPUT = Path(__file__).with_name("bank_audit.json")
FAMILIES = ("reasoning", "evidence", "algebra", "units")


def f(value):
    return Fraction(str(value))


def pick(parameters, *names):
    for name in names:
        if name in parameters:
            return parameters[name]
    raise ValueError(f"Independent checker missing parameter {names}: {sorted(parameters)}")


def num(parameters, *names):
    return f(pick(parameters, *names))


def integer(parameters, *names):
    value = num(parameters, *names)
    if value.denominator != 1:
        raise ValueError("Expected an integer physical count")
    return value.numerator


def draw_paths(counts, draws, *, replace=False, reinforce=0, opposite=False, weights=None):
    """Enumerate color paths with exact state-dependent transition masses."""
    frontier = [(tuple(counts), (), Fraction(1))]
    for _ in range(draws):
        next_paths = []
        for state, sequence, mass in frontier:
            rates = [count * (weights[index] if weights else 1) for index, count in enumerate(state)]
            total = sum(rates)
            if total <= 0:
                raise ValueError("A sampling stage has no available mass")
            for color, rate in enumerate(rates):
                if rate <= 0:
                    continue
                updated = list(state)
                if not replace:
                    updated[color] -= 1
                if reinforce:
                    updated[1 - color if opposite else color] += reinforce
                next_paths.append((tuple(updated), sequence + (color,), mass * Fraction(rate, total)))
        frontier = next_paths
    if sum(mass for _, _, mass in frontier) != 1:
        raise ValueError("Enumerated sampling masses do not normalize")
    return frontier


def event_probability(paths, predicate, condition=lambda sequence: True):
    denominator = sum(mass for _, sequence, mass in paths if condition(sequence))
    numerator = sum(mass for _, sequence, mass in paths if condition(sequence) and predicate(sequence))
    if denominator == 0:
        raise ValueError("Conditional event has zero probability")
    return numerator / denominator


def exact_sqrt(value):
    value = f(value)
    if value < 0:
        raise ValueError("No real witness for the stated constraints")
    numerator, denominator = math.isqrt(value.numerator), math.isqrt(value.denominator)
    if numerator * numerator != value.numerator or denominator * denominator != value.denominator:
        raise ValueError("Expected an exactly rational witness")
    return Fraction(numerator, denominator)


def solve_linear(matrix, rhs):
    """Independent rational Gauss-Jordan elimination."""
    size = len(rhs)
    rows = [[f(value) for value in coefficients] + [f(value)]
            for coefficients, value in zip(matrix, rhs)]
    if any(len(row) != size + 1 for row in rows):
        raise ValueError("Linear system must be square")
    for column in range(size):
        pivot = next((index for index in range(column, size) if rows[index][column]), None)
        if pivot is None:
            raise ValueError("Constraints do not identify a unique solution")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        divisor = rows[column][column]
        rows[column] = [value / divisor for value in rows[column]]
        for index in range(size):
            if index == column:
                continue
            scale = rows[index][column]
            rows[index] = [x - scale * y for x, y in zip(rows[index], rows[column])]
    result = [row[-1] for row in rows]
    if any(sum(f(a) * b for a, b in zip(coefficients, result)) != f(value)
           for coefficients, value in zip(matrix, rhs)):
        raise ValueError("Independent linear-system residual failed")
    return result


def sensor_joint(prior, sensors, evidence, query):
    """Enumerate hidden binary state and all binary sensor outcomes."""
    total, wanted = Fraction(0), Fraction(0)
    for state in (0, 1):
        state_mass = f(prior) if state else 1 - f(prior)
        for readings in itertools.product((0, 1), repeat=len(sensors)):
            mass = state_mass
            for reading, (sensitivity, false_positive) in zip(readings, sensors):
                positive = f(sensitivity if state else false_positive)
                mass *= positive if reading else 1 - positive
            if evidence(readings):
                total += mass
                if query(state, readings):
                    wanted += mass
    if not total:
        raise ValueError("Sensor evidence has zero probability")
    return wanted / total


METHODS = {
    "reasoning": "Exact finite-state colored-draw enumeration, including state updates, latent urns and stopping events.",
    "evidence": "Explicit joint latent-state/observation enumeration and exact normalization; no symmetric-reliability assumption.",
    "algebra": "Independent rational equation solution, Gauss-Jordan elimination or reconstruction/substitution of identity constraints.",
    "units": "Independent base-unit conservation, elapsed-time simulation, current balance or energy/gas-law residuals.",
}


def derive(task):
    family = task["family"]
    slug = task["template_id"]
    parameters = task.get("parameters", task.get("generator_params"))
    if not isinstance(parameters, dict):
        raise ValueError("Semantic generator parameters are required for independent derivation")
    normalized = dict(parameters)
    aliases = {
        "requested_red": "target_red", "added_balls": "reinforcement",
        "queried_first_red_index": "target_time", "conditioning_max_index": "deadline",
        "sensitivity_1": "sensitivity1", "sensitivity_2": "sensitivity2",
        "false_positive_1": "false_positive1", "false_positive_2": "false_positive2",
        "stratum_a_weight": "group_weight", "prior_y1_a": "prior_g1", "prior_y1_b": "prior_g2",
        "joint_positive_y1": "joint_y1", "joint_positive_y0": "joint_y0",
        "channel_flip_probability": "flip", "type_a_probability": "type_weight",
        "initial_ratio_a": "ratio_a", "initial_ratio_b": "ratio_b",
        "ratio_x_to_y": "ratio", "difference_of_squares": "squares_difference",
        "sum_xy": "xy", "sum_yz": "yz", "sum_zx": "zx",
        "speed_a_kmh": "first_kmh", "speed_b_mps": "second_mps",
        "pump_a_ml_per_second": "first_mlps", "pump_b_litres_per_minute": "second_lpm",
        "stage_a_items_per_hour": "first_items_per_hour", "stage_b_items_per_minute": "second_items_per_minute",
        "final_yield": "yield_fraction", "resistance_1_ohms": "r1", "resistance_2_ohms": "r2",
        "substrate_grams": "weight_grams", "additive_mg_per_kg_per_day": "mg_per_kg_per_day",
        "applications_per_day": "administrations", "stock_mg_per_ml": "mg_per_ml",
        "width_metres": "width_m", "length_metres": "length_m", "rain_millimetres": "rain_mm",
        "mass_1_kg": "m1", "mass_2_kg": "m2", "heat_capacity_1": "c1", "heat_capacity_2": "c2",
        "temperature_1_c": "t1", "temperature_2_c": "t2",
        "initial_pressure_kpa": "p1", "initial_volume_litres": "v1", "final_volume_litres": "v2",
        "initial_temperature_c": "t1_c", "final_temperature_c": "t2_c",
    }
    for original, normalized_name in aliases.items():
        if original in parameters:
            normalized[normalized_name] = parameters[original]
    if "sensitivity_1" in parameters:
        normalized["sensitivity"] = parameters["sensitivity_1"]
        normalized["false_positive"] = parameters["false_positive_1"]
    check_prompt(task, normalized)
    return DERIVATIONS[family](slug, normalized, task["prompt"])


def check_prompt(task, p):
    """Check independently read mathematical facts, not builder text equality."""
    slug, text = task["template_id"], task["prompt"]
    compact = re.sub(r"\s+", "", text)
    if task["family"] == "reasoning":
        if slug in ("random_transfer", "hidden_urn_posterior"):
            for label, red_key, blue_key in (("A", "red_a", "blue_a"), ("B", "red_b", "blue_b")):
                match = re.search(rf"{label} has (\d+) red and (\d+) blue", text)
                if not match or tuple(map(int, match.groups())) != (integer(p, red_key), integer(p, blue_key)):
                    raise ValueError("Urn prompt and semantic counts disagree")
        else:
            match = re.search(r"(?:has|starts with) (\d+) red(?:,| and) (\d+) blue", text)
            if not match or tuple(map(int, match.groups())) != (integer(p, "red"), integer(p, "blue")):
                raise ValueError("Urn prompt and semantic counts disagree")
            if "green" in p and f"{p['green']} green" not in text:
                raise ValueError("Green-ball count in prompt differs")
        if slug in ("same_reinforcement", "opposite_reinforcement"):
            rule = "same color" if slug == "same_reinforcement" else "opposite color"
            if rule not in text or "return it" not in text or f"add {p['reinforcement']} new balls" not in text:
                raise ValueError("Reinforcement rule does not match the prompt")
        if slug == "replacement_count" and not ("replacing the selected ball" in text and "four times" in text and "exactly two" in text):
            raise ValueError("Replacement-count event differs from the declared question")
        if slug == "truncated_geometric":
            if ("with replacement" not in text or "counting the first draw as 1" not in text
                    or f"at most {p['deadline']}" not in text or f"T equals {p['target_time']}" not in text):
                raise ValueError("Geometric conditioning/index convention differs")
        if slug == "selective_return" and not ("other sampled ball stays out" in text and "return exactly one sampled red" in text):
            raise ValueError("Selective-return rule differs")
        if slug in ("capped_first_red_expectation", "expected_distinct_colors") and task["probability"]:
            raise ValueError("An expectation must not be probability-range gated")
        if slug == "weighted_without_replacement" and (p.get("blue_weight") != 1 or "without replacement" not in text):
            raise ValueError("Weighted draw rule differs")
    if task["family"] == "evidence":
        if "prior_y1" in p:
            match = re.search(r"P\(Y(?:1)?=1\)=([0-9/]+)", text)
            if not match or f(match.group(1)) != f(p["prior_y1"]):
                raise ValueError("Sensor prior in prompt differs from semantic metadata")
        if slug == "dependent_pair" and not ("Do not assume conditional independence" in text and "joint likelihoods" in text):
            raise ValueError("Joint rather than independent likelihood must be explicit")
        if slug in ("at_least_one_positive", "exactly_one_positive", "posterior_predictive") and "independent given Y" not in text:
            raise ValueError("Sensor independence assumption is missing")
        if slug == "at_least_one_positive" and "at least one" not in text:
            raise ValueError("Coarsened union evidence differs")
        if slug == "exactly_one_positive" and "exactly one" not in text:
            raise ValueError("Coarsened exclusive evidence differs")
        if slug == "noisy_channel" and "independently flips" not in text:
            raise ValueError("Channel model must be supplied")
        if slug == "latent_sensor_type" and "Independently of Y" not in text:
            raise ValueError("Sensor-type independence is missing")
        if slug == "markov_state" and not ("Y1" in text and "Y2" in text and "transition noise are independent" in text):
            raise ValueError("State-transition assumptions differ")
    if task["family"] == "algebra":
        facts = {
            "ratio_transfer": [f"A:B={p.get('ratio_a')}:{p.get('ratio_b')}",
                               f"ratio{p.get('final_ratio_a')}:{p.get('final_ratio_b')}"],
            "reciprocal_sum_ratio": [f"1/x+1/y={p.get('reciprocal_sum')}", f"x/y={p.get('ratio')}"],
            "geometric_three_sum": [f"ratio{p.get('ratio')}", f"sum{p.get('sum')}"],
            "line_interpolation": [f"({p.get('x1')},{p.get('y1')})", f"({p.get('x2')},{p.get('y2')})", f"x={p.get('target_x')}"],
            "mobius_inverse": [f"({p.get('a')}*x+{p.get('b')})/({p.get('c')}*x+{p.get('d')})={p.get('y')}"],
            "harmonic_mean_inverse": [f"and{p.get('known_value')}is{p.get('harmonic_mean')}", "2/(1/a+1/b)"],
            "rectangle_area_perimeter_diagonal": [f"perimeter{p.get('perimeter')}", f"diagonallength{p.get('diagonal')}"],
            "difference_of_squares_sum": [f"x-y={p.get('difference')}", f"x*x-y*y={p.get('squares_difference')}"],
            "product_reciprocal_sum": [f"x*y={p.get('product')}", f"1/x+1/y={p.get('reciprocal_sum')}"],
            "three_pairwise_sums": [f"x+y={p.get('xy')}", f"y+z={p.get('yz')}", f"z+x={p.get('zx')}"],
        }
        if any(fact not in compact for fact in facts[slug]):
            raise ValueError("Algebraic constraints in prompt differ from semantic metadata")
    if slug == "two_stage_bottleneck" and not ("already in steady state" in text and "After both stages" in text):
        raise ValueError("Bottleneck startup/yield interpretation is ambiguous")
    if slug == "gas_state" and ("C+273.15" not in text or num(p, "kelvin_offset") != Fraction(27315, 100)):
        raise ValueError("Absolute-temperature conversion is missing or wrong")
    if slug == "heat_equilibrium" and not ("no heat loss or phase change" in text and "mass times specific heat capacity times temperature change" in text):
        raise ValueError("Heat conservation law is not supplied")


def reasoning(slug, p, prompt):
    if slug in ("random_transfer", "hidden_urn_posterior"):
        ra = integer(p, "red_a", "a_red", "rA")
        ba = integer(p, "blue_a", "a_blue", "bA")
        rb = integer(p, "red_b", "b_red", "rB")
        bb = integer(p, "blue_b", "b_blue", "bB")
        if slug == "random_transfer":
            result = Fraction(0)
            for _, sequence, mass in draw_paths((ra, ba), 1):
                destination = (rb + (sequence[0] == 0), bb + (sequence[0] == 1))
                result += mass * event_probability(draw_paths(destination, 1), lambda path: path == (0,))
            return result
        prior = num(p, "prior_a", "priorA", "prior_urn_a")
        numerator = prior * event_probability(draw_paths((ra, ba), 2, replace=True), lambda path: path == (0, 0))
        other = (1 - prior) * event_probability(draw_paths((rb, bb), 2, replace=True), lambda path: path == (0, 0))
        return numerator / (numerator + other)
    red, blue = integer(p, "red", "r"), integer(p, "blue", "b")
    if slug == "replacement_count":
        n = integer(p, "draws", "n")
        k = integer(p, "target_red", "k", "red_count")
        return event_probability(draw_paths((red, blue), n, replace=True), lambda path: path.count(0) == k)
    if slug in ("same_reinforcement", "opposite_reinforcement"):
        c = integer(p, "reinforcement", "added", "c")
        paths = draw_paths((red, blue), 2, replace=True, reinforce=c,
                           opposite=slug == "opposite_reinforcement")
        return event_probability(paths, lambda path: path == (0, 0))
    if slug == "capped_first_red_expectation":
        cap = integer(p, "cap", "draw_cap")
        paths = draw_paths((red, blue), cap)
        return sum(mass * next((index + 1 for index, color in enumerate(path) if color == 0), cap)
                   for _, path, mass in paths)
    if slug == "truncated_geometric":
        target = integer(p, "target_time", "event_time", "target", "k")
        deadline = integer(p, "deadline", "maximum_time", "cap")
        paths = draw_paths((red, blue), deadline, replace=True)
        return event_probability(paths,
            lambda path: next((index + 1 for index, color in enumerate(path) if color == 0), None) == target,
            lambda path: 0 in path)
    if slug == "expected_distinct_colors":
        green = integer(p, "green", "g")
        n = integer(p, "draws", "sample_size", "n")
        return sum(mass * len(set(path)) for _, path, mass in draw_paths((red, blue, green), n))
    if slug == "selective_return":
        result = Fraction(0)
        for remaining, path, mass in draw_paths((red, blue), 2):
            state = list(remaining)
            state[0 if 0 in path else 1] += 1
            result += mass * Fraction(state[0], sum(state))
        return result
    if slug == "weighted_without_replacement":
        weight = num(p, "red_weight", "weight_red", "wred", "weight")
        return event_probability(draw_paths((red, blue), 2, weights=(weight, 1)), lambda path: path == (0, 0))
    raise ValueError(f"Unknown independently audited urn structure: {slug}")


def evidence(slug, p, prompt):
    if slug == "three_state":
        priors = [f(value) for value in pick(p, "priors", "state_priors")]
        likelihoods = [f(value) for value in pick(p, "likelihoods", "positive_likelihoods")]
        if len(priors) != 3 or len(likelihoods) != 3 or sum(priors) != 1:
            raise ValueError("Three-state priors are not a normalized model")
        masses = [prior * likelihood for prior, likelihood in zip(priors, likelihoods)]
        query = integer(p, "query_state", "query")
        return masses[query] / sum(masses)
    prior = num(p, "prior", "prior_y1", "prior_one") if slug != "stratified_population" else None
    if slug == "dependent_pair":
        positive_one = num(p, "joint_y1", "joint_11_y1", "joint_ab_y1", "jointAB_Y1")
        positive_zero = num(p, "joint_y0", "joint_11_y0", "joint_ab_y0", "jointAB_Y0")
        masses = [(1 - prior) * positive_zero, prior * positive_one]
        return masses[1] / sum(masses)
    if slug == "stratified_population":
        group = num(p, "group_weight", "weight_g", "weightG")
        y1 = num(p, "prior_g1", "prior_group1", "pY_G1")
        y2 = num(p, "prior_g2", "prior_group2", "pY_G2")
        sensitivity = num(p, "sensitivity", "sens")
        false_positive = num(p, "false_positive", "fp")
        evidence_mass = query_mass = Fraction(0)
        for group_mass, conditional_y in ((group, y1), (1 - group, y2)):
            for state in (0, 1):
                mass = group_mass * (conditional_y if state else 1 - conditional_y)
                mass *= sensitivity if state else false_positive
                evidence_mass += mass
                query_mass += mass * state
        return query_mass / evidence_mass
    if slug in ("asymmetric_positive", "noisy_channel"):
        sensitivity = num(p, "sensitivity", "sens")
        false_positive = num(p, "false_positive", "fp")
        if slug == "asymmetric_positive":
            return sensor_joint(prior, [(sensitivity, false_positive)], lambda readings: readings == (1,),
                                lambda state, readings: state == 1)
        flip = num(p, "flip", "flip_probability", "channel_flip")
        evidence_mass = query_mass = Fraction(0)
        for state in (0, 1):
            for latent in (0, 1):
                positive = sensitivity if state else false_positive
                mass = (prior if state else 1 - prior) * (positive if latent else 1 - positive)
                mass *= 1 - flip if latent else flip
                evidence_mass += mass
                query_mass += mass * state
        return query_mass / evidence_mass
    s1, f1 = num(p, "sensitivity1", "s1"), num(p, "false_positive1", "f1")
    s2, f2 = num(p, "sensitivity2", "s2"), num(p, "false_positive2", "f2")
    if slug in ("at_least_one_positive", "exactly_one_positive"):
        condition = (lambda readings: sum(readings) >= 1) if slug == "at_least_one_positive" else (lambda readings: sum(readings) == 1)
        return sensor_joint(prior, [(s1, f1), (s2, f2)], condition, lambda state, readings: state == 1)
    if slug == "posterior_predictive":
        return sensor_joint(prior, [(s1, f1), (s2, f2)], lambda readings: readings[0] == 1,
                            lambda state, readings: readings[1] == 1)
    if slug == "latent_sensor_type":
        type_weight = num(p, "type_weight", "weight_type1", "type_probability")
        evidence_mass = query_mass = Fraction(0)
        for weight, sensitivity, false_positive in ((type_weight, s1, f1), (1 - type_weight, s2, f2)):
            for state in (0, 1):
                mass = weight * (prior if state else 1 - prior) * (sensitivity if state else false_positive)
                evidence_mass += mass
                query_mass += mass * state
        return query_mass / evidence_mass
    if slug == "markov_state":
        p11, p01 = num(p, "p11", "transition_11"), num(p, "p01", "transition_01")
        evidence_mass = query_mass = Fraction(0)
        for first in (0, 1):
            for last in (0, 1):
                transition = p11 if first else p01
                mass = (prior if first else 1 - prior) * (transition if last else 1 - transition)
                mass *= (s1 if first else f1) * (s2 if last else f2)
                evidence_mass += mass
                query_mass += mass * last
        return query_mass / evidence_mass
    raise ValueError(f"Unknown independently audited evidence structure: {slug}")


def algebra(slug, p, prompt):
    if slug == "ratio_transfer":
        a, b = num(p, "ratio_a", "p"), num(p, "ratio_b", "q")
        transfer = num(p, "transfer", "t")
        c, d = num(p, "final_ratio_a", "u"), num(p, "final_ratio_b", "v")
        # Solve original A,B directly from their ratio and the after-transfer ratio.
        first, second = solve_linear([[b, -a], [d, -c]], [0, transfer * (d + c)])
        if first <= transfer or second <= 0:
            raise ValueError("Ratio-transfer counts must stay positive")
        return first
    if slug == "reciprocal_sum_ratio":
        total, ratio = num(p, "reciprocal_sum", "S", "sum"), num(p, "ratio", "r")
        # Solve for reciprocal variables U=1/x,V=1/y, where V=ratio*U.
        u, v = solve_linear([[1, 1], [-ratio, 1]], [total, 0])
        return 1 / u
    if slug == "geometric_three_sum":
        total, ratio = num(p, "total", "sum", "S"), num(p, "ratio", "r")
        first = solve_linear([[1 + ratio + ratio * ratio]], [total])[0]
        if first + first * ratio + first * ratio * ratio != total:
            raise ValueError("Geometric total failed substitution")
        return first
    if slug == "line_interpolation":
        x1, y1, x2, y2 = (num(p, key) for key in ("x1", "y1", "x2", "y2"))
        target = num(p, "target_x", "target", "x")
        slope, intercept = solve_linear([[x1, 1], [x2, 1]], [y1, y2])
        return slope * target + intercept
    if slug == "mobius_inverse":
        a, b, c, d, y = (num(p, key) for key in ("a", "b", "c", "d", "y"))
        x = solve_linear([[y * c - a]], [b - y * d])[0]
        if c * x + d == 0 or (a * x + b) / (c * x + d) != y:
            raise ValueError("Rational equation has no admissible solution")
        return x
    if slug == "harmonic_mean_inverse":
        harmonic, other = num(p, "harmonic_mean", "h"), num(p, "known_value", "known", "k")
        x = harmonic * other / (2 * other - harmonic)
        if x <= 0 or 2 / (1 / x + 1 / other) != harmonic:
            raise ValueError("Harmonic constraint failed substitution")
        return x
    if slug == "rectangle_area_perimeter_diagonal":
        perimeter, diagonal = num(p, "perimeter", "P"), num(p, "diagonal", "D")
        side_sum = perimeter / 2
        side_difference = exact_sqrt(2 * diagonal * diagonal - side_sum * side_sum)
        a, b = (side_sum + side_difference) / 2, (side_sum - side_difference) / 2
        if a <= 0 or b <= 0 or 2 * (a + b) != perimeter or a * a + b * b != diagonal * diagonal:
            raise ValueError("No positive rectangle satisfies the given perimeter/diagonal")
        return a * b
    if slug == "difference_of_squares_sum":
        difference = num(p, "difference", "d")
        squared_difference = num(p, "squares_difference", "square_difference", "D")
        total = squared_difference / difference
        x, y = (total + difference) / 2, (total - difference) / 2
        if x * x - y * y != squared_difference or x - y != difference:
            raise ValueError("Difference-of-squares constraints failed substitution")
        return x + y
    if slug == "product_reciprocal_sum":
        product = num(p, "product", "P")
        reciprocal_sum = num(p, "reciprocal_sum", "S")
        total = product * reciprocal_sum
        difference = exact_sqrt(total * total - 4 * product)
        x, y = (total + difference) / 2, (total - difference) / 2
        if not x or not y or x * y != product or 1 / x + 1 / y != reciprocal_sum:
            raise ValueError("Product/reciprocal constraints failed reconstruction")
        return x + y
    if slug == "three_pairwise_sums":
        xy, yz, zx = num(p, "xy", "a"), num(p, "yz", "b"), num(p, "zx", "c")
        return solve_linear([[1, 1, 0], [0, 1, 1], [1, 0, 1]], [xy, yz, zx])[0]
    raise ValueError(f"Unknown independently audited algebra structure: {slug}")


def units(slug, p, prompt):
    if slug == "river_current_inference":
        metres = num(p, "distance_km") * 1000
        downstream_seconds = num(p, "downstream_minutes") * 60
        upstream_seconds = num(p, "upstream_minutes") * 60
        downstream_speed, upstream_speed = metres / downstream_seconds, metres / upstream_seconds
        still_speed, current = solve_linear([[1, 1], [1, -1]], [downstream_speed, upstream_speed])
        if not 0 < current < still_speed:
            raise ValueError("River measurements do not imply a feasible positive current")
        return current
    if slug == "delayed_overtake":
        delay_seconds = num(p, "headstart_minutes", "headstart", "delay") * 60
        slow = num(p, "slow_kmh", "slow") * Fraction(1000, 3600)
        fast = num(p, "fast_kmh", "fast") * Fraction(1000, 3600)
        if fast <= slow:
            raise ValueError("Overtake speed must exceed leading speed")
        gap_metres = delay_seconds * slow
        return gap_metres / (fast - slow) / 60
    if slug == "train_bridge":
        metres = num(p, "train_metres", "train_m", "train") + num(p, "bridge_metres", "bridge_m", "bridge")
        speed = num(p, "speed_kmh", "speed") * Fraction(1000, 3600)
        return metres / speed
    if slug == "alternating_rate_cycle":
        first = num(p, "first_mlps", "a_mlps", "rate_a") / 1000
        second = num(p, "second_lpm", "b_lpm", "rate_b") / 60
        target = num(p, "target_litres", "target")
        volume = seconds = Fraction(0)
        for index in range(100):
            rate = first if index % 2 == 0 else second
            duration = min(Fraction(60), (target - volume) / rate)
            volume += rate * duration
            seconds += duration
            if volume == target:
                return seconds / 60
        raise ValueError("Alternating-pump target was not reached")
    if slug == "two_stage_bottleneck":
        a_per_second = num(p, "first_items_per_hour", "a_items_hour", "rate_a") / 3600
        b_per_second = num(p, "second_items_per_minute", "b_items_minute", "rate_b") / 60
        seconds = num(p, "minutes", "duration_minutes") * 60
        yield_fraction = num(p, "yield_fraction", "yield")
        return min(a_per_second, b_per_second) * seconds * yield_fraction
    if slug == "parallel_resistance":
        r1, r2 = num(p, "r1", "R1"), num(p, "r2", "R2")
        return 1 / (1 / r1 + 1 / r2)  # Currents at a one-volt applied potential.
    if slug in ("divided_dose", "divided_application"):
        kilograms = num(p, "weight_grams", "weight_g", "weight") / 1000
        milligrams_per_day = kilograms * num(p, "mg_per_kg_per_day", "dose_mg_kg_day", "dose")
        doses = num(p, "administrations", "doses_per_day", "doses")
        concentration = num(p, "mg_per_ml", "concentration")
        return milligrams_per_day / doses / concentration
    if slug == "rain_collection":
        square_metres = num(p, "width_m", "width") * num(p, "length_m", "length")
        metres_depth = num(p, "rain_mm", "rainfall_mm", "rain") / 1000
        cubic_metres = square_metres * metres_depth * num(p, "efficiency", "capture_fraction")
        return cubic_metres * 1000
    if slug == "heat_equilibrium":
        m1, m2, c1, c2, t1, t2 = (num(p, key) for key in ("m1", "m2", "c1", "c2", "t1", "t2"))
        temperature = solve_linear([[m1 * c1 + m2 * c2]], [m1 * c1 * t1 + m2 * c2 * t2])[0]
        if m1 * c1 * (temperature - t1) + m2 * c2 * (temperature - t2):
            raise ValueError("Heat conservation failed")
        return temperature
    if slug == "gas_state":
        pressure = num(p, "p1", "P1")
        v1, v2 = num(p, "v1", "V1"), num(p, "v2", "V2")
        t1 = num(p, "t1_celsius", "t1_c", "T1") + Fraction(27315, 100)
        t2 = num(p, "t2_celsius", "t2_c", "T2") + Fraction(27315, 100)
        if t1 <= 0 or t2 <= 0 or v2 <= 0:
            raise ValueError("Absolute temperature and volume must be positive")
        invariant = pressure * v1 / t1
        return invariant * t2 / v2
    raise ValueError(f"Unknown independently audited unit structure: {slug}")


DERIVATIONS = {"reasoning": reasoning, "evidence": evidence, "algebra": algebra, "units": units}


def audit():
    manifest = json.loads(BANK.read_text(encoding="utf-8"))
    tasks = manifest["tasks"]
    if len(tasks) != 80 or Counter(task["family"] for task in tasks) != Counter({name: 20 for name in FAMILIES}):
        raise ValueError("Expected exactly eighty questions, twenty per family")
    groups = defaultdict(list)
    for task in tasks:
        groups[task["group_id"]].append(task)
    if len(groups) != 40 or any(len(rows) != 2 for rows in groups.values()):
        raise ValueError("Expected forty groups with exactly two variants each")
    if Counter(rows[0]["family"] for rows in groups.values()) != Counter({name: 10 for name in FAMILIES}):
        raise ValueError("Each family needs ten structural groups")
    expected_close = {"dependent_pair", "line_interpolation", "delayed_overtake", "rain_collection"}
    for rows in groups.values():
        if len({row["template_id"] for row in rows}) != 1 or len({row["family"] for row in rows}) != 1:
            raise ValueError("A group crosses template/family definitions")
        if {row["variant_index"] for row in rows} != {1, 2}:
            raise ValueError("A group needs exactly the declared two variants")
        expected_class = "close_transfer" if rows[0]["template_id"] in expected_close else "distinct_dependency"
        if any(row.get("novelty_class") != expected_class for row in rows):
            raise ValueError("Pre-inference novelty classification differs from independent review")
        if any(row.get("split") != "confirmation" for row in rows):
            raise ValueError("Fresh question must remain in confirmation cohort")
    if len({task["prompt"] for task in tasks}) != 80 or len({task["id"] for task in tasks}) != 80:
        raise ValueError("Question IDs and prompts must be unique")
    old_paths = [ROOT / "config" / name for name in
                 ("full_benchmark.json", "baseline.json", "format_followup_tasks.json", "multi_agent_pilot.json")]
    old_tasks = [task for path in old_paths for task in json.loads(path.read_text())["tasks"]]
    if {task["prompt"] for task in tasks} & {task["prompt"] for task in old_tasks}:
        raise ValueError("A question exactly duplicates prior inspected text")
    old_group_ids = {task.get("group_id") for task in old_tasks}
    if old_group_ids & set(groups):
        raise ValueError("A fresh question reuses a prior group identity")
    sys.path.insert(0, str(ROOT))
    from calculator import evaluate_expression
    results = []
    for task in tasks:
        value = derive(task)
        if value != Fraction(task["gold_fraction"]):
            raise ValueError(f"Independent answer mismatch: {task['id']}: {value} != {task['gold_fraction']}")
        expression = task.get("reference_expression", task.get("parameters", {}).get("reference_expression"))
        if evaluate_expression(expression) != value:
            raise ValueError(f"Calculator witness differs: {task['id']}")
        if task["probability"] and not 0 < value < 1:
            raise ValueError("Probability reference must be strictly between zero and one")
        results.append({"id": task["id"], "family": task["family"], "group_id": task["group_id"],
                        "template_id": task["template_id"], "independent_fraction": str(value),
                        "novelty_class": task["novelty_class"], "prompt_semantics_checked": True,
                        "calculator_witness_equal": True, "method": METHODS[task["family"]]})
    inputs = [BANK, ROOT / "experiments/fresh_structure_study/bank.py", Path(__file__).resolve(),
              ROOT / "docs/FRESH_STRUCTURE_QUESTIONS.md", ROOT / "docs/FRESH_STRUCTURE_QUESTIONS.json", *old_paths]
    return {"schema_version": 1, "audit_id": "fresh-structure-independent-bank-audit-v1",
            "scope": "pre-inference exact-reference and declared-template audit; no model calls",
            "questions": 80, "structural_groups": 40, "variants_per_group": 2,
            "source_bindings": [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
                                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for path in inputs],
            "exact_prompt_duplicates_with_prior": 0, "reused_group_ids": 0,
            "independent_reference_mismatches": 0, "calculator_witness_mismatches": 0,
            "novelty_group_counts": {"distinct_dependency": 36, "close_transfer": 4},
            "novelty_question_counts": {"distinct_dependency": 72, "close_transfer": 8},
            "novelty_scope": "New declared generative templates audited against the prior bank; not proof of mathematical independence or absence from model pretraining.",
            "novelty_notes": NOVELTY_NOTES, "per_question": results}


NOVELTY_NOTES = {
    "review_basis": "Manual comparison of all forty new mechanism/constraint/query templates against the fifty-two full-bank templates and the active legacy pilot/baseline prompts before any fresh-bank inference.",
    "novelty_classes": {
        "distinct_dependency": "A new declared sampling update, latent dependency, event/query, nonlinear constraint, or dimensional relationship relative to the inspected bank; core arithmetic and standard mathematical knowledge remain shared.",
        "close_transfer": "An explicitly retained near-transfer formulation with shared mathematical structure but additional interpretation/inference; not presented as an unrelated new mathematical skill.",
    },
    "close_transfer_groups": {
        "dependent_pair": {"related_old_groups": ["full-v1-evidence-two_positive", "full-v1-evidence-two_conflict"],
                           "note": "Supplied joint likelihoods require declining the old conditional-independence product, but normalization reduces to the familiar single-event Bayes calculation."},
        "line_interpolation": {"related_old_groups": ["full-v1-algebra-affine", "full-v1-algebra-both_sides"],
                               "note": "Infer the line from two observations, then predict a coordinate. Affine mathematics is intentionally shared with earlier algebra."},
        "delayed_overtake": {"related_old_groups": ["full-v1-units-staged_pump", "full-v1-units-two_inflows_and_drain"],
                             "note": "Compute a head-start gap and solve a relative-rate closing equation; this composes familiar staged accumulation and net-rate mathematics."},
        "rain_collection": {"related_old_groups": ["full-v1-units-area_cm_to_m", "full-v1-units-density_mass"],
                            "note": "Infer retained volume from roof area, rain depth and capture fraction. Product arithmetic and dimensional conversion are close to older tasks."},
    },
    "replacement_before_freeze": {"removed": "opposing_meet", "reason": "Known-distance/two-speed closing time was a context-only isomorph of the old known-capacity/net-inflow problem.",
                                 "replacement": "river_current_inference", "new_requirement": "Infer an unobserved current from two observed equal-distance travel times via two latent velocity equations."},
    "expectation_tasks": {"templates": ["capped_first_red_expectation", "expected_distinct_colors"],
                          "questions": 4, "probability_range_gate": False,
                          "note": "These ask scalar expectations that can exceed one; the unchanged probability gate is disabled according to the actual question semantics."},
    "physics_conventions": "Resistance definition, heat conservation, ideal-gas relationship and Kelvin offset are supplied in prompts; no unsupported formula retrieval is required.",
    "bottleneck_convention": "Prompts explicitly state steady state, ignore start/end delays, and apply quality yield after both processing stages; variants make different stages binding.",
    "limitations": ["New group labels do not prove mathematical non-isomorphism or statistical independence across related templates.",
                    "The confirmation is held out from this project's prior model inference, not known to be absent from model pretraining.",
                    "Novelty strata are pre-inference qualitative design labels, not model-performance-selected subgroups; all eighty questions remain primary."],
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    result = audit()
    data = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise ValueError("Saved independent audit differs from deterministic recomputation")
        print("PASS: all80 references independently derived, all40 declared templates audited; JSON matches")
    else:
        OUTPUT.write_bytes(data)
        print(f"Saved independent bank audit to {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
