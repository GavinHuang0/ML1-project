"""Prospective curated bank for a fixed eight-round C-versus-S study.

No model feedback, inference or downloads are used.  New means newly declared
templates relative to the inspected repository banks; close mathematical
transfers are labeled rather than presented as unrelated new skills.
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

ROOT=Path(__file__).resolve().parents[2]
DEFAULT_PATH=ROOT/"config/long_horizon_questions.json"
QUESTION_PATH=ROOT/"docs/LONG_HORIZON_QUESTIONS.json"
QUESTION_DOC=ROOT/"docs/LONG_HORIZON_QUESTIONS.md"
VERSION="long-horizon-question-bank-v1"
FAMILIES=("reasoning","evidence","algebra","units")

CATALOG={
 "reasoning":[
  ("adaptive_urn_switch","Color-dependent choice of the second urn","moderate","A returned first ball controls which urn supplies the second draw; no balls are transferred.",[]),
  ("roundtrip_transfer","Two unobserved transfers followed by a final draw","hard","A second reverse transfer changes the target urn again; this is an explicit extension of the earlier one-transfer model.",["fresh-v1-reasoning-random_transfer"]),
  ("expected_matching_pairs","Expected number of matching unordered sample pairs","moderate","The query counts matching pairs among replacement draws rather than represented colors or a fixed-color event.",[]),
  ("second_red_on_fourth","Index of the second success without replacement","hard","A second-success stopping index replaces fixed-count queries and the earlier first-red stopping queries.",[]),
  ("latent_sample_size_posterior","Infer an unobserved sample size from an all-red report","hard","The latent variable is sample size, inferred through size-specific without-replacement likelihoods; a close latent-urn-model transfer.",["fresh-v1-reasoning-hidden_urn_posterior"]),
  ("marked_ball_given_any_red","Conditional inclusion of one individually marked ball","moderate","Condition on a color event but query inclusion of a particular labeled member, rather than another color-count event.",[]),
  ("capped_both_colors_expectation","Expected time to see both colors with a cap","moderate","Stopping depends on collecting two color categories rather than observing the first red.",[]),
  ("distinct_individuals_replacement","Expected number of individual balls seen","moderate","Individual identities under replacement create collision/coverage events; this is a close transfer of earlier distinct-color expectations.",["fresh-v1-reasoning-expected_distinct_colors"]),
  ("latent_replacement_protocol","Infer the sampling protocol from a red pair","hard","A hidden replacement/no-replacement procedure changes the likelihood; this is a close latent-procedure posterior transfer.",["fresh-v1-reasoning-hidden_urn_posterior"]),
  ("positions_given_total_red","Position event conditional on a whole-sample count","moderate","A reported total color count conditions a subset-of-positions event; no exact sampled position is revealed.",[]),
 ],
 "evidence":[
  ("informative_missing_report","Posterior after an informative non-report","hard","Report availability depends on the unobserved test outcome; no report is itself the observation.",[]),
  ("shared_fault_mode","Infer a common fault from two positive reports","hard","A shared latent fault can force both reports positive; query the fault rather than the hidden item state.",[]),
  ("joint_state_type","Joint posterior of hidden state and sensor type","moderate","The same type-mixture model now queries a joint event rather than a state marginal; explicitly a close transfer.",["fresh-v1-evidence-latent_sensor_type"]),
  ("two_hidden_xor","Posterior in a two-parent hidden-state network","hard","Two independent hidden variables jointly determine a noisy XOR observation.",[]),
  ("majority_decision_accuracy","Unconditional accuracy of a three-test voting rule","moderate","Query a decision rule's prior predictive correctness rather than a posterior given particular readings.",[]),
  ("ordinal_observation","Posterior from a coarsened categorical measurement","moderate","A three-category measurement is coarsened into an interval; related to but distinct from binary OR/XOR reports.",["fresh-v1-evidence-at_least_one_positive"]),
  ("recover_prior","Infer a population base rate from the positive rate","moderate","Invert the marginal observation law to recover an unknown prior rather than apply a supplied prior.",[]),
  ("recover_sensitivity","Infer an unknown sensitivity from a posterior target","moderate","An observation likelihood is the unknown parameter, not the hidden state probability.",[]),
  ("two_item_state_difference","Joint posterior event for two separate hidden items","hard","Tests concern distinct independent items; query whether the two true states differ.",[]),
  ("smoothing_initial","Infer a past state using a later observation","hard","The temporal model is shared with earlier final-state filtering; the query is backward smoothing, explicitly a close transfer.",["fresh-v1-evidence-markov_state"]),
 ],
 "algebra":[
  ("reciprocal_difference_product","Product from a difference and reciprocal difference","moderate","A reciprocal-difference identity determines a product; this transfers earlier reciprocal constraint skills to a new requested invariant.",["fresh-v1-algebra-product_reciprocal_sum"]),
  ("square_sum_from_sum_product","Squared sum of components from symmetric constraints","moderate","A quadratic symmetric invariant is requested from a sum and product, not either unknown itself.",[]),
  ("pair_products_square","Squared variable from three pairwise products","moderate","Three multiplicative pair constraints replace the prior cyclic pairwise sums.",[]),
  ("inverse_second_order_recurrence","Recover two latent initial terms from two later recurrence values","moderate","A second-order recurrence constrains two unknown initial values, so reverse inference must recover both rather than repeat a known affine step.",[]),
  ("general_two_by_two","Recover a component from a general two-by-two system","hard","Both equations have two arbitrary coefficients; this extends the earlier ticket-count/affine systems and is labeled close.",["full-v1-algebra-ticket_mix","fresh-v1-algebra-line_interpolation"]),
  ("infinite_geometric_ratio","Recover the ratio from an infinite sum","moderate","An infinite-series limit and convergence constraint replace the prior finite three-term sum.",[]),
  ("mobius_composition_inverse","Invert a composed linear-fractional map","hard","Apply the inverse twice to a composed rational map; the earlier one-step inverse is a close predecessor.",["fresh-v1-algebra-mobius_inverse"]),
  ("quadratic_interpolation","Predict a quadratic from three values","hard","A curvature term and three constraints replace the earlier two-point straight-line interpolation.",[]),
  ("sum_cubes_product","Product from a sum and sum of cubes","moderate","A cubic symmetric identity determines the product without finding roots.",[]),
  ("absolute_roots_positive_sum","Sum of positive solutions of an absolute-value equation","moderate","A piecewise sign constraint controls which members of a two-root solution set enter the answer.",[]),
 ],
 "units":[
  ("series_parallel_network","Series-plus-parallel resistance topology","moderate","A series element is composed with a parallel pair; the prior two-resistor law is an explicit close predecessor.",["fresh-v1-units-parallel_resistance"]),
  ("gauge_compression","Gauge pressure after an isothermal compression","moderate","Gauge-to-absolute offsets enter both ends of the gas relation; this is a close extension of the earlier absolute gas-state relation.",["fresh-v1-units-gas_state"]),
  ("charge_interval","Charging time between two state-of-charge fractions","moderate","Infer duration from an energy-state difference, power and input efficiency.",[]),
  ("successive_drain_refill","Concentration after two homogeneous removal/refill cycles","hard","Each removal also removes solute before clean refill, unlike earlier addition-only dilution; related concentration skills remain close.",["full-v1-units-dilution","full-v1-algebra-mixture"]),
  ("accelerated_motion","Distance under constant acceleration","moderate","Velocity changes continuously and distance has a quadratic time contribution, unlike constant-speed tasks.",[]),
  ("lifting_turns","Input turns needed for a lossy lifting mechanism","moderate","Energy efficiency and per-turn input determine work required for gravitational lifting; governing laws are supplied.",[]),
  ("compound_gears","Rotation rate through two gear engagements","moderate","Two coupled inverse tooth-count ratios are linked through a shared shaft.",[]),
  ("layered_echo","Infer a second layer's thickness from a round-trip echo","hard","Subtract known travel time in one medium before inverting the remaining round-trip propagation time.",[]),
  ("duty_cycle_energy","Energy from periodic active and idle power","moderate","A repeating duty cycle weights two powers before energy integration, a close transfer of energy and alternating-rate models.",["full-v1-units-electricity_cost","fresh-v1-units-alternating_rate_cycle"]),
  ("cubic_drag_power","Power after changing speed under quadratic drag","hard","Calibrate an unknown drag coefficient then combine force scaling with power, yielding cubic speed dependence.",[]),
 ]}


def clean(value):
 if isinstance(value,F):return str(value)
 if isinstance(value,dict):return {k:clean(v)for k,v in value.items()}
 if isinstance(value,(tuple,list)):return [clean(v)for v in value]
 return value


def reasoning(slug,variant):
 k=variant-1;r,b=3+k,5+k;n=r+b;p={"red":r,"blue":b};prob=True
 if slug=="adaptive_urn_switch":
  rb,bb=5+k,2+k;p.update(red_b=rb,blue_b=bb)
  prompt=f"Urn A contains {r} red and {b} blue balls; B contains {rb} red and {bb} blue. Draw uniformly from A and return the ball. If it was red, draw next from B; if blue, draw next from A. All urns are mixed before a draw. What is the probability the second ball is red?"
  pa=E(r)/n;answer=pa*(E(rb)/(rb+bb))+(1-pa)*pa
 elif slug=="roundtrip_transfer":
  rb,bb=5+k,2+k;p.update(red_b=rb,blue_b=bb)
  prompt=f"Urn A has {r} red and {b} blue balls; B has {rb} red and {bb} blue. Transfer one uniformly chosen ball from A to B, mix B, then transfer one uniformly chosen ball from B back to A. Neither transferred color is observed. Mix A and draw uniformly from A. What is the probability this final ball is red?"
  first=E(r)/n;returned=(E(rb)+first)/(rb+bb+1);answer=(E(r)-first+returned)/n
 elif slug=="expected_matching_pairs":
  g=2+k;n+=g;p.update(green=g,draws=4)
  prompt=f"An urn has {r} red, {b} blue and {g} green balls. Draw uniformly four times with replacement, mixing every time. Among the six unordered pairs of draw positions, count how many pairs have matching colors. What is the expected count?"
  answer=6*(E(r)*r+E(b)*b+E(g)*g)/(E(n)*n);prob=False
 elif slug=="second_red_on_fourth":
  prompt=f"An urn has {r} red and {b} blue balls. Draw uniformly without replacement until the second red ball appears. What is the probability that the second red ball appears on draw 4, counting the first draw as 1?"
  answer=3*(E(r)/n)*(E(b)/(n-1))*(E(b-1)/(n-2))*(E(r-1)/(n-3))
 elif slug=="latent_sample_size_posterior":
  q=F(2+k,5);p["probability_size_one"]=q
  prompt=f"An urn has {r} red and {b} blue balls. A hidden rule chooses sample size 1 with probability {q}, otherwise size 2. The chosen sample is drawn uniformly without replacement behind a screen. An observer sends only the binary message 'all red' if every sampled ball was red, otherwise 'not all red'; the count remains hidden. Given 'all red', what is the posterior probability the size was 2?"
  one=E(r)/n;two=one*(E(r-1)/(n-1));answer=(1-E(q))*two/(E(q)*one+(1-E(q))*two)
 elif slug=="marked_ball_given_any_red":
  prompt=f"An urn contains {r} red and {b} blue balls. Exactly one of the red balls has a special mark; all balls are individually distinct. Draw two uniformly without replacement. Given the pair contains at least one red ball, what is the probability the marked ball is in the pair?"
  answer=(E(2)/n)/(1-(E(b)/n)*(E(b-1)/(n-1)))
 elif slug=="capped_both_colors_expectation":
  p["cap"]=3
  prompt=f"An urn has {r} red and {b} blue balls. Draw uniformly with replacement, mixing each time, until both colors have appeared or three draws have been made, whichever comes first. What is the expected number of draws actually made?"
  answer=2+(E(r)/n)*(E(r)/n)+(E(b)/n)*(E(b)/n);prob=False
 elif slug=="distinct_individuals_replacement":
  p={"balls":n,"draws":3}
  prompt=f"An urn contains {n} individually labeled balls. Draw uniformly three times with replacement, mixing each time. What is the expected number of distinct individual labels observed?"
  q=E(n-1)/n;answer=E(n)*(1-q*q*q);prob=False
 elif slug=="latent_replacement_protocol":
  q=F(2+k,5);p["probability_replacement"]=q
  prompt=f"An urn has {r} red and {b} blue balls. Choose protocol W with probability {q}, otherwise N. W draws twice with replacement and mixing; N draws twice without replacement. All draws are uniform. The protocol is hidden. Both observed balls are red. What is the posterior probability protocol W was used?"
  with_=E(r)/n*(E(r)/n);without=E(r)/n*(E(r-1)/(n-1));answer=E(q)*with_/(E(q)*with_+(1-E(q))*without)
 else:
  m=4+k;p.update(draws=m,total_red=2)
  prompt=f"An urn has {r} red and {b} blue balls. Draw {m} balls uniformly without replacement, retaining their order. You are told exactly two of the {m} drawn balls are red. What is the probability the first two drawn balls are both red?"
  answer=E(2)/(E(m)*(m-1))
 return prompt,p,answer,prob


def evidence(slug,variant):
 k=variant-1;p0=F(3+k,10);s=F(8+k,10);f=F(1+k,10)
 p={"prior_y1":p0,"sensitivity":s,"false_positive":f};opening=f"A hidden binary state Y has P(Y=1)={p0}. "
 if slug=="informative_missing_report":
  a,c=F(8,10),F(2+k,10);p.update(report_given_positive=a,report_given_negative=c)
  prompt=opening+f"A test has positive likelihood {s} if Y=1 and {f} if Y=0. A positive test result is reported with probability {a}; a negative result is reported with probability {c}. Reporting is otherwise independent of Y given the test result. No report is received. What is P(Y=1|no report)?"
  l1=E(s)*(1-E(a))+(1-E(s))*(1-E(c));l0=E(f)*(1-E(a))+(1-E(f))*(1-E(c));answer=E(p0)*l1/(E(p0)*l1+(1-E(p0))*l0)
 elif slug=="shared_fault_mode":
  fault,s2,f2=F(1+k,10),F(7+k,10),F(2+k,10);p.update(fault_probability=fault,sensitivity_2=s2,false_positive_2=f2)
  prompt=opening+f"Independently of Y, a shared fault occurs with probability {fault}; if it occurs both tests report positive with certainty. Without the fault the tests are independent given Y, with P(A+|Y=1)={s}, P(A+|Y=0)={f}, P(B+|Y=1)={s2}, and P(B+|Y=0)={f2}. Both reports are positive. What is the posterior probability the shared fault occurred?"
  healthy=E(p0)*s*s2+(1-E(p0))*f*f2;answer=E(fault)/(E(fault)+(1-E(fault))*healthy)
 elif slug=="joint_state_type":
  w,s2,f2=F(2+k,5),F(6+k,10),F(3,10);p.update(type_a_probability=w,sensitivity_b=s2,false_positive_b=f2)
  prompt=opening+f"Independently choose sensor type A with probability {w}, otherwise B. A has P(+|Y=1)={s} and P(+|Y=0)={f}; B has P(+|Y=1)={s2} and P(+|Y=0)={f2}. The chosen sensor is positive but its type is hidden. What is the posterior probability that BOTH Y=1 and type A was chosen?"
  answer=E(p0)*w*s/(E(w)*(E(p0)*s+(1-E(p0))*f)+(1-E(w))*(E(p0)*s2+(1-E(p0))*f2))
 elif slug=="two_hidden_xor":
  q=F(4+k,10);p["prior_z1"]=q
  prompt=opening+f"Another binary state Z is independent of Y, with P(Z=1)={q}. Let X=1 when Y and Z differ, otherwise X=0. A report has positive likelihood {s} if X=1 and {f} if X=0. The report is positive. What is P(Y=1|positive)?"
  l1=(1-E(q))*s+E(q)*f;l0=E(q)*s+(1-E(q))*f;answer=E(p0)*l1/(E(p0)*l1+(1-E(p0))*l0)
 elif slug=="majority_decision_accuracy":
  prompt=opening+f"Three tests are independent given Y, each with P(+|Y=1)={s} and P(+|Y=0)={f}. Before observing any reports, a decision rule predicts state 1 if at least two reports are positive, otherwise 0. What is the probability this rule predicts the true state?"
  answer=E(p0)*s*s*(3-2*E(s))+(1-E(p0))*(1-E(f))*(1-E(f))*(1+2*E(f))
 elif slug=="ordinal_observation":
  l1=[F(1+k,10),F(3,10),F(6-k,10)];l0=[F(6-k,10),F(3+k,10),F(1,10)];p={"prior_y1":p0,"likelihoods_y1":l1,"likelihoods_y0":l0}
  prompt=opening+f"A measurement takes category 0, 1 or 2. Given Y=1, these probabilities are {l1[0]}, {l1[1]}, {l1[2]}; given Y=0, they are {l0[0]}, {l0[1]}, {l0[2]}. You learn only that the category is at least 1. What is P(Y=1|category at least 1)?"
  a=E(l1[1])+l1[2];b=E(l0[1])+l0[2];answer=E(p0)*a/(E(p0)*a+(1-E(p0))*b)
 elif slug=="recover_prior":
  rate=p0*s+(1-p0)*f;p={"sensitivity":s,"false_positive":f,"positive_rate":rate}
  prompt=f"A binary-state population has unknown P(Y=1). A test has P(+|Y=1)={s} and P(+|Y=0)={f}. Its overall positive probability in that population is exactly {rate}. What is P(Y=1)?"
  answer=(E(rate)-f)/(E(s)-f)
 elif slug=="recover_sensitivity":
  true_s=F(7+k,10);post=p0*true_s/(p0*true_s+(1-p0)*f);p={"prior_y1":p0,"false_positive":f,"posterior_y1_positive":post}
  prompt=opening+f"A test has known P(+|Y=0)={f}, but unknown sensitivity P(+|Y=1). The posterior probability P(Y=1|+) is exactly {post}. What is the sensitivity?"
  answer=E(post)*(1-E(p0))*f/(E(p0)*(1-E(post)))
 elif slug=="two_item_state_difference":
  prompt=f"Two items have independent binary states Y_A and Y_B, each with probability {p0} of state 1. Test noises are independent given both states. Each test has positive likelihood {s} in state 1 and {f} in state 0. Item A tests positive and item B tests negative. What is the posterior probability their true states differ?"
  num=E(p0)*(1-E(p0))*(E(s)*(1-E(f))+E(f)*(1-E(s)))
  den=(E(p0)*s+(1-E(p0))*f)*(E(p0)*(1-E(s))+(1-E(p0))*(1-E(f)));answer=num/den
 else:
  t11,t01,s2,f2=F(8-k,10),F(2+k,10),F(7+k,10),F(2+k,10);p.update(transition_11=t11,transition_01=t01,sensitivity_2=s2,false_positive_2=f2)
  prompt=f"Y1 has P(Y1=1)={p0}. A binary state evolves with P(Y2=1|Y1=1)={t11} and P(Y2=1|Y1=0)={t01}. A measures Y1 with P(A+|Y1=1)={s} and P(A+|Y1=0)={f}. B measures Y2 with P(B+|Y2=1)={s2} and P(B+|Y2=0)={f2}. Given the two states, reports are independent and each depends only on its measured state. Both reports are positive. What is P(Y1=1|A+,B+)?"
  a=E(p0)*s*(E(t11)*s2+(1-E(t11))*f2);b=(1-E(p0))*f*(E(t01)*s2+(1-E(t01))*f2);answer=a/(a+b)
 return prompt,p,answer,True


def algebra(slug,variant):
 k=variant-1
 if slug=="reciprocal_difference_product":
  x,y=9+k,4+k;d=x-y;r=F(1,y)-F(1,x);p={"difference":d,"reciprocal_difference":r}
  prompt=f"Positive numbers x and y satisfy x-y={d} and 1/y-1/x={r}. What is x*y?";answer=E(d)/r
 elif slug=="square_sum_from_sum_product":
  x,y=3+k,7+2*k;s=x+y;prod=x*y;p={"sum":s,"product":prod}
  prompt=f"Two real numbers satisfy x+y={s} and x*y={prod}. What is x*x+y*y?";answer=E(s)*s-2*E(prod)
 elif slug=="pair_products_square":
  x,y,z=3+k,5+k,7+2*k;a,b,c=x*y,x*z,y*z;p={"xy":a,"xz":b,"yz":c}
  prompt=f"Positive x,y,z satisfy x*y={a}, x*z={b}, and y*z={c}. What is x*x?";answer=E(a)*b/c
 elif slug=="inverse_second_order_recurrence":
  first,second,p_,q=4+k,7+k,2+k,3+k;third=p_*second+q*first;fourth=p_*third+q*second;p={"recurrence_p":p_,"recurrence_q":q,"third_term":third,"fourth_term":fourth}
  prompt=f"A sequence obeys a_(n+2)={p_}*a_(n+1)+{q}*a_n. Its third term is {third} and fourth term is {fourth}. Both initial terms are unknown. What is its first term?";recovered_second=(E(fourth)-E(p_)*third)/q;answer=(E(third)-E(p_)*recovered_second)/q
 elif slug=="general_two_by_two":
  a,b,c,d=2+k,3,4,1+k;x,y=5+k,2+k;u=a*x+b*y;v=c*x+d*y;p={"a":a,"b":b,"c":c,"d":d,"u":u,"v":v}
  prompt=f"Solve the simultaneous equations {a}*x+{b}*y={u} and {c}*x+{d}*y={v}. What is x?";answer=(E(u)*d-E(b)*v)/(E(a)*d-E(b)*c)
 elif slug=="infinite_geometric_ratio":
  first,total=3+k,12+8*k;p={"first_term":first,"infinite_sum":total}
  prompt=f"An infinite geometric series has first term {first}, sum {total}, and ratio r with 0<r<1. What is r?";answer=1-E(first)/total
 elif slug=="mobius_composition_inverse":
  a,b,c,d,x=2+k,3+k,1,4+k,5+k;fx=F(a*x+b,c*x+d);value=(a*fx+b)/(c*fx+d);p={"a":a,"b":b,"c":c,"d":d,"composed_value":value}
  prompt=f"Define f(t)=({a}*t+{b})/({c}*t+{d}). A positive number x satisfies f(f(x))={value}. Find x."
  inner=(E(b)-E(d)*value)/(E(c)*value-a);answer=(E(b)-E(d)*inner)/(E(c)*inner-a)
 elif slug=="quadratic_interpolation":
  a,b,c=2+k,3+k,1+k;y0=a;y1=a+b+c;y2=a+2*b+4*c;p={"value_0":y0,"value_1":y1,"value_2":y2}
  prompt=f"A polynomial of degree at most two satisfies p(0)={y0}, p(1)={y1}, p(2)={y2}. What is p(3)?";answer=E(y0)-3*E(y1)+3*E(y2)
 elif slug=="sum_cubes_product":
  x,y=3+k,6+2*k;s=x+y;c=x*x*x+y*y*y;p={"sum":s,"cube_sum":c}
  prompt=f"Two real numbers satisfy x+y={s} and x*x*x+y*y*y={c}. What is x*y?";answer=(E(s)*s*s-c)/(3*E(s))
 else:
  a,b=(3,5)if k==0 else(7,2);p={"center":a,"radius":b}
  prompt=f"Find all real solutions of |x-{a}|={b}, where | | denotes absolute value. What is the sum of only the strictly positive solutions?";answer=E(a)+b if a<b else 2*E(a)
 return prompt,p,answer,False


def units(slug,variant):
 k=variant-1
 if slug=="series_parallel_network":
  r1,r2,r3=2+k,6+3*k,3+3*k;p={"series_ohms":r1,"parallel_1_ohms":r2,"parallel_2_ohms":r3}
  prompt=f"A {r1}-ohm resistor is in series with a parallel pair of {r2} and {r3} ohms. Series resistances add; the parallel pair has reciprocal resistance 1/{r2}+1/{r3}. What is the total resistance in ohms?";answer=E(r1)+1/(1/E(r2)+1/E(r3))
 elif slug=="gauge_compression":
  gauge,atmos,v1,v2=50+10*k,100,6+2*k,3+k;p={"gauge_pressure_kpa":gauge,"atmospheric_kpa":atmos,"initial_litres":v1,"final_litres":v2}
  prompt=f"A sealed gas initially has gauge pressure {gauge} kPa and volume {v1} litres. Atmospheric pressure is {atmos} kPa; absolute pressure equals gauge plus atmospheric pressure. It is compressed isothermally to {v2} litres, with absolute pressure times volume constant. What is the final gauge pressure in kPa?";answer=(E(gauge)+atmos)*v1/v2-atmos
 elif slug=="charge_interval":
  capacity,start,end,power,eff=600+200*k,F(1+k,10),F(8,10),120+40*k,F(8+k,10);p={"capacity_wh":capacity,"start_fraction":start,"end_fraction":end,"input_watts":power,"efficiency":eff}
  prompt=f"A battery stores {capacity} Wh when full. It starts at fraction {start} full and is charged to fraction {end}. The charger draws constant {power} W and fraction {eff} of this input becomes stored energy. There are no other losses. How many minutes does charging take? Use energy in Wh=power in W times hours.";answer=E(capacity)*(E(end)-start)/(E(power)*eff)*60
 elif slug=="successive_drain_refill":
  volume,c0,d1,d2=20+10*k,F(3+k,10),4+2*k,5+5*k;p={"volume_litres":volume,"initial_concentration":c0,"drain_1_litres":d1,"drain_2_litres":d2}
  prompt=f"A tank holds {volume} litres of a homogeneous solution with solute volume fraction {c0}. Drain {d1} litres and replace it with pure water to restore the volume; mix completely. Then drain {d2} litres and replace it with pure water; mix again. Assuming volumes add and no solute is created or lost except through draining, what is the final solute fraction?";answer=E(c0)*(1-E(d1)/volume)*(1-E(d2)/volume)
 elif slug=="accelerated_motion":
  u,a,t=4+k,2+k,10+5*k;p={"initial_mps":u,"acceleration_mps2":a,"seconds":t}
  prompt=f"An object starts at {u} m/s and accelerates constantly at {a} m/s per second for {t} seconds. Its distance in metres is initial speed times time plus half acceleration times time times time. What distance does it travel in kilometres? Use 1000 metres=1 kilometre.";answer=(E(u)*t+E(a)*t*t/2)/1000
 elif slug=="lifting_turns":
  mass,height,g,joules,eff=12+3*k,5+k,10,100+20*k,F(3+k,5);p={"mass_kg":mass,"height_m":height,"gravity_mps2":g,"input_j_per_turn":joules,"efficiency":eff}
  prompt=f"A lifting mechanism raises {mass} kg through {height} metres. Gravitational energy required is mass times g times height, with g={g} m/s per second. Each input turn supplies {joules} joules, of which fraction {eff} reaches the load. Treat turns as a continuous quantity. How many turns supply the required energy?";answer=E(mass)*g*height/(E(joules)*eff)
 elif slug=="compound_gears":
  n1,n2,n3,n4,speed=12+3*k,36+6*k,18+3*k,30+5*k,120+30*k;p={"teeth_1":n1,"teeth_2":n2,"teeth_3":n3,"teeth_4":n4,"input_rpm":speed}
  prompt=f"Gear 1 with {n1} teeth turns at {speed} rpm and drives gear 2 with {n2} teeth. Gear 3 with {n3} teeth shares gear 2's shaft and drives gear 4 with {n4} teeth. Gears on one shaft have equal speed; engaged gears have speeds inversely proportional to tooth counts. What is gear 4's speed magnitude in rpm?";answer=E(speed)*n1/n2*n3/n4
 elif slug=="layered_echo":
  d1,c1,c2,d2=100+20*k,1000+200*k,1500+300*k,150+30*k;t=2*(F(d1,c1)+F(d2,c2));p={"first_layer_m":d1,"first_speed_mps":c1,"second_speed_mps":c2,"roundtrip_seconds":t}
  prompt=f"A sound pulse crosses a first layer {d1} metres thick at {c1} m/s, then a second layer of unknown thickness at {c2} m/s, reflects, and returns along the same path. Ignore reflection delays. The total round-trip time is {t} seconds. What is the second layer's thickness in metres?";answer=(E(t)/2-E(d1)/c1)*c2
 elif slug=="duty_cycle_energy":
  on,off,pon,poff,cycles=20+10*k,40+10*k,120+30*k,30+10*k,30+10*k;p={"active_seconds":on,"idle_seconds":off,"active_watts":pon,"idle_watts":poff,"cycles":cycles}
  prompt=f"A device repeats a cycle of {on} seconds active at {pon} W followed by {off} seconds idle at {poff} W. It completes exactly {cycles} whole cycles. How much energy in Wh is used? Use energy in Wh=watts times seconds divided by 3600.";answer=(E(on)*pon+E(off)*poff)*cycles/3600
 else:
  f1,v1,v2=40+10*k,4+k,6+2*k;p={"calibration_force_n":f1,"calibration_speed_mps":v1,"target_speed_mps":v2}
  prompt=f"A vehicle's drag force obeys F=k*v*v with one constant k. At {v1} m/s the drag is {f1} N. The mechanical power needed to overcome drag is force times speed. What power in W is needed at {v2} m/s?";answer=E(f1)*(E(v2)/v1)*(E(v2)/v1)*v2
 return prompt,p,answer,False


BUILDERS={"reasoning":reasoning,"evidence":evidence,"algebra":algebra,"units":units}


def operations(expression):
 names={ast.Add:"addition",ast.Sub:"subtraction",ast.Mult:"multiplication",ast.Div:"division"};out=set()
 for node in ast.walk(ast.parse(expression,mode="eval")):
  if isinstance(node,ast.BinOp):out.add(names[type(node.op)])
  elif isinstance(node,ast.UnaryOp):out.add("unary_sign")
 return sorted(out)


def generate_manifest():
 tasks=[];catalog=[]
 for family in FAMILIES:
  for index,(slug,signature,difficulty,rationale,related)in enumerate(CATALOG[family],1):
   group=f"long-v1-{family}-{slug}";klass="close_transfer"if related else"distinct_dependency"
   catalog.append({"group_id":group,"family":family,"template_id":slug,"structural_signature":signature,"difficulty":difficulty,"variants":2,"novelty_class":klass,"novelty_rationale":rationale,"related_old_group_ids":related})
   for variant in (1,2):
    prompt,params,witness,probability=BUILDERS[family](slug,variant)
    tasks.append({"id":f"long-v1-{family}-{index:02d}-{variant:02d}","family":family,"group_id":group,"split":"confirmation","template_id":slug,"variant_index":variant,"prompt":prompt,"probability":probability,"gold_fraction":str(witness.value),"witness_expression":witness.expression,"reference_expression":witness.expression,"parameters":clean(params),"generator_params":clean(params),"difficulty":difficulty,"structural_signature":signature,"required_operations":operations(witness.expression),"novelty_class":klass,"novelty_rationale":rationale,"related_old_group_ids":related})
 return {"schema_version":1,"manifest_id":VERSION,"source":{"generator":"experiments/long_horizon_study/bank.py","parameter_policy":"fixed prospective two-variant formulas, no outcome-based sampling","kind":"new_declared_templates_relative_to_both_prior_banks","groups":40,"variants_per_group":2,"inference_policy":"no model calls during construction; no completed study answers reused","novelty_scope":"Curated new generative templates with explicitly labeled close transfers, not a proof of mathematical non-isomorphism or absence from pretraining.","template_inventory":catalog},"tasks":tasks}


def validate_manifest(manifest):
 if manifest!=generate_manifest():raise ValueError("Long-horizon bank differs from its declared generator")
 tasks=manifest["tasks"]
 if len(tasks)!=80 or len({t["id"]for t in tasks})!=80 or len({t["group_id"]for t in tasks})!=40:raise ValueError("Expected eighty questions in forty two-variant groups")
 if Counter(t["family"]for t in tasks)!=Counter({f:20 for f in FAMILIES}):raise ValueError("Families are not balanced")
 old=[]
 for name in("config/full_benchmark.json","config/fresh_structure_questions.json"):
  old.extend(json.loads((ROOT/name).read_text(encoding="utf-8"))["tasks"])
 if {t["id"]for t in tasks}&{t["id"]for t in old}or{t["group_id"]for t in tasks}&{t["group_id"]for t in old}or{t["prompt"]for t in tasks}&{t["prompt"]for t in old}:raise ValueError("New bank reuses a prior identity or prompt")
 prior_groups={t["group_id"]for t in old}
 for group in {t["group_id"]for t in tasks}:
  rows=[t for t in tasks if t["group_id"]==group]
  if len(rows)!=2 or{t["variant_index"]for t in rows}!={1,2}or len({t["prompt"]for t in rows})!=2:raise ValueError("Malformed group variants")
 for t in tasks:
  if t["split"]!="confirmation"or type(t["probability"])is not bool:raise ValueError("Invalid cohort metadata")
  if not set(t["related_old_group_ids"])<=prior_groups:raise ValueError("Related prior group not found")
  gold=F(t["gold_fraction"])
  if t["probability"]and not 0<=gold<=1:raise ValueError("Probability reference out of range")
  if evaluate_expression(t["witness_expression"])!=gold:raise ValueError("Witness disagrees with exact reference")
  if t["parameters"]!=t["generator_params"]or t["witness_expression"]!=t["reference_expression"]:raise ValueError("Compatibility aliases differ")
 return tasks


def load_tasks(path=DEFAULT_PATH):return validate_manifest(json.loads(Path(path).read_text(encoding="utf-8")))
def json_bytes(value):return(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")
def question_export(manifest):
 fields=("id","family","group_id","template_id","variant_index","prompt","probability","difficulty","structural_signature","novelty_class")
 return {"manifest_id":VERSION+"-questions-only","scope":"no answers or witness expressions","questions":[{k:t[k]for k in fields}for t in manifest["tasks"]]}
def question_markdown(manifest):
 lines=["# Eight-round study question list","","Eighty prospectively authored questions in forty declared groups, two variants each. Close mathematical transfers are explicitly labeled. This is a curated holdout relative to both inspected repository banks, not a claim of new mathematical skills or absence from pretraining. Answers and witness expressions are omitted.",""]
 for family in FAMILIES:
  lines.extend(["## "+family.capitalize(),""])
  for t in manifest["tasks"]:
   if t["family"]==family:lines.extend([f"### {t['id']} — {t['structural_signature']}","",f"Novelty class: `{t['novelty_class']}`.","",t["prompt"],""])
 return("\n".join(lines)+"\n").encode("utf-8")
def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group(required=True);group.add_argument("--check",action="store_true");group.add_argument("--write",action="store_true");args=parser.parse_args(argv)
 try:
  manifest=generate_manifest();validate_manifest(manifest);outputs={DEFAULT_PATH:json_bytes(manifest),QUESTION_PATH:json_bytes(question_export(manifest)),QUESTION_DOC:question_markdown(manifest)}
  for path,data in outputs.items():
   if args.check:
    if path.read_bytes()!=data:raise ValueError(f"Saved bank/export differs: {path}")
   elif path.exists():raise ValueError(f"Refusing overwrite: {path}")
  if args.write:
   for path,data in outputs.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
  print(json.dumps({"status":"verified"if args.check else"created","questions":80,"groups":40,"model_calls":0},indent=2));return 0
 except(OSError,ValueError,TypeError,KeyError)as exc:print(f"Long-horizon bank failed: {exc}",file=sys.stderr);return 1
if __name__=="__main__":raise SystemExit(main())
