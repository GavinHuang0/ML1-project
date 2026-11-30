"""Prospective 96-group bank for the fixed eight-round C/S/I confirmation.

This file makes no model calls.  Two fixed numerical variants share each group.
New means newly authored questions and declared dependency/query templates,
not mathematical non-isomorphism, new primitives, or absence from pretraining.
"""

import argparse
import ast
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
import sys

from calculator import evaluate_expression
from experiments.fresh_structure_study.bank import E

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "config/three_arm_questions.json"
QUESTION_PATH = ROOT / "docs/THREE_ARM_QUESTIONS.json"
QUESTION_DOC = ROOT / "docs/THREE_ARM_QUESTIONS.md"
VERSION = "three-arm-question-bank-v1"
FAMILIES = ("reasoning", "evidence", "algebra", "units")
PRIOR_PATHS = tuple(ROOT / "config" / name for name in (
    "full_benchmark.json", "fresh_structure_questions.json", "long_horizon_questions.json",
    "baseline.json", "format_followup_tasks.json", "multi_agent_pilot.json"))


def clean(value):
    if isinstance(value, F): return str(value)
    if isinstance(value, dict): return {key: clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)): return [clean(item) for item in value]
    return value


def row(slug, signature, prompt, parameters, answer, probability=False,
        related=(), rationale=None):
    return {"template_id": slug, "structural_signature": signature,
            "prompt": prompt, "parameters": clean(parameters), "answer": answer,
            "probability": probability, "related_old_group_ids": list(related),
            "novelty_class": "close_transfer" if related else "distinct_dependency",
            "novelty_rationale": rationale or (
                ("Close transfer to the named prior groups. " if related else "New declared dependency/query shape. ")
                +f"The declared shape is: {signature}. Shared identities and dependencies remain related; no mathematical independence is claimed."),
            "difficulty": "hard" if len(answer.expression) > 170 else "moderate"}


def reasoning(variant):
    k = variant - 1
    r, b = 3 + k, 5 + 2*k
    n = r+b
    p, q = E(r)/n, E(b)/n
    base = {"red": r, "blue": b}
    opening = f"An urn has {r} red and {b} blue individually distinct balls. "
    out = []
    def add(slug, signature, text, params, answer, prob=False, related=()):
        out.append(row(slug, signature, text, params, answer, prob, related))
    add("replacement_count_variance", "Variance of a replacement red count",
        opening+"Draw uniformly four times with replacement, mixing each time. Let X count red draws. What is Var(X)=E[(X-E[X])*(X-E[X])]?", base,
        4*p*q, related=("fresh-v1-reasoning-replacement_count",))
    add("depletion_indicator_covariance", "Signed covariance of two depleted indicators",
        opening+"Draw twice uniformly without replacement. Let I and J be 1 when the first and second draw, respectively, is red, otherwise 0. What is Cov(I,J)=E[I*J]-E[I]*E[J]? The answer may be negative.", base,
        p*E(r-1)/(n-1)-p*p, related=("full-v1-reasoning-two_red",))
    add("conditioned_sample_mean", "Mean color count given an observed prefix",
        opening+"Draw four uniformly without replacement. Given the first draw is red, what is the expected total number of red balls in all four draws?", base,
        1+3*E(r-1)/(n-1), related=("full-v1-reasoning-two_red_given_first",))
    add("first_red_mean_rank", "Mean first-red rank in a full random ordering",
        opening+"Arrange all balls in a uniformly random order. Counting positions from 1, what is the expected position of the first red ball?", base,
        E(n+1)/(r+1), related=("fresh-v1-reasoning-capped_first_red_expectation",))
    add("uncapped_both_colors_mean", "Mean replacement time to collect both colors",
        opening+"Draw uniformly with replacement and mixing until both colors have appeared, with no cap on the draw count. What is the expected total number of draws?", base,
        1+p/q+q/p, related=("long-v1-reasoning-capped_both_colors_expectation",))
    bb = 4+2*k; nn = bb+2
    add("two_red_spacing", "Exact spacing of two red positions",
        f"An urn has exactly 2 red and {bb} blue balls. Arrange all {nn} balls uniformly at random. What is the probability exactly one ball lies between the two red balls?", {"red":2,"blue":bb},
        2*E(nn-2)/(E(nn)*(nn-1)), True)
    add("adjacent_red_pairs_mean", "Mean number of adjacent red-red position pairs",
        opening+"Arrange all balls uniformly at random. Count adjacent position pairs in which both balls are red; overlapping pairs count separately. What is the expected count?", base,
        E(r)*(r-1)/n, related=("long-v1-reasoning-expected_matching_pairs",))
    add("one_length_two_red_run", "A maximal red run of length two in three trials",
        opening+"Draw three times uniformly with replacement and mixing. What is the probability the color string contains a maximal run of exactly two reds (RRB or BRR, with RRR excluded)?", base,
        2*p*p*q, True, ("fresh-v1-reasoning-replacement_count",))
    add("four_without_adjacent_red", "Avoid adjacent successes in four replacement trials",
        opening+"Draw four times uniformly with replacement and mixing. What is the probability no two red draws occupy consecutive positions?", base,
        q*q*q*q+4*p*q*q*q+3*p*p*q*q, True)
    add("red_run_count_mean", "Mean number of red runs in a replacement sequence",
        opening+"Draw four times uniformly with replacement and mixing. A red run starts at a red first draw or at a red draw immediately after a blue draw. What is the expected number of red runs?", base,
        p+3*p*q)
    add("two_disjoint_mixed_pairs", "Two disjoint sample pairs must each be mixed",
        opening+"Draw four uniformly without replacement. Form pairs from positions (1,2) and (3,4). What is the probability both pairs contain one red and one blue?", base,
        4*E(r)*(r-1)*b*(b-1)/(E(n)*(n-1)*(n-2)*(n-3)), True,
        ("full-v1-reasoning-ordered_red_blue",))
    add("marked_blue_conditioned_mean", "Mean red count after conditioning on labeled inclusion",
        opening+"Exactly one blue ball is marked. Choose a uniformly random three-ball subset. Given that it contains the marked ball, what is the expected number of red balls in the subset?", base,
        2*E(r)/(n-1), related=("long-v1-reasoning-marked_ball_given_any_red",))
    ra,ba = 4+k,2+k; m=ra+ba; z=E(ra)/m
    # Simultaneous exchange leaves correlated compositions; integrate four cases.
    swap = (p*z*(E(r)/n)*(E(ra)/m) + p*(1-z)*(E(r-1)/n)*(E(ra+1)/m)
            +(1-p)*z*(E(r+1)/n)*(E(ra-1)/m)+(1-p)*(1-z)*(E(r)/n)*(E(ra)/m))
    add("simultaneous_swap_joint", "Joint observation after a simultaneous urn exchange",
        opening+f"A second urn has {ra} red and {ba} blue. Independently choose one uniformly random ball from each urn, exchange those two balls simultaneously, then mix. Draw one uniformly from each resulting urn, independently conditional on their compositions. What is the probability both final draws are red?", {**base,"red_b":ra,"blue_b":ba},
        swap, True, ("long-v1-reasoning-roundtrip_transfer",))
    after_r=(E(r)-p+z)/n
    add("swap_origin_posterior", "Infer a donor color from a post-exchange observation",
        opening+f"A second urn has {ra} red and {ba} blue. Independently select one ball from each urn uniformly, exchange them simultaneously, and mix. A fresh uniform draw from the first urn is red. What is the posterior probability the ball originally selected from the first urn for exchange was red?", {**base,"red_b":ra,"blue_b":ba},
        p*((E(r-1)+z)/n)/after_r, True, ("fresh-v1-reasoning-random_transfer",))
    add("common_red_labels_mean", "Expected red-label overlap of independent subsets",
        opening+"Choose a uniformly random two-ball subset, restore the full urn, then independently choose another uniformly random two-ball subset. What is the expected number of individual red labels belonging to both subsets?", base,
        E(r)*(E(2)/n)*(E(2)/n), related=("long-v1-reasoning-distinct_individuals_replacement",))
    add("identity_given_color_collision", "Label collision conditional on color collision",
        opening+"Draw twice uniformly with replacement and mixing. Given that the colors match, what is the probability both draws selected the same individual ball?", base,
        E(n)/(E(r)*r+E(b)*b), True, ("full-v1-reasoning-same_color",))
    add("capped_red_reward", "Expected accumulated red reward before first blue",
        opening+"Draw uniformly with replacement and mixing until the first blue or until three draws have been made. Earn one point per red draw and zero for blue. What is the expected total score?", base,
        p+p*p+p*p*p, related=("fresh-v1-reasoning-capped_first_red_expectation",))
    u=F(2+k,5)
    lred=E(r+1)*r/(E(n+1)*n); lblue=E(r)*(r-1)/(E(n+1)*n)
    add("inserted_color_posterior", "Infer a hidden inserted ball from depleted observations",
        opening+f"Independently insert one extra ball: red with probability {u}, otherwise blue. Mix and draw two uniformly without replacement; both are red. What is the posterior probability the inserted ball was red?", {**base,"insert_red_prior":u},
        E(u)*lred/(E(u)*lred+(1-E(u))*lblue), True,
        ("fresh-v1-reasoning-hidden_urn_posterior",))
    w=2+k; wp=E(w*r)/(w*r+b);wq=1-wp
    add("weighted_replacement_majority", "Weighted per-ball replacement majority",
        opening+f"On each draw every red ball has selection weight {w} and every blue ball weight 1; select proportionally to individual weight. Draw three times with replacement and mixing. What is the probability more draws are red than blue?", {**base,"red_weight":w},
        wp*wp*wp+3*wp*wp*wq, True,
        ("fresh-v1-reasoning-weighted_without_replacement",))
    add("size_biased_urn_origin", "Infer origin after a size-biased urn choice",
        opening+f"Urn B has {ra} red and {ba} blue. Choose urn A with probability {n}/{n+m}, otherwise B, then draw one uniform ball from the chosen urn. Given it is red, what is the probability urn A was chosen?", {**base,"red_b":ra,"blue_b":ba},
        (E(n)/(n+m))*p/((E(n)/(n+m))*p+(E(m)/(n+m))*z), True,
        ("fresh-v1-reasoning-hidden_urn_posterior",))
    h=2+k
    add("reinforced_fraction_variance", "Variance of a random reinforced urn composition",
        opening+f"Draw one uniform ball, return it, and add {h} extra balls of the same color. Let Z be the red fraction of the resulting urn, before any further draw. What is Var(Z)?", {**base,"reinforcement":h},
        E(h)*h*p*q/(E(n+h)*(n+h)), related=("fresh-v1-reasoning-same_reinforcement",))
    h2=3*E(r)*(r-1)*b/(E(n)*(n-1)*(n-2)); h3=E(r)*(r-1)*(r-2)/(E(n)*(n-1)*(n-2))
    add("prefix_given_sample_majority", "Position posterior given a depleted sample majority",
        opening+"Draw three uniformly without replacement. Given that at least two drawn balls are red, what is the probability the first drawn ball is red?", base,
        (2*h2+3*h3)/(3*(h2+h3)), True,
        ("full-v1-reasoning-majority_red",))
    add("green_before_any_red", "Competing first-arrival ranks with irrelevant blue balls",
        opening+"Add exactly one green ball, mix, and inspect a uniformly random ordering of the entire urn. What is the probability the green ball appears before every red ball? Blue positions are unrestricted.", base,
        E(1)/(r+1), True)
    g=2+k; nn=n+g
    add("replacement_three_color_cover", "Three-category coverage under replacement",
        opening+f"Add {g} green balls. Draw four uniformly with replacement and mixing. What is the probability all three colors appear at least once?", {**base,"green":g},
        12*E(r)*b*g*nn/(E(nn)*nn*nn*nn), True,
        ("fresh-v1-reasoning-expected_distinct_colors", "full-v1-reasoning-one_of_each"))
    return out


