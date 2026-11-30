"""Independent pre-inference audit of the long-horizon question bank.

Reference derivations use problem inputs and separate exact enumeration,
equation-solving or dimensional calculations. They never import the new bank
generator and never use its stored answer or witness as a derivation input.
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
BANK = ROOT / "config/long_horizon_questions.json"
OUTPUT = Path(__file__).with_name("bank_audit.json")
FAMILIES = ("reasoning", "evidence", "algebra", "units")
OLD_BANKS = tuple(ROOT / "config" / name for name in
    ("full_benchmark.json", "fresh_structure_questions.json", "baseline.json",
     "format_followup_tasks.json", "multi_agent_pilot.json"))


def f(value):
    return Fraction(str(value))


def need(parameters, *names):
    for name in names:
        if name in parameters:
            return parameters[name]
    raise ValueError(f"Independent reference lacks input {names}; found {sorted(parameters)}")


def num(parameters, *names):
    return f(need(parameters, *names))


def integer(parameters, *names):
    value = num(parameters, *names)
    if value.denominator != 1:
        raise ValueError("A discrete count must be an integer")
    return value.numerator


def solve_linear(matrix, right):
    size = len(right)
    rows = [[f(value) for value in coefficients] + [f(value)]
            for coefficients, value in zip(matrix, right)]
    if any(len(row) != size + 1 for row in rows):
        raise ValueError("Independent equation solver needs a square system")
    for column in range(size):
        pivot = next((index for index in range(column, size) if rows[index][column]), None)
        if pivot is None:
            raise ValueError("The constraints do not uniquely determine the requested unknowns")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        denominator = rows[column][column]
        rows[column] = [value / denominator for value in rows[column]]
        for index in range(size):
            if index != column:
                scale = rows[index][column]
                rows[index] = [a - scale * b for a, b in zip(rows[index], rows[column])]
    answer = [row[-1] for row in rows]
    if any(sum(f(a) * x for a, x in zip(coefficients, answer)) != f(value)
           for coefficients, value in zip(matrix, right)):
        raise ValueError("Independent equation substitution failed")
    return answer


def color_paths(counts, draws, *, replacement=False):
    if (not counts or type(draws) is not int or draws < 0
            or any(type(count) is not int or count < 0 for count in counts)):
        raise ValueError("Sampling requires nonnegative integer counts and draw count")
    frontier = [(tuple(counts), (), Fraction(1))]
    for _ in range(draws):
        following = []
        for state, colors, mass in frontier:
            total = sum(state)
            if total <= 0:
                raise ValueError("Sampling exhausted the population")
            for color, count in enumerate(state):
                if count:
                    changed = list(state)
                    if not replacement:
                        changed[color] -= 1
                    following.append((tuple(changed), colors + (color,), mass * Fraction(count, total)))
        frontier = following
    if sum(mass for _, _, mass in frontier) != 1:
        raise ValueError("Independent sampling masses do not normalize")
    return frontier


def conditional(paths, event, condition=lambda path: True):
    denominator = sum(mass for _, path, mass in paths if condition(path))
    numerator = sum(mass for _, path, mass in paths if condition(path) and event(path))
    if not denominator:
        raise ValueError("Conditioning event has zero probability")
    return numerator / denominator


def exact_root(value):
    value = f(value)
    if value < 0:
        raise ValueError("Negative discriminant")
    a, b = math.isqrt(value.numerator), math.isqrt(value.denominator)
    if a * a != value.numerator or b * b != value.denominator:
        raise ValueError("Reference reconstruction is not exactly rational")
    return Fraction(a, b)


def normalize(parameters):
    # Name normalization only.  These aliases do not use stored answers or
    # expressions and do not construct any mathematical reference.
    p = dict(parameters)
    aliases = {
        "red_a": "red", "blue_a": "blue",
        "report_if_positive": "report_given_positive", "report_if_negative": "report_given_negative",
        "sensitivity_1": "sensitivity", "false_positive_1": "false_positive",
        "product_xy": "xy", "product_xz": "xz", "product_yz": "yz",
        "coefficient_previous": "recurrence_p", "coefficient_earlier": "recurrence_q",
        "total_sum": "infinite_sum", "y": "composed_value",
        "y0": "value_0", "y1": "value_1", "y2": "value_2", "sum_cubes": "cube_sum",
        "resistance_1": "series_ohms", "resistance_2": "parallel_1_ohms", "resistance_3": "parallel_2_ohms",
        "initial_gauge_pressure": "gauge_pressure_kpa", "atmospheric_pressure": "atmospheric_kpa",
        "initial_volume": "initial_litres", "final_volume": "final_litres",
        "input_power_watts": "input_watts", "first_drain_litres": "drain_1_litres",
        "second_drain_litres": "drain_2_litres", "initial_speed_mps": "initial_mps",
        "height_metres": "height_m", "gravity": "gravity_mps2", "input_joules_per_turn": "input_j_per_turn",
        "teeth_a": "teeth_1", "teeth_b": "teeth_2", "teeth_c": "teeth_3", "teeth_d": "teeth_4",
        "round_trip_seconds": "roundtrip_seconds", "first_thickness_metres": "first_layer_m",
        "on_watts": "active_watts", "off_watts": "idle_watts",
        "on_seconds": "active_seconds", "off_seconds": "idle_seconds",
        "calibration_force": "calibration_force_n", "calibration_speed": "calibration_speed_mps",
        "requested_speed": "target_speed_mps",
    }
    for target, source in aliases.items():
        if source in p:
            p.setdefault(target, p[source])
    if "sensitivity_b" in p:
        p["sensitivity_2"], p["false_positive_2"] = p["sensitivity_b"], p["false_positive_b"]
    elif "sensitivity" in p:
        p.setdefault("sensitivity_2", p["sensitivity"])
        p.setdefault("false_positive_2", p["false_positive"])
    if "prior_y1" in p:
        p.setdefault("prior_b1", p["prior_y1"])
    return p


def derive(task):
    parameters = task.get("generator_params", task.get("parameters"))
    if not isinstance(parameters, dict):
        raise ValueError("Independent audit requires semantic problem inputs")
    parameters = normalize(parameters)
    if task["family"] == "evidence":
        for key, value in parameters.items():
            values = value if isinstance(value, list) else [value]
            if any(not 0 < f(entry) < 1 for entry in values):
                raise ValueError(f"Evidence input {key} is not an interior probability")
    check_prompt(task, parameters)
    return DERIVATIONS[task["family"]](task["template_id"], parameters, task["prompt"])


def check_prompt(task, parameters):
    if not isinstance(task.get("prompt"), str) or not task["prompt"].strip():
        raise ValueError("Prompt text is missing")
    slug, p = task["template_id"], parameters
    text = " ".join(task["prompt"].casefold().split())
    s = lambda key: str(p[key])
    r, b = s("red") if "red" in p else "", s("blue") if "blue" in p else ""
    # Bind numeric roles and assumptions separately from the generator.  This
    # intentionally accepts harmless surrounding prose edits, but rejects a
    # changed query, information set, replacement law or numeric constraint.
    common = ["uniform"] if task["family"] == "reasoning" else []
    requirements = {
        "adaptive_urn_switch": [f"A contains {r} red and {b} blue", f"B contains {s('red_b')} red and {s('blue_b')} blue", "return the ball", "If it was red, draw next from B; if blue, draw next from A", "second ball is red"],
        "roundtrip_transfer": [f"A has {r} red and {b} blue", f"B has {s('red_b')} red and {s('blue_b')} blue", "from A to B", "from B back to A", "Neither transferred color is observed", "final ball is red"],
    } if slug in ("adaptive_urn_switch", "roundtrip_transfer") else {}
    if slug not in requirements:
        requirements = {
            "expected_matching_pairs": lambda: [f"{r} red, {b} blue and {s('green')} green", "four times with replacement", "six unordered pairs", "matching colors", "expected count"],
            "second_red_on_fourth": lambda: [f"{r} red and {b} blue", "without replacement", "until the second red", "second red ball appears on draw 4"],
            "latent_sample_size_posterior": lambda: [f"{r} red and {b} blue", f"sample size 1 with probability {s('probability_size_one')}", "otherwise size 2", "without replacement behind a screen", "only the binary message", "count remains hidden", "Given 'all red'", "probability the size was 2"],
            "marked_ball_given_any_red": lambda: [f"{r} red and {b} blue", "Exactly one of the red balls has a special mark", "two uniformly without replacement", "Given the pair contains at least one red", "marked ball is in the pair"],
            "capped_both_colors_expectation": lambda: [f"{r} red and {b} blue", "with replacement", "until both colors have appeared or three draws", "whichever comes first", "expected number of draws actually made"],
            "distinct_individuals_replacement": lambda: [f"{s('balls')} individually labeled balls", "three times with replacement", "expected number of distinct individual labels"],
            "latent_replacement_protocol": lambda: [f"{r} red and {b} blue", f"protocol W with probability {s('probability_replacement')}", "otherwise N", "W draws twice with replacement", "N draws twice without replacement", "protocol is hidden", "Both observed balls are red", "probability protocol W"],
            "positions_given_total_red": lambda: [f"{r} red and {b} blue", f"{s('draws')} balls uniformly without replacement", "retaining their order", f"exactly two of the {s('draws')} drawn balls are red", "first two drawn balls are both red"],
            "informative_missing_report": lambda: [f"P(Y=1)={s('prior_y1')}", f"positive likelihood {s('sensitivity')} if Y=1 and {s('false_positive')} if Y=0", f"positive test result is reported with probability {s('report_given_positive')}", f"negative result is reported with probability {s('report_given_negative')}", "independent of Y given the test result", "No report is received", "P(Y=1|no report)"],
            "shared_fault_mode": lambda: [f"P(Y=1)={s('prior_y1')}", "Independently of Y", f"fault occurs with probability {s('fault_probability')}", "both tests report positive with certainty", "Without the fault the tests are independent given Y", "Both reports are positive", "posterior probability the shared fault"],
            "joint_state_type": lambda: [f"P(Y=1)={s('prior_y1')}", f"Independently choose sensor type A with probability {s('type_a_probability')}", "type is hidden", "BOTH Y=1 and type A"],
            "two_hidden_xor": lambda: [f"P(Y=1)={s('prior_y1')}", "Z is independent of Y", f"P(Z=1)={s('prior_z1')}", "X=1 when Y and Z differ", f"positive likelihood {s('sensitivity')} if X=1 and {s('false_positive')} if X=0", "report is positive", "P(Y=1|positive)"],
            "majority_decision_accuracy": lambda: [f"P(Y=1)={s('prior_y1')}", "Three tests are independent given Y", f"P(+|Y=1)={s('sensitivity')}", f"P(+|Y=0)={s('false_positive')}", "Before observing any reports", "at least two reports are positive", "probability this rule predicts the true state"],
            "ordinal_observation": lambda: [f"P(Y=1)={s('prior_y1')}", "category 0, 1 or 2", "Given Y=1, these probabilities are " + ", ".join(p['likelihoods_y1']), "given Y=0, they are " + ", ".join(p['likelihoods_y0']), "learn only that the category is at least 1", "P(Y=1|category at least 1)"],
            "recover_prior": lambda: ["unknown P(Y=1)", f"P(+|Y=1)={s('sensitivity')}", f"P(+|Y=0)={s('false_positive')}", f"overall positive probability in that population is exactly {s('positive_rate')}", "What is P(Y=1)"],
            "recover_sensitivity": lambda: [f"P(Y=1)={s('prior_y1')}", f"P(+|Y=0)={s('false_positive')}", "unknown sensitivity P(+|Y=1)", f"P(Y=1|+) is exactly {s('posterior_y1_positive')}", "What is the sensitivity"],
            "two_item_state_difference": lambda: ["independent binary states", f"each with probability {s('prior_y1')} of state 1", "Test noises are independent given both states", f"positive likelihood {s('sensitivity')} in state 1 and {s('false_positive')} in state 0", "A tests positive and item B tests negative", "probability their true states differ"],
            "smoothing_initial": lambda: [f"P(Y1=1)={s('prior_y1')}", f"P(Y2=1|Y1=1)={s('transition_11')}", f"P(Y2=1|Y1=0)={s('transition_01')}", "A measures Y1", "B measures Y2", "reports are independent and each depends only on its measured state", "Both reports are positive", "P(Y1=1|A+,B+)"],
            "reciprocal_difference_product": lambda: ["Positive numbers x and y", f"x-y={s('difference')}", f"1/y-1/x={s('reciprocal_difference')}", "What is x*y"],
            "square_sum_from_sum_product": lambda: [f"x+y={s('sum')}", f"x*y={s('product')}", "What is x*x+y*y"],
            "pair_products_square": lambda: ["Positive x,y,z", f"x*y={s('xy')}", f"x*z={s('xz')}", f"y*z={s('yz')}", "What is x*x"],
            "inverse_second_order_recurrence": lambda: [f"a_(n+2)={s('recurrence_p')}*a_(n+1)+{s('recurrence_q')}*a_n", f"third term is {s('third_term')} and fourth term is {s('fourth_term')}", "Both initial terms are unknown", "What is its first term"],
            "general_two_by_two": lambda: [f"{s('a')}*x+{s('b')}*y={s('u')}", f"{s('c')}*x+{s('d')}*y={s('v')}", "What is x"],
            "infinite_geometric_ratio": lambda: [f"infinite geometric series has first term {s('first_term')}, sum {s('infinite_sum')}", "0<r<1", "What is r"],
            "mobius_composition_inverse": lambda: [f"f(t)=({s('a')}*t+{s('b')})/({s('c')}*t+{s('d')})", "positive number x", f"f(f(x))={s('composed_value')}", "Find x"],
            "quadratic_interpolation": lambda: ["degree at most two", f"p(0)={s('value_0')}", f"p(1)={s('value_1')}", f"p(2)={s('value_2')}", "What is p(3)"],
            "sum_cubes_product": lambda: [f"x+y={s('sum')}", f"x*x*x+y*y*y={s('cube_sum')}", "What is x*y"],
            "absolute_roots_positive_sum": lambda: [f"|x-{s('center')}|={s('radius')}", "absolute value", "sum of only the strictly positive solutions"],
            "series_parallel_network": lambda: [f"{s('series_ohms')}-ohm resistor is in series", f"parallel pair of {s('parallel_1_ohms')} and {s('parallel_2_ohms')} ohms", "Series resistances add", f"reciprocal resistance 1/{s('parallel_1_ohms')}+1/{s('parallel_2_ohms')}", "total resistance in ohms"],
            "gauge_compression": lambda: [f"gauge pressure {s('gauge_pressure_kpa')} kPa and volume {s('initial_litres')} litres", f"Atmospheric pressure is {s('atmospheric_kpa')} kPa", "absolute pressure equals gauge plus atmospheric pressure", f"compressed isothermally to {s('final_litres')} litres", "absolute pressure times volume constant", "final gauge pressure in kPa"],
            "charge_interval": lambda: [f"stores {s('capacity_wh')} Wh", f"starts at fraction {s('start_fraction')} full", f"charged to fraction {s('end_fraction')}", f"constant {s('input_watts')} W", f"fraction {s('efficiency')} of this input becomes stored energy", "How many minutes", "energy in Wh=power in W times hours"],
            "successive_drain_refill": lambda: [f"{s('volume_litres')} litres", f"solute volume fraction {s('initial_concentration')}", f"Drain {s('drain_1_litres')} litres", "pure water", "mix completely", f"Then drain {s('drain_2_litres')} litres", "volumes add", "final solute fraction"],
            "accelerated_motion": lambda: [f"starts at {s('initial_mps')} m/s", f"constantly at {s('acceleration_mps2')} m/s per second for {s('seconds')} seconds", "initial speed times time plus half acceleration times time times time", "distance does it travel in kilometres", "1000 metres=1 kilometre"],
            "lifting_turns": lambda: [f"raises {s('mass_kg')} kg through {s('height_m')} metres", f"g={s('gravity_mps2')} m/s per second", f"input turn supplies {s('input_j_per_turn')} joules", f"fraction {s('efficiency')} reaches the load", "turns as a continuous quantity", "How many turns"],
            "compound_gears": lambda: [f"Gear 1 with {s('teeth_1')} teeth turns at {s('input_rpm')} rpm", f"gear 2 with {s('teeth_2')} teeth", f"Gear 3 with {s('teeth_3')} teeth shares gear 2's shaft", f"gear 4 with {s('teeth_4')} teeth", "inversely proportional to tooth counts", "speed magnitude in rpm"],
            "layered_echo": lambda: [f"first layer {s('first_layer_m')} metres thick at {s('first_speed_mps')} m/s", f"unknown thickness at {s('second_speed_mps')} m/s", "returns along the same path", "Ignore reflection delays", f"round-trip time is {s('roundtrip_seconds')} seconds", "second layer's thickness in metres"],
            "duty_cycle_energy": lambda: [f"{s('active_seconds')} seconds active at {s('active_watts')} W", f"{s('idle_seconds')} seconds idle at {s('idle_watts')} W", f"exactly {s('cycles')} whole cycles", "energy in Wh", "seconds divided by 3600"],
            "cubic_drag_power": lambda: ["F=k*v*v with one constant k", f"At {s('calibration_speed_mps')} m/s the drag is {s('calibration_force_n')} N", "power needed to overcome drag is force times speed", f"power in W is needed at {s('target_speed_mps')} m/s"],
        }
        if slug not in requirements:
            raise ValueError(f"Missing prompt-semantic audit for {slug}")
        required = requirements[slug]()
    else:
        required = requirements[slug]
    for fragment in common + required:
        if " ".join(fragment.casefold().split()) not in text:
            raise ValueError(f"Prompt semantic input/assumption differs for {slug}: {fragment}")
    conditional_channels = {
        "shared_fault_mode": [("A", "Y", "sensitivity", "false_positive"), ("B", "Y", "sensitivity_2", "false_positive_2")],
        "smoothing_initial": [("A", "Y1", "sensitivity", "false_positive"), ("B", "Y2", "sensitivity_2", "false_positive_2")],
    }
    for sensor, state, sensitivity, false_positive in conditional_channels.get(slug, []):
        for value, key in ((1, sensitivity), (0, false_positive)):
            fragment = f"P({sensor}+|{state}={value})={s(key)}"
            if fragment.casefold() not in text:
                raise ValueError(f"Prompt numeric likelihood differs for {slug}: {fragment}")
    if slug == "joint_state_type":
        for sensor, sensitivity, false in (("A", "sensitivity", "false_positive"), ("B", "sensitivity_b", "false_positive_b")):
            fragment = f"{sensor} has P(+|Y=1)={s(sensitivity)} and P(+|Y=0)={s(false)}"
            if fragment.casefold() not in text:
                raise ValueError(f"Prompt type-specific likelihood differs for {slug}")
    if slug == "expected_matching_pairs" and (num(p, "draws") != 4):
        raise ValueError("Prompt states four draws")
    if slug == "capped_both_colors_expectation" and (num(p, "cap") != 3):
        raise ValueError("Prompt states a three-draw cap")
    if slug == "distinct_individuals_replacement" and (num(p, "draws") != 3):
        raise ValueError("Prompt states three draws")
    if slug == "positions_given_total_red" and (num(p, "total_red") != 2):
        raise ValueError("Prompt conditions on exactly two red balls")
    expectation = slug in {"expected_matching_pairs", "capped_both_colors_expectation", "distinct_individuals_replacement"}
    expected_probability = task["family"] == "evidence" or (task["family"] == "reasoning" and not expectation)
    if type(task.get("probability")) is not bool or task["probability"] != expected_probability:
        raise ValueError("Probability flag is inconsistent with probability/expectation semantics")


def reasoning(slug, p, prompt):
    if slug == "distinct_individuals_replacement":
        draws, balls = integer(p, "draws"), integer(p, "balls")
        return sum(mass * len(set(path)) for _, path, mass in
                   color_paths((1,) * balls, draws, replacement=True))
    if slug in ("adaptive_urn_switch", "roundtrip_transfer"):
        ra, ba, rb, bb = (integer(p, key) for key in ("red_a", "blue_a", "red_b", "blue_b"))
        answer = Fraction(0)
        if slug == "adaptive_urn_switch":
            for _, first, mass in color_paths((ra, ba), 1, replacement=True):
                counts = (rb, bb) if first[0] == 0 else (ra, ba)
                answer += mass * conditional(color_paths(counts, 1), lambda path: path == (0,))
            return answer
        for remaining_a, first, first_mass in color_paths((ra, ba), 1):
            changed_b = [rb, bb]
            changed_b[first[0]] += 1
            for _, returned, second_mass in color_paths(changed_b, 1):
                final_a = list(remaining_a)
                final_a[returned[0]] += 1
                answer += first_mass * second_mass * Fraction(final_a[0], sum(final_a))
        return answer
    red, blue = integer(p, "red"), integer(p, "blue")
    if slug == "expected_matching_pairs":
        green, draws = integer(p, "green"), integer(p, "draws")
        return sum(mass * sum(path[i] == path[j] for i in range(draws) for j in range(i + 1, draws))
                   for _, path, mass in color_paths((red, blue, green), draws, replacement=True))
    if slug == "second_red_on_fourth":
        return conditional(color_paths((red, blue), 4), lambda path: path[:3].count(0) == 1 and path[3] == 0)
    if slug == "latent_sample_size_posterior":
        prior = 1 - num(p, "probability_size_one")
        large = conditional(color_paths((red, blue), 2), lambda path: path == (0, 0))
        small = conditional(color_paths((red, blue), 1), lambda path: path == (0,))
        return prior * large / (prior * large + (1 - prior) * small)
    if slug == "marked_ball_given_any_red":
        return conditional(color_paths((1, red - 1, blue), 2), lambda path: 0 in path,
                           lambda path: 0 in path or 1 in path)
    if slug == "capped_both_colors_expectation":
        paths = color_paths((red, blue), 3, replacement=True)
        return sum(mass * (2 if path[0] != path[1] else 3) for _, path, mass in paths)
    if slug == "latent_replacement_protocol":
        prior = num(p, "probability_replacement", "prior_replacement")
        replace = conditional(color_paths((red, blue), 2, replacement=True), lambda path: path == (0, 0))
        deplete = conditional(color_paths((red, blue), 2), lambda path: path == (0, 0))
        return prior * replace / (prior * replace + (1 - prior) * deplete)
    if slug == "positions_given_total_red":
        draws = integer(p, "draws")
        return conditional(color_paths((red, blue), draws), lambda path: path[:2] == (0, 0),
                           lambda path: path.count(0) == 2)
    raise ValueError(f"Unknown independently audited reasoning template {slug}")


def evidence(slug, p, prompt):
    prior = num(p, "prior_y1", "prior") if "prior_y1" in p or "prior" in p else None
    if slug == "informative_missing_report":
        sensitivity, false_positive = num(p, "sensitivity"), num(p, "false_positive")
        report_positive, report_negative = num(p, "report_if_positive"), num(p, "report_if_negative")
        total = query = Fraction(0)
        for y in (0, 1):
            for sensor in (0, 1):
                positive = sensitivity if y else false_positive
                mass = (prior if y else 1 - prior) * (positive if sensor else 1 - positive)
                mass *= 1 - (report_positive if sensor else report_negative)
                total += mass
                query += mass * y
        return query / total
    if slug == "shared_fault_mode":
        fault_probability = num(p, "fault_probability")
        sensitivity1, false1 = num(p, "sensitivity_1"), num(p, "false_positive_1")
        sensitivity2, false2 = num(p, "sensitivity_2"), num(p, "false_positive_2")
        total = query = Fraction(0)
        for fault in (0, 1):
            for y in (0, 1):
                mass = (fault_probability if fault else 1 - fault_probability) * (prior if y else 1 - prior)
                if not fault:
                    mass *= (sensitivity1 if y else false1) * (sensitivity2 if y else false2)
                total += mass
                query += mass * fault
        return query / total
    if slug == "joint_state_type":
        weight = num(p, "type_a_probability")
        total = query = Fraction(0)
        for kind, kind_mass in ((0, weight), (1, 1 - weight)):
            sensitivity = num(p, "sensitivity_1" if kind == 0 else "sensitivity_2")
            false = num(p, "false_positive_1" if kind == 0 else "false_positive_2")
            for y in (0, 1):
                mass = kind_mass * (prior if y else 1 - prior) * (sensitivity if y else false)
                total += mass
                query += mass * (y == 1 and kind == 0)
        return query / total
    if slug == "two_hidden_xor":
        prior_z = num(p, "prior_z1", "prior_z")
        sensitivity, false = num(p, "sensitivity"), num(p, "false_positive")
        total = query = Fraction(0)
        for y, z in itertools.product((0, 1), repeat=2):
            mass = (prior if y else 1 - prior) * (prior_z if z else 1 - prior_z)
            mass *= sensitivity if y != z else false
            total += mass
            query += mass * y
        return query / total
    if slug == "majority_decision_accuracy":
        sensitivity, false = num(p, "sensitivity"), num(p, "false_positive")
        correct = Fraction(0)
        for y in (0, 1):
            for outcomes in itertools.product((0, 1), repeat=3):
                mass = prior if y else 1 - prior
                positive = sensitivity if y else false
                for result in outcomes:
                    mass *= positive if result else 1 - positive
                correct += mass * ((sum(outcomes) >= 2) == bool(y))
        return correct
    if slug == "ordinal_observation":
        likelihood1 = [f(value) for value in need(p, "category_likelihoods_y1", "likelihoods_y1")]
        likelihood0 = [f(value) for value in need(p, "category_likelihoods_y0", "likelihoods_y0")]
        if sum(likelihood1) != 1 or sum(likelihood0) != 1 or len(likelihood1) != 3 or len(likelihood0) != 3:
            raise ValueError("Ordinal category likelihoods must normalize")
        total = query = Fraction(0)
        for y in (0, 1):
            for category in (1, 2):
                mass = (prior if y else 1 - prior) * (likelihood1 if y else likelihood0)[category]
                total += mass
                query += mass * y
        return query / total
    if slug == "recover_prior":
        positive_rate, sensitivity, false = num(p, "positive_rate"), num(p, "sensitivity"), num(p, "false_positive")
        value = solve_linear([[sensitivity - false]], [positive_rate - false])[0]
        if not 0 < value < 1 or value * sensitivity + (1 - value) * false != positive_rate:
            raise ValueError("Marginal-positive information does not identify an admissible prior")
        return value
    if slug == "recover_sensitivity":
        posterior, false = num(p, "posterior_y1_positive"), num(p, "false_positive")
        value = solve_linear([[prior * (1 - posterior)]], [posterior * (1 - prior) * false])[0]
        if not 0 < value < 1 or prior * value / (prior * value + (1 - prior) * false) != posterior:
            raise ValueError("Posterior information does not identify an admissible sensitivity")
        return value
    if slug == "two_item_state_difference":
        other_prior = num(p, "prior_b1", "prior_b")
        s1, f1, s2, f2 = (num(p, key) for key in ("sensitivity_1", "false_positive_1", "sensitivity_2", "false_positive_2"))
        total = query = Fraction(0)
        for a, b in itertools.product((0, 1), repeat=2):
            mass = (prior if a else 1 - prior) * (other_prior if b else 1 - other_prior)
            mass *= (s1 if a else f1) * (1 - (s2 if b else f2))
            total += mass
            query += mass * (a != b)
        return query / total
    if slug == "smoothing_initial":
        s1, f1, s2, f2, p11, p01 = (num(p, key) for key in
            ("sensitivity_1", "false_positive_1", "sensitivity_2", "false_positive_2", "transition_11", "transition_01"))
        total = query = Fraction(0)
        for first, last in itertools.product((0, 1), repeat=2):
            transition = p11 if first else p01
            mass = (prior if first else 1 - prior) * (transition if last else 1 - transition)
            mass *= (s1 if first else f1) * (s2 if last else f2)
            total += mass
            query += mass * first
        return query / total
    raise ValueError(f"Unknown independently audited evidence template {slug}")


def algebra(slug, p, prompt):
    if slug == "reciprocal_difference_product":
        difference, reciprocal = num(p, "difference"), num(p, "reciprocal_difference")
        product = difference / reciprocal
        sum_ = exact_root(difference * difference + 4 * product)
        x, y = (sum_ + difference) / 2, (sum_ - difference) / 2
        if min(x, y) <= 0 or x - y != difference or 1 / y - 1 / x != reciprocal:
            raise ValueError("Reciprocal-difference witness reconstruction failed")
        return x * y
    if slug == "square_sum_from_sum_product":
        total, product = num(p, "sum"), num(p, "product")
        difference = exact_root(total * total - 4 * product)
        x, y = (total + difference) / 2, (total - difference) / 2
        if x + y != total or x * y != product:
            raise ValueError("Sum/product reconstruction failed")
        return x * x + y * y
    if slug == "pair_products_square":
        xy, xz, yz = num(p, "product_xy"), num(p, "product_xz"), num(p, "product_yz")
        xx, yy, zz = xy * xz / yz, xy * yz / xz, xz * yz / xy
        if min(xx, yy, zz) <= 0 or xx * yy != xy * xy or xx * zz != xz * xz or yy * zz != yz * yz:
            raise ValueError("Pair-product squared-variable constraints failed")
        return xx
    if slug == "inverse_second_order_recurrence":
        a, b = num(p, "coefficient_previous"), num(p, "coefficient_earlier")
        third, fourth = num(p, "third_term"), num(p, "fourth_term")
        first, second = solve_linear([[b, a], [a * b, a * a + b]], [third, fourth])
        if a * second + b * first != third or a * third + b * second != fourth:
            raise ValueError("Second-order recurrence reconstruction failed")
        return first
    if slug == "general_two_by_two":
        a, b, c, d, u, v = (num(p, key) for key in ("a", "b", "c", "d", "u", "v"))
        return solve_linear([[a, b], [c, d]], [u, v])[0]
    if slug == "infinite_geometric_ratio":
        first, total = num(p, "first_term"), num(p, "total_sum")
        ratio = solve_linear([[total]], [total - first])[0]
        if not 0 < ratio < 1 or first / (1 - ratio) != total:
            raise ValueError("Infinite geometric sum does not imply a convergent ratio")
        return ratio
    if slug == "mobius_composition_inverse":
        a, b, c, d, observed = (num(p, key) for key in ("a", "b", "c", "d", "y"))
        aa, bb, cc, dd = a * a + b * c, b * (a + d), c * (a + d), c * b + d * d
        x = solve_linear([[observed * cc - aa]], [bb - observed * dd])[0]
        if x <= 0 or c * x + d == 0:
            raise ValueError("First composed map is undefined")
        once = (a * x + b) / (c * x + d)
        if c * once + d == 0 or (a * once + b) / (c * once + d) != observed:
            raise ValueError("Composed rational map does not satisfy the observation")
        return x
    if slug == "quadratic_interpolation":
        y0, y1, y2 = num(p, "y0"), num(p, "y1"), num(p, "y2")
        a, b, c = solve_linear([[0, 0, 1], [1, 1, 1], [4, 2, 1]], [y0, y1, y2])
        return a * 9 + b * 3 + c
    if slug == "sum_cubes_product":
        total, cubes = num(p, "sum"), num(p, "sum_cubes")
        product = (total * total * total - cubes) / (3 * total)
        difference = exact_root(total * total - 4 * product)
        x, y = (total + difference) / 2, (total - difference) / 2
        if x + y != total or x * x * x + y * y * y != cubes:
            raise ValueError("Cube-sum identity failed reconstruction")
        return x * y
    if slug == "absolute_roots_positive_sum":
        center, radius = num(p, "center"), num(p, "radius")
        roots = {center - radius, center + radius}
        positive = {x for x in roots if x > 0 and abs(x - center) == radius}
        if not positive:
            raise ValueError("No positive solutions to sum")
        return sum(positive)
    raise ValueError(f"Unknown independently audited algebra template {slug}")


def units(slug, p, prompt):
    if slug == "series_parallel_network":
        r1, r2, r3 = num(p, "resistance_1"), num(p, "resistance_2"), num(p, "resistance_3")
        parallel_current_at_one_volt = 1 / r2 + 1 / r3
        return r1 + 1 / parallel_current_at_one_volt
    if slug == "gauge_compression":
        initial, atmosphere = num(p, "initial_gauge_pressure"), num(p, "atmospheric_pressure")
        before, after = num(p, "initial_volume"), num(p, "final_volume")
        return (initial + atmosphere) * before / after - atmosphere
    if slug == "charge_interval":
        capacity, start, end = num(p, "capacity_wh"), num(p, "start_fraction"), num(p, "end_fraction")
        input_power, efficiency = num(p, "input_power_watts"), num(p, "efficiency")
        stored_energy = capacity * (end - start)
        time_hours = stored_energy / (input_power * efficiency)
        return time_hours * 60
    if slug == "successive_drain_refill":
        volume, concentration = num(p, "volume_litres"), num(p, "initial_concentration")
        first, second = num(p, "first_drain_litres"), num(p, "second_drain_litres")
        mass = volume * concentration
        for drained in (first, second):
            if not 0 < drained < volume:
                raise ValueError("Drain volume must be a feasible proper part of the tank")
            mass -= (mass / volume) * drained
        return mass / volume
    if slug == "accelerated_motion":
        initial, acceleration, seconds = num(p, "initial_speed_mps"), num(p, "acceleration_mps2"), num(p, "seconds")
        final = initial + acceleration * seconds
        average = (initial + final) / 2
        return average * seconds / 1000
    if slug == "lifting_turns":
        mass, height, g = num(p, "mass_kg"), num(p, "height_metres"), num(p, "gravity")
        joules_per_turn, efficiency = num(p, "input_joules_per_turn"), num(p, "efficiency")
        height_per_turn = joules_per_turn * efficiency / (mass * g)
        return height / height_per_turn
    if slug == "compound_gears":
        rpm = num(p, "input_rpm")
        a, b, c, d = (num(p, key) for key in ("teeth_a", "teeth_b", "teeth_c", "teeth_d"))
        middle_rpm = rpm * a / b
        return middle_rpm * c / d
    if slug == "layered_echo":
        round_trip_seconds = num(p, "round_trip_seconds")
        first_length = num(p, "first_thickness_metres")
        first_speed, second_speed = num(p, "first_speed_mps"), num(p, "second_speed_mps")
        second_time = round_trip_seconds / 2 - first_length / first_speed
        return second_time * second_speed
    if slug == "duty_cycle_energy":
        on, off = num(p, "on_watts"), num(p, "off_watts")
        on_seconds, off_seconds = num(p, "on_seconds"), num(p, "off_seconds")
        cycles = num(p, "cycles")
        joules = cycles * (on * on_seconds + off * off_seconds)
        return joules / 3600
    if slug == "cubic_drag_power":
        first_force, first_speed, second_speed = num(p, "calibration_force"), num(p, "calibration_speed"), num(p, "requested_speed")
        ratio = second_speed / first_speed
        second_force = first_force * ratio * ratio
        return second_force * second_speed
    raise ValueError(f"Unknown independently audited units template {slug}")


DERIVATIONS = {"reasoning": reasoning, "evidence": evidence, "algebra": algebra, "units": units}
# Each method was written against the stated inputs and information set. The
# novelty notes distinguish declared task structures from underlying math skills.
REVIEW = {
    "adaptive_urn_switch": ("Enumerate the returned first A draw, select the next urn from that color, and marginalize the second-red event.", "The first observed draw controls the next sampling source; previous transfer/hidden-urn models do not use this decision rule."),
    "roundtrip_transfer": ("Enumerate A removal, updated-B removal and its return to A, then draw from each final A composition.", "Close extension of the earlier single transfer. The reverse transfer adds a state update, not an unrelated skill."),
    "expected_matching_pairs": ("Enumerate all four-color sequences under replacement and count six index pairs whose colors match.", "The random variable is the number of matching position pairs; previous expectations counted represented categories."),
    "second_red_on_fourth": ("Enumerate four draws without replacement and retain paths with one red in positions1-3 and red at position4.", "Second-success location differs from previous fixed counts and first-success stopping events."),
    "latent_sample_size_posterior": ("Enumerate all-red likelihoods for size1 and size2 separately, multiply their hidden-size priors, and normalize size2 mass.", "Close latent-model inference transfer. The binary message explicitly hides sample count, avoiding observable-size leakage."),
    "marked_ball_given_any_red": ("Track marked-red, other-red and blue categories in two nonreplacement draws; condition on any red and sum paths containing the mark.", "The requested event is individual inclusion under color conditioning rather than a second color event."),
    "capped_both_colors_expectation": ("Enumerate replacement paths of length3; assign stopping time2 when the first2 differ and3 otherwise, then average.", "A category-collection stopping state replaces first-red stopping. The cap makes the expectation finite."),
    "distinct_individuals_replacement": ("Enumerate three replacement draws over individual identities, count unique labels on each path, then average.", "Close coverage-expectation transfer from distinct colors; labels and replacement change the collision law."),
    "latent_replacement_protocol": ("Enumerate RR likelihoods with and without replacement and normalize the replacement-protocol posterior mass.", "Close latent-urn/procedure posterior transfer with a different depletion assumption."),
    "positions_given_total_red": ("Enumerate ordered nonreplacement samples, condition on exactly2 red overall, then retain RR in the first2 positions.", "Whole-sample count information conditions a positional event; the conditioned variable differs from previous revealed-position tasks."),
    "informative_missing_report": ("Enumerate true state and unobserved positive/negative test result; weight each by its no-report probability and normalize state1.", "A missing report is informative through outcome-dependent missingness, a previously unused observation channel."),
    "shared_fault_mode": ("Enumerate fault and true state; a fault has certain ++ while healthy states use two independent likelihoods; normalize fault mass.", "A common-cause fault is the queried latent state. The positive reports are not unconditionally independent."),
    "joint_state_type": ("Enumerate independent type and true state, multiply the type-specific positive likelihood, and normalize the joint state1/typeA event.", "Close query change on the earlier latent-sensor-type network, explicitly not a new generative independence model."),
    "two_hidden_xor": ("Enumerate independent hidden bits Y,Z, evaluate XOR, apply the asymmetric observation likelihood, and normalize Y1.", "A two-parent XOR dependency replaces the earlier single hidden-state test channel."),
    "majority_decision_accuracy": ("Enumerate true state and all8 conditional test triples; sum the mass where the majority decision equals that state.", "Prior predictive decision accuracy differs from conditioning on a fixed report vector or majority observation."),
    "ordinal_observation": ("Check each3-category likelihood vector normalizes; enumerate state and categories1,2, then normalize state1 mass.", "Close coarsened-observation transfer to binary OR evidence; category likelihoods are supplied directly."),
    "recover_prior": ("Solve the single linear marginal-positive constraint for prevalence, then substitute and verify an interior probability.", "The population prior is inferred rather than supplied as input to a posterior calculation."),
    "recover_sensitivity": ("Solve the rearranged posterior-normalization constraint for sensitivity and substitute back into Bayes' law.", "An observation-channel parameter is unknown rather than the state posterior."),
    "two_item_state_difference": ("Enumerate both independent true-item states; weight A+ and B- likelihoods and normalize the event that states differ.", "Two reports concern different hidden items rather than repeated measurements of one hidden item."),
    "smoothing_initial": ("Enumerate initial/final hidden states, transition and both positive observation likelihoods; normalize paths starting in state1.", "Close query change on the earlier hidden Markov model: initial-state smoothing instead of final-state filtering."),
    "reciprocal_difference_product": ("Recover the product from the reciprocal-difference constraint, reconstruct positive roots, and substitute into both original constraints.", "Close reciprocal-constraint transfer; the requested invariant and reciprocal difference differ from earlier sums."),
    "square_sum_from_sum_product": ("Reconstruct real roots of the sum/product constraints with an exact rational discriminant and sum their squares.", "A symmetric quadratic invariant is queried, not a single unknown in an affine equation."),
    "pair_products_square": ("Recover all three squared variables from pair products, check positivity and each squared pair-product constraint, and report x squared.", "Three multiplicative pair constraints replace prior pairwise additive constraints."),
    "inverse_second_order_recurrence": ("Solve an exact2x2 linear system for both unknown initial terms and substitute into the third/fourth recurrence equations.", "The rejected first-order nested-affine version was replaced by a two-state second-order recurrence before any model calls."),
    "general_two_by_two": ("Use exact Gauss-Jordan elimination on both equations and verify residuals for both unknowns.", "Close transfer from ticket-mixture/two-constraint elimination; arbitrary coefficients do not constitute unrelated mathematics."),
    "infinite_geometric_ratio": ("Solve the convergent-series balance equation for the ratio and verify its open-unit-interval domain and reconstructed sum.", "An infinite limit/convergence assumption replaces the previous finite3-term geometric constraint."),
    "mobius_composition_inverse": ("Compose the rational map's coefficient matrices, solve the resulting linear constraint, and verify both intermediate denominators and the composed value.", "Close extension of one-step rational inversion by function composition."),
    "quadratic_interpolation": ("Solve the3x3 system for quadratic coefficients from p(0),p(1),p(2), then evaluate p(3).", "Curvature and a third constraint replace prior two-point linear interpolation."),
    "sum_cubes_product": ("Use the cubic symmetric relation to recover product, reconstruct both roots, and verify their sum and cube sum.", "A cubic invariant is used to infer a lower-order symmetric invariant."),
    "absolute_roots_positive_sum": ("Enumerate the two candidate roots, substitute into the absolute-value equation, retain only strictly positive roots and sum the set.", "A piecewise solution-set filter is absent from the earlier single affine-solution tasks; variants cover1 versus2 positive roots."),
    "series_parallel_network": ("At one volt compute parallel branch currents, invert their sum, and add the series resistance.", "Close composition of the prior two-resistor parallel law with a new series stage."),
    "gauge_compression": ("Convert gauge to absolute pressure, conserve absolute pressure-volume product, solve final absolute pressure, then remove the atmospheric offset.", "Close extension of the earlier gas-state law, with offset coordinates at both ends."),
    "charge_interval": ("Compute required stored Wh from capacity times charge-fraction change, divide by effective stored watts, and convert hours to minutes.", "An energy-state interval and efficiency determine charging duration rather than simple energy cost."),
    "successive_drain_refill": ("Maintain solute volume; remove each homogeneous concentration times drained volume and restore total volume with zero-solute water after each event.", "Close dilution/mixture transfer with solute removal at both discrete events."),
    "accelerated_motion": ("Compute final velocity, integrate the linear velocity using the endpoint average, and convert resulting metres to kilometres.", "Time-varying speed adds a quadratic displacement contribution absent from constant-speed rate tasks."),
    "lifting_turns": ("Compute useful energy per turn, divide by mass times gravity to obtain height per turn, then solve the continuous turn count.", "A gravitational work and per-turn efficiency model, with governing law and fractional-turn convention explicit."),
    "compound_gears": ("Conserve tooth passage rate across each mesh, pass identical rpm across the shared shaft, and solve the final speed magnitude.", "Two inverse ratios are linked through an explicitly shared intermediate shaft."),
    "layered_echo": ("Halve total round-trip time, subtract known first-layer one-way time, and multiply remaining time by the second speed.", "An unknown layer thickness is recovered from a composite round-trip travel-time measurement."),
    "duty_cycle_energy": ("Accumulate active and idle joules over whole cycles and divide by3600 to obtain Wh.", "Close weighted-energy transfer from earlier energy and alternating-rate tasks; no partial-cycle boundary occurs."),
    "cubic_drag_power": ("Scale calibrated force by the square of the speed ratio and multiply target force by target speed.", "An unknown force-law coefficient is eliminated before computing power; the output scales cubically with speed."),
}


def audit():
    manifest = json.loads(BANK.read_text(encoding="utf-8"))
    tasks = manifest["tasks"]
    groups = defaultdict(list)
    for task in tasks:
        groups[task["group_id"]].append(task)
    if len(tasks) != 80 or len(groups) != 40:
        raise ValueError("Long-horizon bank must have eighty questions in forty groups")
    if Counter(task["family"] for task in tasks) != Counter({family: 20 for family in FAMILIES}):
        raise ValueError("Each of the four families requires twenty questions")
    if Counter(rows[0]["family"] for rows in groups.values()) != Counter({family: 10 for family in FAMILIES}):
        raise ValueError("Each family requires ten distinct groups")
    for rows in groups.values():
        if len(rows) != 2 or len({row["template_id"] for row in rows}) != 1 or len({row["family"] for row in rows}) != 1:
            raise ValueError("Every group requires two variants of one family/template")
        if {row["variant_index"] for row in rows} != {1, 2}:
            raise ValueError("A group must contain prospective variants1 and2")
    if {row["template_id"] for row in tasks} != set(REVIEW):
        raise ValueError("Every template must have its own independent method and novelty review")
    if len({row["id"] for row in tasks}) != 80 or len({row["prompt"] for row in tasks}) != 80:
        raise ValueError("Duplicate fresh question IDs/prompts")
    old_tasks = [task for path in OLD_BANKS for task in json.loads(path.read_text())["tasks"]]
    if {row["id"] for row in tasks} & {row["id"] for row in old_tasks}:
        raise ValueError("Long-horizon task identity reuses a prior task")
    if {row["prompt"] for row in tasks} & {row["prompt"] for row in old_tasks}:
        raise ValueError("Long-horizon question repeats prior inspected text")
    if set(groups) & {row.get("group_id") for row in old_tasks}:
        raise ValueError("Long-horizon group reuses an old group identity")
    old_templates = {(row["family"], row.get("template_id")) for row in old_tasks if row.get("template_id")}
    if old_templates & {(row["family"], row["template_id"]) for row in tasks}:
        raise ValueError("New bank merely reuses a declared prior template identity")
    old_groups = {row.get("group_id") for row in old_tasks if row.get("group_id")}
    inventory = {row["group_id"]: row for row in manifest["source"]["template_inventory"]}
    if set(inventory) != set(groups):
        raise ValueError("Template inventory differs from the question groups")
    reviewed_groups = []
    for group_id, rows in groups.items():
        first = rows[0]
        klass = first["novelty_class"]
        related = first["related_old_group_ids"]
        if klass not in {"close_transfer", "distinct_dependency"}:
            raise ValueError("Unknown prospective novelty class")
        if (klass == "close_transfer") != bool(related) or not set(related) <= old_groups:
            raise ValueError("Close transfers must identify existing reviewed predecessors")
        for row in rows + [inventory[group_id]]:
            if row["novelty_class"] != klass or row["related_old_group_ids"] != related:
                raise ValueError("Inconsistent group-level novelty annotation")
        method, note = REVIEW[first["template_id"]]
        reviewed_groups.append({"group_id": group_id, "family": first["family"],
            "template_id": first["template_id"], "questions": 2, "novelty_class": klass,
            "related_old_group_ids": related, "independent_method": method,
            "independent_novelty_review": note})
    sys.path.insert(0, str(ROOT))
    from calculator import (evaluate_expression, MAX_TEXT_LENGTH, MAX_AST_NODES, MAX_DEPTH,
                            MAX_LITERAL_LENGTH, MAX_LITERAL_ABSOLUTE_VALUE, MAX_FRACTION_BITS)
    outcomes = []
    for task in tasks:
        if task["parameters"] != task["generator_params"]:
            raise ValueError("Semantic input aliases disagree")
        if task["witness_expression"] != task["reference_expression"]:
            raise ValueError("Calculator witness aliases disagree")
        answer = derive(task)
        if answer != Fraction(task["gold_fraction"]):
            raise ValueError(f"Independent reference mismatch: {task['id']}: {answer} != {task['gold_fraction']}")
        if evaluate_expression(task["reference_expression"]) != answer:
            raise ValueError(f"Calculator witness mismatch: {task['id']}")
        if task["probability"] and not 0 < answer < 1:
            raise ValueError("A probability reference must lie strictly between zero and one")
        if answer <= 0:
            raise ValueError("This bank declares strictly positive numeric questions")
        expression = task["reference_expression"]
        if not isinstance(answer, Fraction):
            raise ValueError("Reference derivation must remain exact rational arithmetic")
        nodes = sum(1 for _ in ast.walk(ast.parse(expression, mode="eval")))
        outcomes.append({"id": task["id"], "family": task["family"], "group_id": task["group_id"],
                         "template_id": task["template_id"], "independent_fraction": str(answer),
                         "calculator_witness_equal": True, "prompt_semantics_bound": True,
                         "probability": task["probability"], "witness_characters": len(expression),
                         "witness_ast_nodes": nodes, "method": REVIEW[task["template_id"]][0]})
    export = json.loads((ROOT / "docs/LONG_HORIZON_QUESTIONS.json").read_text(encoding="utf-8"))
    allowed = {"id", "family", "group_id", "template_id", "variant_index", "prompt", "probability",
               "difficulty", "structural_signature", "novelty_class"}
    if export["questions"] != [{key: row[key] for key in row if key in allowed} for row in tasks]:
        raise ValueError("Question-only export omits, changes or leaks a field")
    markdown = (ROOT / "docs/LONG_HORIZON_QUESTIONS.md").read_text(encoding="utf-8")
    if any(row["id"] not in markdown or row["prompt"] not in markdown for row in tasks):
        raise ValueError("Question inspection document differs from the bank")
    paths = [BANK, ROOT / "experiments/long_horizon_study/bank.py", Path(__file__).resolve(),
             ROOT / "tests/test_long_horizon_references.py", ROOT / "calculator.py",
             ROOT / "build_full_benchmark.py", ROOT / "experiments/fresh_structure_study/bank.py",
             ROOT / "docs/LONG_HORIZON_QUESTIONS.md", ROOT / "docs/LONG_HORIZON_QUESTIONS.json", *OLD_BANKS]
    group_counts = Counter(row["novelty_class"] for row in reviewed_groups)
    probability_counts = Counter(str(row["probability"]).lower() for row in tasks)
    family_novelty = {family: dict(Counter(row["novelty_class"] for row in reviewed_groups if row["family"] == family))
                      for family in FAMILIES}
    return {"schema_version": 1, "audit_id": "long-horizon-independent-bank-audit-v1",
            "scope": "pre-inference semantic reference and declared-template review; zero model calls",
            "questions": 80, "structural_groups": 40, "variants_per_group": 2,
            "input_sha256": {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in paths},
            "independent_reference_mismatches": 0, "calculator_witness_mismatches": 0,
            "prior_prompt_duplicates": 0, "reused_prior_group_ids": 0,
            "prompt_semantics_checked": 80, "strictly_positive_references": 80,
            "probability_flags": dict(probability_counts), "expectation_questions": 6,
            "references_computed_from": "Only stated semantic inputs, never stored gold or witness expression; the generator is not imported by the audit.",
            "calculator_limits": {"text_characters": MAX_TEXT_LENGTH, "ast_nodes": MAX_AST_NODES,
                "depth": MAX_DEPTH, "literal_characters": MAX_LITERAL_LENGTH,
                "literal_absolute_value": MAX_LITERAL_ABSOLUTE_VALUE, "fraction_bits": MAX_FRACTION_BITS},
            "witness_max_characters": max(row["witness_characters"] for row in outcomes),
            "witness_max_ast_nodes": max(row["witness_ast_nodes"] for row in outcomes),
            "novelty_group_counts": dict(group_counts),
            "novelty_question_counts": {key: value * 2 for key, value in group_counts.items()},
            "family_novelty_group_counts": family_novelty,
            "novelty_scope": "Manual declared-template comparison against the52 original and40 prior-fresh groups plus inspected baseline/format/multi-agent banks; not proof of unrelated core mathematics, statistical independence, mathematical non-isomorphism or absence from pretraining.",
            "issues_resolved_before_inference": [
                "Replaced a first-order affine recurrence that only renamed old nested-affine inversion with a second-order recurrence constraining two unknown initial terms.",
                "Specified a binary all-red message with hidden sample count, so latent sample size is not accidentally observed.",
                "Replaced chained fractional-likelihood notation with explicit state-conditioned probabilities in three evidence groups.",
                "Made uniform sampling explicit in the three urn prompts that previously relied on convention."],
            "reviewed_groups": reviewed_groups, "per_question": outcomes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    result = audit()
    data = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise ValueError("Independent bank audit differs from deterministic recomputation")
        print("PASS: all80 long-horizon references independently re-derived; audit JSON matches")
    else:
        OUTPUT.write_bytes(data)
        print(f"Saved {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