def evidence(variant):
    k=variant-1
    a,s,f=F(3+k,10),F(8+k,10),F(1+k,10)
    S,T,P=E(s),E(f),E(a)
    base={"prior":a,"sensitivity":s,"false_positive":f}
    opening=f"A hidden binary state Y has P(Y=1)={a}. A test has P(+|Y=1)={s} and P(+|Y=0)={f}. "
    out=[]
    def add(slug,signature,text,params,answer,prob=True,related=()):
        out.append(row(slug,signature,text,params,answer,prob,related))
    def bayes(l1,l0): return P*l1/(P*l1+(1-P)*l0)
    add("exactly_two_of_three_posterior", "Posterior from an anonymous two-of-three count",
        opening+"Three tests are independent given Y. Only the message 'exactly two positive' is received; identities are hidden. What is P(Y=1|message)?",base,
        bayes(3*S*S*(1-S),3*T*T*(1-T)),related=("fresh-v1-evidence-exactly_one_positive",))
    add("unanimous_hidden_sign", "Posterior after unanimity with its sign hidden",
        opening+"Three tests are independent given Y. You learn only that all three signs agree, without learning whether positive or negative. What is P(Y=1|agreement)?",base,
        bayes(S*S*S+(1-S)*(1-S)*(1-S),T*T*T+(1-T)*(1-T)*(1-T)))
    add("positive_sensor_correct_given_conflict", "Correctness of a sign under anonymous conflict",
        opening+"Two tests are independent given Y. You learn exactly one was positive, without its identity. What is the probability that the positive report, whichever it was, equals the true state?",base,
        bayes(2*S*(1-S),2*T*(1-T)),related=("fresh-v1-evidence-exactly_one_positive",))
    c=F(1+k,10);C=E(c)
    l1=3*S*S*(1-S)+S*S*S;l0=3*T*T*(1-T)+T*T*T
    add("flipped_majority_channel", "Posterior from a corrupted majority aggregate",
        opening+f"Three conditionally independent tests vote; majority positive is encoded as 1. Independently flip that one majority bit with probability {c}. The received bit is 1. What is P(Y=1|received bit)?",{**base,"flip":c},
        bayes((1-C)*E(l1.value)+C*(1-E(l1.value)),(1-C)*E(l0.value)+C*(1-E(l0.value))),related=("fresh-v1-evidence-noisy_channel","long-v1-evidence-majority_decision_accuracy"))
    q=F(2+k,10);Q=E(q)
    healthy=P*S*(1-S)+(1-P)*T*(1-T)
    flipped=P*(1-S)*S+(1-P)*(1-T)*T
    add("shared_polarity_fault_posterior", "Shared sign-flip fault under a discordant observation",
        opening+f"Generate two independent reports given Y, then with independent probability {q} a shared fault flips BOTH signs. Reports are observed as first +, second -. What is the posterior probability that shared fault occurred?",{**base,"fault":q},
        Q*flipped/(Q*flipped+(1-Q)*healthy),related=("long-v1-evidence-shared_fault_mode",))
    target=F(7+k,10)
    add("required_likelihood_ratio", "Likelihood ratio from prior and target posterior odds",
        f"A hidden state has prior P(Y=1)={a}. An observation E has nonzero likelihood under both states and yields P(Y=1|E)={target}. What is P(E|Y=1)/P(E|Y=0)?",{"prior":a,"posterior":target},
        E(target)*(1-P)/(P*(1-E(target))),False,("long-v1-evidence-recover_sensitivity",))
    rate=a*s+(1-a)*f
    add("recover_false_positive", "Recover the other observation likelihood from prevalence",
        f"A hidden binary state has prior P(Y=1)={a}. A test has P(+|Y=1)={s}, unknown P(+|Y=0), and overall positive probability {rate}. Find P(+|Y=0).",{"prior":a,"sensitivity":s,"positive_rate":rate},
        (E(rate)-P*S)/(1-P),True,("long-v1-evidence-recover_prior","long-v1-evidence-recover_sensitivity"))
    add("negative_predictive_after_positive", "Predict a future negative after a positive",
        opening+"Two tests are independent given Y. The first is positive. What is the probability the second is negative?",base,
        (P*S*(1-S)+(1-P)*T*(1-T))/(P*S+(1-P)*T),related=("fresh-v1-evidence-posterior_predictive",))
    t=P*S+(1-P)*T; joint1=P*(1-(1-S)*(1-t)); union=1-(1-t)*(1-t)
    add("two_item_count_given_any_positive", "Mean true-state count after a pooled report event",
        opening+"Two independent items each have this prior and one such test. Tests are independent given the two states. You learn at least one test was positive but not which. What is the expected number of items whose true state is 1?",base,
        2*joint1/union,False,("long-v1-evidence-two_item_state_difference",))
    same1=S*S+(1-S)*(1-S);cross=S*T+(1-S)*(1-T);same0=T*T+(1-T)*(1-T)
    add("two_items_both_true_given_agreement", "Joint item posterior under sign agreement",
        opening+"Two independent items each have this prior and one such test. Tests are independent given the two states. You learn the two test signs agree, without their sign. What is the probability both true states are 1?",base,
        P*P*same1/(P*P*same1+2*P*(1-P)*cross+(1-P)*(1-P)*same0),related=("long-v1-evidence-two_item_state_difference",))
    masses=[F(3-k,10),F(2+k,10),F(1+k,10),F(4-k,10)]
    a00,a01,a10,a11=map(E,masses)
    add("correlated_hidden_parity", "Parity observation with an explicitly correlated hidden pair",
        f"Hidden binary Y,Z have joint probabilities P(0,0)={masses[0]}, P(0,1)={masses[1]}, P(1,0)={masses[2]}, P(1,1)={masses[3]}. A report is positive with probability {s} if Y and Z differ and {f} if equal. Given a positive report, what is P(Y=1)?",{"joint":masses,"sensitivity":s,"false_positive":f},
        (a10*S+a11*T)/((a01+a10)*S+(a00+a11)*T),related=("long-v1-evidence-two_hidden_xor",))
    priors=[F(2+k,10),F(3,10),F(5-k,10)];likes=[F(1+k,10),F(4,10),F(7+k,10)]
    add("three_state_posterior_odds", "Posterior odds between two states of a ternary system",
        f"H is 0,1,2 with prior probabilities {priors[0]}, {priors[1]}, {priors[2]}. A positive report has likelihoods {likes[0]}, {likes[1]}, {likes[2]} in those states. Given positive, what is P(H=2|+)/P(H=0|+)?",{"priors":priors,"likelihoods":likes},
        E(priors[2])*likes[2]/(E(priors[0])*likes[0]),False,("fresh-v1-evidence-three_state",))
    add("two_report_bayes_factor", "Bayes factor of discordant asymmetric reports",
        opening+"Two tests are independent given Y; the first is positive and second negative. What is the likelihood ratio P(+,-|Y=1)/P(+,-|Y=0)?",base,
        S*(1-S)/(T*(1-T)),False,("fresh-v1-evidence-asymmetric_positive",))
    d=F(2+k,10);D=E(d)
    add("copied_report_and_direct_test", "Noisy child of one report plus a direct independent report",
        opening+f"Generate A and B independently given Y. A's sign is hidden; an independent channel flips A with probability {d} to produce C. Observe C+ and B-. What is P(Y=1|C+,B-)?",{**base,"flip":d},
        bayes(((1-D)*S+D*(1-S))*(1-S),((1-D)*T+D*(1-T))*(1-T)),related=("fresh-v1-evidence-noisy_channel",))
    w=F(2+k,5);s2,f2=F(6+k,10),F(3,10);W=E(w);U,V=E(s2),E(f2)
    lA=P*S+(1-P)*T;lB=P*U+(1-P)*V
    add("shared_type_predictive", "Future report prediction with one shared latent sensor type",
        opening+f"Independently select type A with probability {w}, otherwise type B. A uses the stated likelihoods; B uses P(+|Y=1)={s2}, P(+|Y=0)={f2}. Two tests share that type and are independent given Y and type. The first is positive. What is the probability the second is positive?",{**base,"type_prior":w,"sensitivity_b":s2,"false_positive_b":f2},
        (W*(P*S*S+(1-P)*T*T)+(1-W)*(P*U*U+(1-P)*V*V))/(W*lA+(1-W)*lB),related=("fresh-v1-evidence-latent_sensor_type","fresh-v1-evidence-posterior_predictive"))
    da=P*S*(1-S)+(1-P)*T*(1-T);db=P*U*(1-U)+(1-P)*V*(1-V)
    add("type_given_discordant_pair", "Infer a common sensor type from an ordered conflict",
        opening+f"Independently select type A with probability {w}, otherwise B. Type A uses the stated likelihoods; B has likelihoods {s2} under Y=1 and {f2} under Y=0. Both tests share this type and are independent given Y,type. Observe first + and second -. What is P(type A|reports)?",{**base,"type_prior":w,"sensitivity_b":s2,"false_positive_b":f2},
        W*da/(W*da+(1-W)*db),related=("long-v1-evidence-joint_state_type",))
    low,high=F(2+k,10),F(6+k,10);L,H=E(low),E(high)
    lh=H*S+(1-H)*T;ll=L*S+(1-L)*T
    add("risk_stratum_posterior", "Infer latent risk stratum after a positive test",
        f"An item belongs to high-risk stratum with probability {w}, otherwise low. P(Y=1|high)={high} and P(Y=1|low)={low}. A test has positive likelihood {s} under Y=1 and {f} under Y=0, independent of stratum given Y. Given positive, what is P(high stratum|+)?",{"type_prior":w,"high":high,"low":low,"sensitivity":s,"false_positive":f},
        W*lh/(W*lh+(1-W)*ll),related=("fresh-v1-evidence-stratified_population",))
    c1,c0=F(7+k,10),F(3+k,10)
    add("state_dependent_selection", "Posterior after state-dependent selection and testing",
        opening+f"An item is selected with probability {c1} if Y=1 and {c0} if Y=0. Selection and test sign are independent given Y. This item was selected and tested positive. What is P(Y=1|selected,+)?",{**base,"select_y1":c1,"select_y0":c0},
        bayes(E(c1)*S,E(c0)*T),related=("long-v1-evidence-informative_missing_report",))
    fp_cost,fn_cost=3+k,8+k;post=bayes(S,T)
    add("conditional_decision_loss", "Conditional expected loss of an affirmative decision",
        opening+f"A positive test is observed. Predicting state 1 incurs loss {fp_cost} if Y=0 and zero if Y=1; predicting 0 incurs loss {fn_cost} if Y=1. What is the conditional expected loss specifically of predicting 1?",{**base,"false_positive_cost":fp_cost,"false_negative_cost":fn_cost},
        fp_cost*(1-post),False)
    red,blue=3+k,5+k;n=red+blue
    add("finite_lot_sensor_truth", "Finite-lot state inference from two positive tests",
        f"A lot contains {red} state-1 and {blue} state-0 items. Select two uniformly without replacement. Each selected item is independently tested, with positive likelihood {s} if state 1 and {f} if state 0. Both tests are positive. What is the probability both selected true states are 1?",{"red":red,"blue":blue,"sensitivity":s,"false_positive":f},
        (E(red)*(red-1)*S*S)/(E(red)*(red-1)*S*S+2*E(red)*blue*S*T+E(blue)*(blue-1)*T*T),related=("long-v1-evidence-two_item_state_difference",))
    any1=1-(1-P)*(1-P)
    add("pooled_noisy_or_both_true", "Joint hidden-state posterior after a noisy pooled OR",
        opening+"Two independent items each have this prior. One pooled sensor is positive with the stated sensitivity if at least one true state is 1, otherwise with the stated false-positive probability. Given pooled positive, what is the probability both states are 1?",base,
        P*P*S/(any1*S+(1-any1)*T))
    alpha,beta=F(2+k,10),F(3+k,10);final=a*(1-beta)+(1-a)*alpha
    add("recover_markov_activation", "Infer one hidden transition rate from a marginal state rate",
        f"A binary state starts with P(Y1=1)={a}. Its transition has P(Y2=0|Y1=1)={beta} and unknown P(Y2=1|Y1=0). The marginal P(Y2=1) is {final}. Find the unknown transition probability.",{"prior":a,"beta":beta,"final":final},
        (E(final)-P*(1-E(beta)))/(1-P),True,("fresh-v1-evidence-markov_state",))
    A,B=E(alpha),E(beta);pred=P*(1-B)+(1-P)*A
    add("posterior_transition_event", "Posterior of a hidden state change given a later test",
        opening+f"The state transitions to Y2 with P(Y2=1|Y=0)={alpha} and P(Y2=0|Y=1)={beta}. The stated sensor tests Y2 and reports positive. What is P(Y2 differs from Y|positive)?",{**base,"alpha":alpha,"beta":beta},
        (P*B*T+(1-P)*A*S)/(pred*S+(1-pred)*T),related=("fresh-v1-evidence-markov_state",))
    same=P*S*(1-B)*S+(1-P)*T*(1-A)*T
    change=P*S*B*T+(1-P)*T*A*S
    add("two_time_state_equality", "Endpoint equality posterior under two temporal readings",
        opening+f"Test the initial Y, then transition to Y2 with P(Y2=1|Y=0)={alpha} and P(Y2=0|Y=1)={beta}, and test Y2 with the same likelihoods. Sensor noise is independent across times given states. Both tests are positive. What is P(Y2=Y|both positive)?",{**base,"alpha":alpha,"beta":beta},
        same/(same+change),related=("long-v1-evidence-smoothing_initial",))
    return out


def algebra(variant):
    k=variant-1;x,y=3+k,7+2*k;s=x+y;prod=x*y
    out=[]
    def add(slug,signature,text,params,answer,related=()):
        out.append(row(slug,signature,text,params,answer,False,related))
    add("cubic_mixed_invariant","Mixed cubic invariant from elementary symmetric constraints",
        f"Real x,y satisfy x+y={s} and x*y={prod}. Find x*x*y+x*y*y.",{"sum":s,"product":prod},E(prod)*s,
        ("long-v1-algebra-sum_cubes_product",))
    m,n,target=5+2*k,7+4*k,23+30*k
    residue_m,residue_n=target%m,target%n;inverse=pow(m,-1,n)
    quotient=((residue_n-residue_m)*inverse)//n
    add("bounded_congruence_solution","Recover a bounded integer from two coprime modular constraints",
        f"Find the unique integer x with 0<=x<{m*n} such that dividing x by {m} leaves remainder {residue_m}, and dividing x by {n} leaves remainder {residue_n}.",
        {"modulus_m":m,"modulus_n":n,"residue_m":residue_m,"residue_n":residue_n},
        E(residue_m)+E(m)*((E(residue_n)-residue_m)*inverse-E(n)*quotient))
    low,high,a,b=3+k,13+2*k,2+k,1+k
    square_sum=E(high)*(high+1)*(2*high+1)/6-E(low-1)*low*(2*low-1)/6
    linear_sum=E(high-low+1)*(low+high)/2
    add("arithmetic_square_sum","Sum squared terms of a finite arithmetic progression",
        f"Find the sum of ({a}*j+{b})*({a}*j+{b}) over every integer j from {low} through {high}, inclusive.",
        {"low":low,"high":high,"a":a,"b":b},E(a)*a*square_sum+2*E(a)*b*linear_sum+E(b)*b*(high-low+1))
    length,constant,coefficient=3+k,2+k,4+k
    integral=F(coefficient*length**3,3)+constant*length
    add("quadratic_integral_endpoint","Infer a quadratic endpoint from its integral and intercept",
        f"For real t define p(t)=a*t*t+{constant}, with unknown a. Its definite integral from 0 to {length} is {integral}. You may use that the integral of a*t*t+b from 0 to L is a*L*L*L/3+b*L. Find p({length}).",
        {"length":length,"constant":constant,"integral":integral},3*(E(integral)-E(constant)*length)/length+constant)
    xx,yy,zz=2+k,4+k,5+k;rhs=[2*xx+yy,3*yy+zz,xx+2*zz]
    add("cyclic_weighted_three_system","Weighted cyclic three-variable system",
        f"Real x,y,z satisfy 2*x+y={rhs[0]}, 3*y+z={rhs[1]}, x+2*z={rhs[2]}. Find z.",{"rhs":rhs},(-3*E(rhs[0])+E(rhs[1])+6*E(rhs[2]))/13,
        ("fresh-v1-algebra-three_pairwise_sums",))
    aa,rr,tt=2+k,1+k,7+k
    add("quadratic_vertex_value","Extremal value of a factored quadratic",
        f"For real t define q(t)={aa}*(t-{rr})*(t-{tt}). What is the minimum value of q(t)?",{"a":aa,"root1":rr,"root2":tt},-1*E(aa)*(E(tt)-rr)*(E(tt)-rr)/4)
    a=2+k;u,v=1+k,5+k;value=9+k
    add("quadratic_equal_values_constant","Recover a quadratic constant from equal noncentral values",
        f"A quadratic q(t)={a}*t*t+b*t+c has q({u})=q({v})={value}. Find c.",{"a":a,"u":u,"v":v,"value":value},E(value)+E(a)*u*v,
        ("long-v1-algebra-quadratic_interpolation",))
    vals=[2+k,7+2*k,18+5*k,41+10*k]
    add("cubic_forward_extrapolation","Four-constraint cubic extrapolation",
        f"A polynomial p of degree at most three has p(0)={vals[0]}, p(1)={vals[1]}, p(2)={vals[2]}, p(3)={vals[3]}. Find p(4).",{"values":vals},4*E(vals[3])-6*E(vals[2])+4*E(vals[1])-vals[0],
        ("long-v1-algebra-quadratic_interpolation",))
    a,b,c,d,t=2+k,3+k,-4-k,7+k,3+k
    add("linear_divisor_remainder","Polynomial remainder from a linear divisor",
        f"Divide p(t)={a}*t*t*t+{b}*t*t+({c})*t+{d} by t-{t}. What is the constant remainder?",{"a":a,"b":b,"c":c,"d":d,"t":t},((E(a)*t+b)*t+c)*t+d)
    a,b=2+k,3+k
    add("quadratic_divisor_linear_coefficient","Linear coefficient in a quadratic polynomial remainder",
        f"Divide t*t*t by t*t-{a}*t-{b}. The remainder is A*t+B. Find A.",{"a":a,"b":b},E(a)*a+b)
    a,b,u,v=2+k,5+k,7+2*k,11+3*k
    add("partial_fraction_coefficient","Coefficient in a rational identity",
        f"For every real t outside the poles, A/(t+{a})+B/(t+{b})=({u}*t+{v})/((t+{a})*(t+{b})). Find A.",{"a":a,"b":b,"u":u,"v":v},(E(v)-E(a)*u)/(b-a))
    ratio=F(1,2+k)
    add("weighted_geometric_four_terms","Index-weighted finite geometric sum",
        f"Let r={ratio}. Find r+2*r*r+3*r*r*r+4*r*r*r*r.",{"ratio":ratio},E(ratio)+2*E(ratio)*ratio+3*E(ratio)*ratio*ratio+4*E(ratio)*ratio*ratio*ratio,
        ("fresh-v1-algebra-geometric_three_sum",))
    lo,hi=3+k,12+2*k
    add("telescoping_reciprocal_sum","Telescoping a consecutive reciprocal-product series",
        f"Find the sum of 1/(j*(j+1)) over every integer j from {lo} through {hi}, inclusive.",{"low":lo,"high":hi},E(1)/lo-E(1)/(hi+1))
    threshold,low,high,total=100+20*k,F(1,5),F(2,5),60+12*k
    add("piecewise_charge_inverse","Invert a continuous two-band piecewise charge",
        f"For x>=0 a charge equals {low}*x if x<={threshold}; otherwise it equals {low}*{threshold}+{high}*(x-{threshold}). The charge is {total}. Find x.",{"threshold":threshold,"low_rate":low,"high_rate":high,"total":total},E(threshold)+(E(total)-E(low)*threshold)/high)
    center,inner,outer=4+k,3+k,2
    candidates=[center+inner+outer,center+inner-outer,center-inner+outer,center-inner-outer]
    positive=[v for v in set(candidates) if v>0]
    add("nested_absolute_positive_sum","Positive-root sum with two nested absolute values",
        f"Find the sum of all distinct strictly positive real solutions of ||x-{center}|-{inner}|={outer}.",{"center":center,"inner":inner,"outer":outer},sum((E(v) for v in positive),E(0)),
        ("long-v1-algebra-absolute_roots_positive_sum",))
    a,b=F(2+k,5),3+k
    add("affine_fixed_point","Fixed point of an affine iteration",
        f"Define f(t)={a}*t+{b}. Find the real fixed point x satisfying f(x)=x.",{"a":a,"b":b},E(b)/(1-E(a)),
        ("full-v1-algebra-affine",))
    a,b,c,d=2+k,3+k,4+k,7+k
    add("affine_composition_commutator","Input-independent difference of two affine compositions",
        f"Let f(t)={a}*t+{b} and g(t)={c}*t+{d}. The difference f(g(t))-g(f(t)) is constant. Find that constant.",{"a":a,"b":b,"c":c,"d":d},E(a)*d+b-E(c)*b-d,
        ("full-v1-algebra-nested_affine",))
    a,b,c,d=3+k,2,1,5+k
    add("inverse_matrix_offdiagonal","Off-diagonal entry of an inverse matrix",
        f"Let M be the 2 by 2 matrix with rows ({a},{b}) and ({c},{d}). Find the entry in row 1 column 2 of its inverse, defined by M*M_inverse=identity.",{"a":a,"b":b,"c":c,"d":d},-1*E(b)/(E(a)*d-E(b)*c),
        ("long-v1-algebra-general_two_by_two",))
    a,t=3+k,11+3*k
    add("canceled_pole_domain","Solve a rational equation while excluding a canceled pole",
        f"Find the real solution x of (x*x-{a*a})/(x-{a})={t}, with x!={a}.",{"a":a,"target":t},E(t)-a,
        ("fresh-v1-algebra-mobius_inverse",))
    u,v=8+8*k,32+32*k
    add("exponent_difference_value","Exponential invariant from two same-base values",
        f"For one fixed base a>0 with a!=1, real x,y satisfy a raised to x equals {u} and a raised to y equals {v}. Find a raised to (y-x).",{"u":u,"v":v},E(v)/u)
    a,b,c,d,delta=2+k,7+k,1,3+k,F(1,4+k)
    add("rational_asymptote_offset","Invert a linear fractional map at a known asymptote offset",
        f"For x!={-d}, ({a}*x+{b})/(x+{d})={a}+{delta}. Find x.",{"a":a,"b":b,"d":d,"delta":delta},(E(b)-E(a)*d)/delta-d,
        ("fresh-v1-algebra-mobius_inverse",))
    n,m,old,new=12+2*k,3+k,7+k,6+k;removed=n*old-(n-m)*new
    add("mean_after_removal_inverse","Infer removed-group mean from two aggregate means",
        f"A set of {n} values has mean {old}. Remove {m} values; the remaining values have mean {new}. What was the mean of the removed values?",{"n":n,"removed_count":m,"old_mean":old,"new_mean":new},(E(n)*old-E(n-m)*new)/m)
    singles=[18+k,17+2*k,15+k];pairs=[7+k,6+k,5+k];union=sum(singles)-sum(pairs)+3+k
    add("triple_intersection_inverse","Recover a triple overlap by inclusion-exclusion",
        f"Finite sets A,B,C have sizes {singles[0]},{singles[1]},{singles[2]}; pairwise intersection sizes |A∩B|={pairs[0]}, |A∩C|={pairs[1]}, |B∩C|={pairs[2]}; and union size {union}. Find |A∩B∩C|.",{"singles":singles,"pairs":pairs,"union":union},E(union)-sum(singles)+sum(pairs))
    mat=[[2+k,3,1],[1,4+k,2],[3,1,5+k]]
    a,b,c=mat[0];d,e,f=mat[1];g,h,i=mat[2]
    add("three_by_three_determinant","Signed volume invariant of a dense three-by-three matrix",
        f"Find the determinant of the 3 by 3 matrix with rows {tuple(mat[0])}, {tuple(mat[1])}, {tuple(mat[2])}.",{"matrix":mat},E(a)*(E(e)*i-E(f)*h)-E(b)*(E(d)*i-E(f)*g)+E(c)*(E(d)*h-E(e)*g))
    return out


def units(variant):
    k=variant-1;out=[]
    def add(slug,signature,text,params,answer,related=()):
        out.append(row(slug,signature,text,params,answer,False,related))
    d,rpm=20+4*k,150+30*k
    add("belt_linear_speed","Rotation-to-translation conversion through a belt",
        f"A wheel of diameter {d} cm rotates at {rpm} revolutions per minute. A belt does not slip. Taking circumference=3.14*diameter exactly, what is belt speed in m/s? Use 100 cm=1 m and 60 seconds=1 minute.",{"diameter_cm":d,"rpm":rpm},E(F(314,100))*d*rpm/100/60,
        ("long-v1-units-compound_gears",))
    a,b,stroke=4+k,10+2*k,15+3*k
    add("hydraulic_output_stroke","Conserved displaced volume between unequal pistons",
        f"A sealed ideal hydraulic system has piston areas {a} cm² and {b} cm². The first moves {stroke} cm inward. Incompressibility gives equal displaced volumes area times stroke. How far in cm does the other piston move outward?",{"area1_cm2":a,"area2_cm2":b,"stroke1_cm":stroke},E(a)*stroke/b)
    radius1,radius2,n1,n2=10+k,15+2*k,120+30*k,180+30*k
    add("centrifugal_force_ratio","Radius and squared-speed composition",
        f"At fixed mass a rotating rig has force F proportional to radius times rotational speed squared. Radius changes from {radius1} to {radius2} cm and speed from {n1} to {n2} rpm. What is final force divided by initial force?",{"r1":radius1,"r2":radius2,"n1":n1,"n2":n2},(E(radius2)/radius1)*(E(n2)/n1)*(E(n2)/n1))
    spring1,spring2,force=200+100*k,300+100*k,12+4*k
    add("series_spring_extension","Add two load-dependent elastic displacements",
        f"Two ideal springs are in series, with stiffnesses {spring1} and {spring2} N/m. Each carries force {force} N. Extension of a spring is force divided by stiffness. What is total extension in centimetres?",{"k1_npm":spring1,"k2_npm":spring2,"force_n":force},E(force)*(1/E(spring1)+1/E(spring2))*100,
        ("fresh-v1-units-parallel_resistance",))
    energy,v1,v2=900+200*k,30+10*k,20+5*k
    add("flywheel_energy_removed","Energy difference under squared angular-speed scaling",
        f"A flywheel stores {energy} J at speed {v1} revolutions per second. Its stored energy is proportional to speed squared. How many joules are removed when it slows to {v2} revolutions per second?",{"initial_j":energy,"speed1":v1,"speed2":v2},E(energy)*(1-(E(v2)/v1)*(E(v2)/v1)))
    l1,l2,alpha,beta,dt=2+k,3+k,F(1,1000),F(1,2000),40+10*k
    add("thermal_gap_closure","Two expansions consume a shared gap",
        f"Two rods of lengths {l1} and {l2} m have linear expansion coefficients {alpha} and {beta} per degree C. Their far ends are fixed; both expand toward the gap between their inner ends. The initial gap is large enough that the rods never contact. Both warm by {dt} degrees C. Expansion=length*coefficient*temperature change. By how many millimetres does the gap shrink?",{"l1_m":l1,"l2_m":l2,"alpha":alpha,"beta":beta,"delta_c":dt},(E(l1)*alpha+E(l2)*beta)*dt*1000)
    water,ice,temp,heat,latent=4+k,F(1,2),40+5*k,4,320
    add("ice_melt_equilibrium","Latent heat followed by shared sensible heating",
        f"Mix {water} kg water at {temp} C with {ice} kg ice at 0 C in an insulated vessel. Water specific heat is {heat} kJ/(kg*C), ice latent heat is {latent} kJ/kg; all ice melts and no evaporation occurs. What is final temperature in C?",{"water_kg":water,"ice_kg":ice,"water_c":temp,"heat":heat,"latent":latent},(E(water)*heat*temp-E(ice)*latent)/((E(water)+ice)*heat),
        ("fresh-v1-units-heat_equilibrium",))
    v1,v2,c1,c2=30+10*k,20+5*k,8+k,14+k
    add("mixed_absolute_humidity","Volume-weighted moisture concentration",
        f"Mix {v1} m³ of air containing {c1} g water per m³ with {v2} m³ containing {c2} g/m³. Volumes add, with no condensation or loss. What is the mixture's absolute humidity in g/m³?",{"volume1":v1,"volume2":v2,"concentration1":c1,"concentration2":c2},(E(v1)*c1+E(v2)*c2)/(v1+v2),
        ("full-v1-algebra-mixture",))
    d1,d2,speed=6+k,3+k,2+k
    add("pipe_area_velocity","Flow continuity through circular cross-sections",
        f"An incompressible fluid flows through round pipes of diameters {d1} and {d2} cm. Speed in the first is {speed} m/s. Equal volume flow implies speed times diameter squared is constant. What is speed in the second pipe in m/s?",{"diameter1":d1,"diameter2":d2,"speed1":speed},E(speed)*(E(d1)/d2)*(E(d1)/d2))
    area,depth,inflow,target=20+5*k,3+k,100+20*k,500+100*k
    add("evaporating_reservoir_fill","Convert a depth-loss rate before net filling",
        f"A reservoir has constant surface area {area} m². Water evaporates at {depth} mm/hour while a pump adds {inflow} litres/hour. Starting empty, how many hours are needed to store {target} litres? Use 1 mm over 1 m²=1 litre; assume both rates stay constant.",{"area_m2":area,"evap_mmph":depth,"inflow_lph":inflow,"target_l":target},E(target)/(E(inflow)-E(area)*depth),
        ("full-v1-units-two_inflows_and_drain",))
    flow,dose,yield_=12+3*k,5+k,F(4,5)
    add("continuous_dosing_yield","Convert flow and concentration through a retention yield",
        f"Water flows at {flow} litres/minute. To reach retained additive concentration {dose} mg/litre, only fraction {yield_} of injected additive remains in the stream. What constant injection rate in g/hour is required? Use 1000 mg=1 g and 60 minutes=1 hour.",{"flow_lpm":flow,"target_mgpl":dose,"yield":yield_},E(flow)*dose/E(yield_)*60/1000,
        ("fresh-v1-units-divided_application",))
    volume,initial,final,rate=40+10*k,F(1,5),F(2,5),3+k
    add("evaporation_target_concentration","Time to a concentration target under solvent-only loss",
        f"A well-mixed {volume}-litre solution has solute volume fraction {initial}. Pure solvent evaporates at {rate} litres/hour; solute volume stays constant and volumes add. How many hours until solute fraction is {final}?",{"volume":volume,"initial":initial,"final":final,"rate":rate},(E(volume)-E(volume)*initial/final)/rate,
        ("long-v1-units-successive_drain_refill",))
    t1,t2=300+20*k,450+40*k
    add("radiative_power_ratio","Fourth-power temperature law in absolute units",
        f"An ideal radiator's emitted power is proportional to absolute temperature to the fourth power, with fixed area. Temperature changes from {t1} K to {t2} K. What is final power divided by initial power?",{"temperature1_k":t1,"temperature2_k":t2},(E(t2)/t1)*(E(t2)/t1)*(E(t2)/t1)*(E(t2)/t1))
    focal,image=12+3*k,36+9*k
    add("thin_lens_object_distance","Invert a reciprocal optical-distance law",
        f"An ideal thin lens obeys 1/f=1/u+1/v with all lengths positive. Focal length f={focal} cm and image distance v={image} cm. What is object distance u in centimetres?",{"focal_cm":focal,"image_cm":image},1/(1/E(focal)-1/E(image)),
        ("fresh-v1-algebra-harmonic_mean_inverse",))
    l1,l2,n1,n2=60+15*k,90+30*k,F(3,2),F(4+k,3)
    add("optical_two_material_time","Refractive speed conversion across two materials",
        f"A light pulse travels once through {l1} cm of material with refractive index {n1}, then {l2} cm with index {n2}. In each material speed equals c divided by its index, with c=300000000 m/s. Ignore boundary delays. What is total travel time in nanoseconds? Use 100 cm=1 m and 1000000000 ns=1 s.",{"length1_cm":l1,"length2_cm":l2,"index1":n1,"index2":n2},(E(l1)*n1+E(l2)*n2)/30,
        ("long-v1-units-layered_echo",))
    average,on,off=45+10*k,3+k,7+k
    add("pulsed_peak_power","Infer active power from average and a zero-power duty interval",
        f"A device repeats {on} seconds on and {off} seconds off. Off power is zero; average power over a cycle is {average} W. What is its constant on power in W?",{"average_w":average,"on_s":on,"off_s":off},E(average)*(on+off)/on,
        ("long-v1-units-duty_cycle_energy",))
    size,compression,overhead,link=120+30*k,F(3,5),F(1,10),12+3*k
    add("compressed_transfer_time","Compression, framing overhead and bit-rate conversion",
        f"A file has {size} decimal MB (1 MB=1000000 bytes). Compression retains fraction {compression} of its bytes, then framing adds fraction {overhead} of the compressed size. A link sends {link} decimal megabits per second. Use 8 bits/byte and ignore setup time. How many seconds are required?",{"size_mb":size,"compression":compression,"overhead":overhead,"link_mbps":link},E(size)*compression*(1+E(overhead))*8/link)
    fast,slow,offset=18+2*k,12+k,90+15*k
    add("relative_clock_drift","Relative drift resolves an initial displayed offset",
        f"Clock A gains {fast} seconds per real day; B loses {slow} seconds per real day. Initially A displays {offset} seconds behind B. Treat rates as continuous. After how many real hours will their displays first match?",{"gain_spd":fast,"loss_spd":slow,"offset_s":offset},E(offset)/(fast+slow)*24)
    amount,rate1,rate2,fee=200+50*k,F(3,2),F(3,5),F(1+k,100)
    add("currency_round_trip_fees","Two directed conversions with sequential proportional fees",
        f"In a hypothetical conversion, start with {amount} units of A. Convert A to B at {rate1} B/A, deducting fee fraction {fee} from the received B. Convert all B back at {rate2} A/B, again deducting fraction {fee} from received A. How many A units remain?",{"amount_a":amount,"rate_b_per_a":rate1,"rate_a_per_b":rate2,"fee":fee},E(amount)*rate1*(1-E(fee))*rate2*(1-E(fee)),
        ("full-v1-algebra-successive_discounts",))
    d1,d2,base,extra,load=80+10*k,60+10*k,F(1,10),F(1,1000),200+50*k
    add("payload_dependent_fuel","A route with a payload change and affine distance consumption",
        f"A truck consumes ({base}+{extra}*payload_kg) litres/km. It drives {d1} km carrying {load} kg, unloads fully, then drives {d2} km empty. Ignore other fuel use. How many litres are consumed?",{"distance1":d1,"distance2":d2,"base_lpkm":base,"extra_lpkmkg":extra,"payload_kg":load},E(d1)*(E(base)+E(extra)*load)+E(d2)*base,
        ("full-v1-units-remaining_fuel",))
    r1,r2=2+k,6+2*k
    add("orbital_squared_period_ratio","Cubic radius law for squared periods",
        f"For two orbits around the same central body, squared period T*T is proportional to orbital radius r*r*r. Radii are {r1} and {r2} arbitrary length units. What is (T2*T2)/(T1*T1)?",{"radius1":r1,"radius2":r2},(E(r2)/r1)*(E(r2)/r1)*(E(r2)/r1))
    f1,f2=440+10*k,444+12*k
    add("wave_beat_period","Difference frequency followed by reciprocal-time conversion",
        f"Two steady tones have frequencies {f1} and {f2} Hz. Beat frequency is the positive difference of frequencies; time between beats is its reciprocal in seconds. What is that time in milliseconds?",{"hz1":f1,"hz2":f2},E(1000)/(f2-f1))
    old_time,l1,l2=12+3*k,3+k,7+k
    add("diffusion_length_time","Squared-distance time scaling",
        f"For one fixed material, diffusion time is proportional to distance squared. A distance of {l1} mm takes {old_time} seconds. How many minutes does distance {l2} mm take?",{"old_seconds":old_time,"length1_mm":l1,"length2_mm":l2},E(old_time)*(E(l2)/l1)*(E(l2)/l1)/60)
    length,width,thick,density,waste=30+5*k,20+5*k,F(1,2),F(4,5),F(1,10)
    add("sheet_purchase_with_waste","Area-thickness-density mass with retained-fraction purchasing",
        f"A finished rectangular sheet is {length} cm by {width} cm and {thick} cm thick. Material density is {density} g/cm³. Cutting discards fraction {waste} of the purchased material mass. How many kilograms of material must be purchased?",{"length_cm":length,"width_cm":width,"thickness_cm":thick,"density_gpcm3":density,"waste":waste},E(length)*width*thick*density/(1-E(waste))/1000,
        ("full-v1-units-density_mass",))
    return out


BUILDERS={"reasoning":reasoning,"evidence":evidence,"algebra":algebra,"units":units}


def operations(expression):
    names={ast.Add:"addition",ast.Sub:"subtraction",ast.Mult:"multiplication",ast.Div:"division"}
    return sorted({names[type(node.op)] for node in ast.walk(ast.parse(expression,mode="eval")) if isinstance(node,ast.BinOp)})


def generate_manifest():
    tasks=[];inventory=[]
    for family in FAMILIES:
        variants=[BUILDERS[family](v) for v in (1,2)]
        if len(variants[0])!=24 or len(variants[1])!=24: raise ValueError(f"Expected 24 templates in {family}")
        for index,first in enumerate(variants[0]):
            slug=first["template_id"];group=f"three-arm-v1-{family}-{slug}"
            inventory.append({key:first[key] for key in ("template_id","structural_signature","difficulty","novelty_class","novelty_rationale","related_old_group_ids")} | {"family":family,"group_id":group,"variants":2})
            for variant in (1,2):
                item=variants[variant-1][index]
                if item["template_id"]!=slug: raise ValueError("Variant template order changed")
                answer=item["answer"]
                tasks.append({key:value for key,value in item.items() if key!="answer"} | {
                    "id":f"three-arm-v1-{family}-{index+1:02d}-{variant:02d}","family":family,"group_id":group,
                    "split":"confirmation","cohort_role":"new_outcome_unobserved_confirmation","variant_index":variant,
                    "gold_fraction":str(answer.value),"witness_expression":answer.expression,"reference_expression":answer.expression,
                    "generator_params":clean(item["parameters"]),"required_operations":operations(answer.expression)})
    return {"schema_version":1,"manifest_id":VERSION,"source":{
        "generator":"experiments/three_arm_study/bank.py","kind":"prospective_newly_authored_confirmation",
        "groups":96,"variants_per_group":2,"parameter_policy":"two fixed variants per declared template; no outcome-based selection",
        "inference_policy":"no model calls or inference during question/reference construction",
        "uncertainty_unit":"group_id; numerical variants are paired within a group and never independent clusters",
        "prior_banks_inspected":[str(path.relative_to(ROOT)).replace('\\','/') for path in PRIOR_PATHS],
        "novelty_scope":"New questions and declared dependency/query templates relative to inspected repository banks; not proof of mathematical non-isomorphism, independent skills, or absence from pretraining. Related families of templates can remain correlated.",
        "template_inventory":inventory},"tasks":tasks}


def validate_manifest(manifest):
    if manifest!=generate_manifest(): raise ValueError("Three-arm bank differs from its declared prospective generator")
    tasks=manifest["tasks"]
    if len(tasks)!=192 or len({t['id'] for t in tasks})!=192 or len({t['group_id'] for t in tasks})!=96: raise ValueError("Expected 192 questions and 96 groups")
    if Counter(t["family"] for t in tasks)!=Counter({family:48 for family in FAMILIES}): raise ValueError("Unbalanced families")
    prior=[]
    for path in PRIOR_PATHS:
        document=json.loads(path.read_text(encoding="utf-8"));prior.extend(document.get("tasks",[]))
    old_groups={t.get("group_id") for t in prior}
    for key in ("id","group_id","prompt"):
        if {t[key] for t in tasks}&{t.get(key) for t in prior}: raise ValueError("Prior identity or prompt reused")
    for task in tasks:
        if not set(task["related_old_group_ids"])<=old_groups: raise ValueError("Related old group missing")
        if not task['id'].startswith('three-arm-v1-') or not task['group_id'].startswith('three-arm-v1-'): raise ValueError("Invalid namespace")
        if task["split"]!="confirmation" or type(task["probability"]) is not bool: raise ValueError("Invalid confirmation metadata")
        if task["parameters"]!=task["generator_params"]: raise ValueError("Parameter aliases differ")
        if task["reference_expression"]!=task["witness_expression"]: raise ValueError("Expression aliases differ")
        gold=F(task["gold_fraction"])
        if task["probability"] and not 0<=gold<=1: raise ValueError("Probability reference out of range")
        if evaluate_expression(task["witness_expression"])!=gold: raise ValueError("Witness mismatch")
    for group in {task["group_id"] for task in tasks}:
        rows=[t for t in tasks if t["group_id"]==group]
        if len(rows)!=2 or {t["variant_index"] for t in rows}!={1,2} or len({t["prompt"] for t in rows})!=2: raise ValueError("Malformed paired variants")
    return tasks


def load_tasks(path=DEFAULT_PATH): return validate_manifest(json.loads(Path(path).read_text(encoding="utf-8")))
def json_bytes(value): return (json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")
def question_export(manifest):
    fields=("id","family","group_id","template_id","variant_index","prompt","probability","difficulty","structural_signature","novelty_class","related_old_group_ids","novelty_rationale")
    return {"manifest_id":VERSION+"-questions-only","scope":"Questions only; no answers, parameters, or witnesses.","questions":[{key:t[key] for key in fields} for t in manifest["tasks"]]}
def question_markdown(manifest):
    lines=["# Three-arm eight-round confirmation questions","","192 newly authored questions in 96 declared groups, 24 groups per family and two fixed variants per group. Numerical variants share their group. Close mathematical transfers are labeled; this is not a claim of independent mathematical skills or absence from pretraining. Answers and witnesses are omitted.",""]
    for family in FAMILIES:
        lines += ["## "+family.capitalize(),""]
        for task in manifest["tasks"]:
            if task["family"]==family:
                lines += [f"### {task['id']} — {task['structural_signature']}","",f"Group: `{task['group_id']}`. Novelty: `{task['novelty_class']}`.","",task["prompt"],""]
    return ("\n".join(lines)+"\n").encode("utf-8")
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);choice=parser.add_mutually_exclusive_group(required=True);choice.add_argument("--check",action="store_true");choice.add_argument("--write",action="store_true");args=parser.parse_args(argv)
    try:
        manifest=generate_manifest();validate_manifest(manifest)
        outputs={DEFAULT_PATH:json_bytes(manifest),QUESTION_PATH:json_bytes(question_export(manifest)),QUESTION_DOC:question_markdown(manifest)}
        for path,data in outputs.items():
            if args.check and path.read_bytes()!=data: raise ValueError(f"Frozen bank/export differs: {path}")
            if args.write and path.exists(): raise ValueError(f"Refusing to overwrite frozen artifact: {path}")
        if args.write:
            for path,data in outputs.items(): path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        print(json.dumps({"status":"verified" if args.check else "created","questions":192,"groups":96,"model_calls":0}));return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print(f"Three-arm bank failed: {exc}",file=sys.stderr);return 1
if __name__=="__main__": raise SystemExit(main())
