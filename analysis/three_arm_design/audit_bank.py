"""Independent exact references for the prospective C/S/I bank.

No import of its generator, stored answer, or witness participates in derive().
Urns enumerate paths/subsets; sensors enumerate joint latent/observed states;
algebra solves constraints or evaluates recovered roots; units use SI quantities
with checked dimensions. This is a pre-inference semantic audit, not inference.
"""

import argparse
import ast
from collections import Counter
from fractions import Fraction as F
import hashlib
import itertools as it
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
BANK=ROOT/"config/three_arm_questions.json"
OUTPUT=Path(__file__).with_name("bank_audit.json")
FAMILIES=("reasoning","evidence","algebra","units")
PRIOR_NAMES=("full_benchmark.json","fresh_structure_questions.json","long_horizon_questions.json",
             "baseline.json","format_followup_tasks.json","multi_agent_pilot.json")


def fraction(value): return F(str(value))
def params(task):
    def convert(value):
        if isinstance(value,list): return [convert(item) for item in value]
        return fraction(value)
    return {key:convert(value) for key,value in task["parameters"].items()}
def paths(counts,draws,replacement=False,weights=None):
    weights=weights or [1]*len(counts);frontier=[(tuple(counts),(),F(1))]
    for _ in range(draws):
        following=[]
        for state,path,mass in frontier:
            total=sum(a*b for a,b in zip(state,weights))
            for color,count in enumerate(state):
                if count:
                    new=list(state)
                    if not replacement:new[color]-=1
                    following.append((tuple(new),path+(color,),mass*count*weights[color]/total))
        frontier=following
    result=[(path,mass) for _,path,mass in frontier]
    if sum(mass for _,mass in result)!=1:raise ValueError("Sampling masses do not normalize")
    return result
def cond(rows,event,condition=lambda item:True):
    denominator=sum(mass for item,mass in rows if condition(item))
    if not denominator:raise ValueError("Zero-probability conditioning event")
    return sum(mass for item,mass in rows if condition(item) and event(item))/denominator
def mean(rows,function,condition=lambda item:True):
    denominator=sum(mass for item,mass in rows if condition(item))
    if not denominator:raise ValueError("Zero-probability conditioning event")
    return sum(mass*function(item) for item,mass in rows if condition(item))/denominator
def variance(rows,function):
    average=mean(rows,function)
    return mean(rows,lambda item:(function(item)-average)**2)
def bernoulli(p):return ((0,1-p),(1,p))
def ordering(red,blue):
    n=red+blue;combinations=list(it.combinations(range(n),red))
    return [(tuple(0 if j in redpos else 1 for j in range(n)),F(1,len(combinations))) for redpos in combinations]


def reasoning(slug,p):
    r,b=int(p["red"]),int(p["blue"]);n=r+b
    without=paths((r,b),4) if slug in ("conditioned_sample_mean","two_disjoint_mixed_pairs") else None
    replacement=paths((r,b),4,True) if slug in ("replacement_count_variance","four_without_adjacent_red","red_run_count_mean") else None
    count=lambda item:item.count(0)
    if slug=="replacement_count_variance":return variance(replacement,count)
    if slug=="depletion_indicator_covariance":
        rows=paths((r,b),2)
        return mean(rows,lambda t:int(t[0]==t[1]==0))-mean(rows,lambda t:int(t[0]==0))*mean(rows,lambda t:int(t[1]==0))
    if slug=="conditioned_sample_mean":return mean(without,count,lambda t:t[0]==0)
    if slug=="uncapped_both_colors_mean":
        p_red,p_blue=F(r,n),F(b,n)
        # States: no color seen, only red seen, only blue seen. Both seen is absorbing.
        return solve_linear([[1,-p_red,-p_blue],[0,1-p_red,0],[0,0,1-p_blue]],[1,1,1])[0]
    if slug in ("first_red_mean_rank","two_red_spacing","adjacent_red_pairs_mean","green_before_any_red"):
        if slug=="green_before_any_red":
            # In a random order of relevant (red or green) labels, enumerate the green rank.
            return F(sum(rank==0 for rank in range(r+1)),r+1)
        rows=ordering(r,b)
        if slug=="first_red_mean_rank":return mean(rows,lambda t:t.index(0)+1)
        if slug=="two_red_spacing":return cond(rows,lambda t:t.index(0)+2==n-1-t[::-1].index(0))
        return mean(rows,lambda t:sum(t[i]==t[i+1]==0 for i in range(n-1)))
    if slug=="one_length_two_red_run":return cond(paths((r,b),3,True),lambda t:t in ((0,0,1),(1,0,0)))
    if slug=="four_without_adjacent_red":return cond(replacement,lambda t:all(t[i:i+2]!=(0,0) for i in range(3)))
    if slug=="red_run_count_mean":return mean(replacement,lambda t:sum(v==0 and (i==0 or t[i-1]==1) for i,v in enumerate(t)))
    if slug=="two_disjoint_mixed_pairs":return cond(without,lambda t:t[0]!=t[1] and t[2]!=t[3])
    if slug=="marked_blue_conditioned_mean":
        samples=list(it.combinations(range(n),3));marked=n-1
        return mean([(sample,F(1,len(samples))) for sample in samples],lambda sample:sum(j<r for j in sample),lambda sample:marked in sample)
    if slug in ("simultaneous_swap_joint","swap_origin_posterior"):
        ra,ba=int(p["red_b"]),int(p["blue_b"]);m=ra+ba;rows=[]
        for ca,ma in paths((r,b),1):
            for cb,mb in paths((ra,ba),1):
                nr=r-(ca[0]==0)+(cb[0]==0);nb=ra-(cb[0]==0)+(ca[0]==0)
                for draw_a,pa in paths((nr,n-nr),1):
                    for draw_b,pb in paths((nb,m-nb),1):
                        rows.append(((ca[0],draw_a[0],draw_b[0]),ma*mb*pa*pb))
        if slug=="simultaneous_swap_joint":return cond(rows,lambda t:t[1:]==(0,0))
        return cond(rows,lambda t:t[0]==0,lambda t:t[1]==0)
    if slug=="common_red_labels_mean":
        subsets=list(it.combinations(range(n),2));rows=[]
        for a in subsets:
            for b_ in subsets:rows.append(((a,b_),F(1,len(subsets)**2)))
        return mean(rows,lambda t:len(set(t[0])&set(t[1])&set(range(r))))
    if slug=="identity_given_color_collision":
        rows=[((i,j),F(1,n*n)) for i in range(n) for j in range(n)]
        return cond(rows,lambda t:t[0]==t[1],lambda t:(t[0]<r)==(t[1]<r))
    if slug=="capped_red_reward":return mean(paths((r,b),3,True),lambda t:t.index(1) if 1 in t else 3)
    if slug=="inserted_color_posterior":
        rows=[]
        for red,mass in bernoulli(p["insert_red_prior"]):
            for t,m in paths((r+red,b+1-red),2):rows.append(((red,t),mass*m))
        return cond(rows,lambda t:t[0]==1,lambda t:t[1]==(0,0))
    if slug=="weighted_replacement_majority":return cond(paths((r,b),3,True,(p["red_weight"],1)),lambda t:t.count(0)>=2)
    if slug=="size_biased_urn_origin":
        ra,ba=int(p["red_b"]),int(p["blue_b"]);rows=[]
        for urn,counts in enumerate(((r,b),(ra,ba))):
            for t,m in paths(counts,1):rows.append(((urn,t[0]),F(sum(counts),n+ra+ba)*m))
        return cond(rows,lambda t:t[0]==0,lambda t:t[1]==0)
    if slug=="reinforced_fraction_variance":
        h=p["reinforcement"]
        return variance(paths((r,b),1),lambda t:F(r+h*(t[0]==0),n+h))
    if slug=="prefix_given_sample_majority":return cond(paths((r,b),3),lambda t:t[0]==0,lambda t:t.count(0)>=2)
    if slug=="replacement_three_color_cover":return cond(paths((r,b,int(p["green"])),4,True),lambda t:len(set(t))==3)
    raise ValueError("Unknown reasoning template "+slug)


def sensor_rows(prior,s,f,count):
    rows=[]
    for y,py in bernoulli(prior):
        for readings in it.product((0,1),repeat=count):
            mass=py
            for bit in readings:mass*= (s if y else f) if bit else (1-s if y else 1-f)
            rows.append(((y,readings),mass))
    return rows
def item_rows(prior,s,f):
    single=sensor_rows(prior,s,f,1)
    return [((a[0],b[0],a[1][0],b[1][0]),ma*mb) for a,ma in single for b,mb in single]


def evidence(slug,p):
    a=p.get("prior");s=p.get("sensitivity");f=p.get("false_positive")
    if slug in ("exactly_two_of_three_posterior","unanimous_hidden_sign"):
        rows=sensor_rows(a,s,f,3)
        condition=(lambda t:sum(t[1])==2) if slug.startswith("exactly") else (lambda t:len(set(t[1]))==1)
        return cond(rows,lambda t:t[0]==1,condition)
    if slug=="positive_sensor_correct_given_conflict":return cond(sensor_rows(a,s,f,2),lambda t:t[0]==1,lambda t:sum(t[1])==1)
    if slug=="flipped_majority_channel":
        rows=[((y,int(sum(bits)>=2)^flip),mass*pf) for (y,bits),mass in sensor_rows(a,s,f,3) for flip,pf in bernoulli(p["flip"])]
        return cond(rows,lambda t:t[0]==1,lambda t:t[1]==1)
    if slug=="shared_polarity_fault_posterior":
        rows=[((fault,tuple(bit^fault for bit in bits)),mass*pf) for (_,bits),mass in sensor_rows(a,s,f,2) for fault,pf in bernoulli(p["fault"])]
        return cond(rows,lambda t:t[0]==1,lambda t:t[1]==(1,0))
    if slug=="required_likelihood_ratio":
        target=p["posterior"]
        return solve_linear([[a*(1-target)]],[target*(1-a)])[0]
    if slug=="recover_false_positive":return solve_linear([[1-a]],[p["positive_rate"]-a*s])[0]
    if slug=="negative_predictive_after_positive":return cond(sensor_rows(a,s,f,2),lambda t:t[1][1]==0,lambda t:t[1][0]==1)
    if slug=="two_item_count_given_any_positive":return mean(item_rows(a,s,f),lambda t:t[0]+t[1],lambda t:t[2]+t[3]>=1)
    if slug=="two_items_both_true_given_agreement":return cond(item_rows(a,s,f),lambda t:t[:2]==(1,1),lambda t:t[2]==t[3])
    if slug=="correlated_hidden_parity":
        rows=[]
        for (y,z),mass in zip(it.product((0,1),repeat=2),p["joint"]):
            for bit,pb in bernoulli(s if y!=z else f):rows.append(((y,bit),mass*pb))
        return cond(rows,lambda t:t[0]==1,lambda t:t[1]==1)
    if slug=="three_state_posterior_odds":
        posterior=[a*b for a,b in zip(p["priors"],p["likelihoods"])];total=sum(posterior)
        normalized=[v/total for v in posterior]
        return normalized[2]/normalized[0]
    if slug=="two_report_bayes_factor":
        positive=cond(sensor_rows(1,s,f,2),lambda t:t[1]==(1,0));negative=cond(sensor_rows(0,s,f,2),lambda t:t[1]==(1,0))
        return positive/negative
    if slug=="copied_report_and_direct_test":
        rows=[((y,bits[0]^flip,bits[1]),mass*pf) for (y,bits),mass in sensor_rows(a,s,f,2) for flip,pf in bernoulli(p["flip"])]
        return cond(rows,lambda t:t[0]==1,lambda t:t[1:]==(1,0))
    if slug in ("shared_type_predictive","type_given_discordant_pair"):
        rows=[]
        for kind,pk in bernoulli(p["type_prior"]):
            for (y,bits),mass in sensor_rows(a,s if kind else p["sensitivity_b"],f if kind else p["false_positive_b"],2):rows.append(((kind,bits),pk*mass))
        if slug=="shared_type_predictive":return cond(rows,lambda t:t[1][1]==1,lambda t:t[1][0]==1)
        return cond(rows,lambda t:t[0]==1,lambda t:t[1]==(1,0))
    if slug=="risk_stratum_posterior":
        rows=[((kind,bits[0]),pk*mass) for kind,pk in bernoulli(p["type_prior"]) for (_,bits),mass in sensor_rows(p["high"] if kind else p["low"],s,f,1)]
        return cond(rows,lambda t:t[0]==1,lambda t:t[1]==1)
    if slug=="state_dependent_selection":
        rows=[((y,selected,bits[0]),mass*ps) for (y,bits),mass in sensor_rows(a,s,f,1) for selected,ps in bernoulli(p["select_y1"] if y else p["select_y0"])]
        return cond(rows,lambda t:t[0]==1,lambda t:t[1:]==(1,1))
    if slug=="conditional_decision_loss":return mean(sensor_rows(a,s,f,1),lambda t:p["false_positive_cost"]*(1-t[0]),lambda t:t[1]==(1,))
    if slug=="finite_lot_sensor_truth":
        rows=[]
        for colors,mass in paths((int(p["red"]),int(p["blue"])),2):
            for bits in it.product((0,1),repeat=2):
                likelihood=F(1)
                for color,bit in zip(colors,bits):likelihood*= (s if color==0 else f) if bit else (1-s if color==0 else 1-f)
                rows.append(((colors,bits),mass*likelihood))
        return cond(rows,lambda t:t[0]==(0,0),lambda t:t[1]==(1,1))
    if slug=="pooled_noisy_or_both_true":
        rows=[]
        for y,py in bernoulli(a):
            for z,pz in bernoulli(a):
                for bit,pb in bernoulli(s if y or z else f):rows.append(((y,z,bit),py*pz*pb))
        return cond(rows,lambda t:t[:2]==(1,1),lambda t:t[2]==1)
    if slug=="recover_markov_activation":return solve_linear([[1-a]],[p["final"]-a*(1-p["beta"])])[0]
    if slug in ("posterior_transition_event","two_time_state_equality"):
        rows=[]
        for y,py in bernoulli(a):
            for z,pz in bernoulli(1-p["beta"] if y else p["alpha"]):
                for first,pfirst in bernoulli(s if y else f):
                    for last,plast in bernoulli(s if z else f):rows.append(((y,z,first,last),py*pz*pfirst*plast))
        if slug=="posterior_transition_event":return cond(rows,lambda t:t[0]!=t[1],lambda t:t[3]==1)
        return cond(rows,lambda t:t[0]==t[1],lambda t:t[2:]==(1,1))
    raise ValueError("Unknown evidence template "+slug)


def solve_linear(matrix,right):
    size=len(right);rows=[[fraction(v) for v in row]+[fraction(value)] for row,value in zip(matrix,right)]
    for col in range(size):
        pivot=next((i for i in range(col,size) if rows[i][col]),None)
        if pivot is None:raise ValueError("Constraints do not uniquely determine the answer")
        rows[col],rows[pivot]=rows[pivot],rows[col];scale=rows[col][col];rows[col]=[v/scale for v in rows[col]]
        for i in range(size):
            if i!=col:
                scale=rows[i][col];rows[i]=[a-scale*b for a,b in zip(rows[i],rows[col])]
    return [row[-1] for row in rows]
def root(q):
    a,b=math.isqrt(q.numerator),math.isqrt(q.denominator)
    if a*a!=q.numerator or b*b!=q.denominator:raise ValueError("Nonrational reconstructed root")
    return F(a,b)
def quadratic(a,b,c):
    gap=root(b*b-4*a*c)
    return ((-b-gap)/(2*a),(-b+gap)/(2*a))
def polynomial(coefficients,x):
    value=F(0)
    for coefficient in reversed(coefficients):value=value*x+coefficient
    return value
def remainder(dividend,divisor):
    result=list(dividend)
    while len(result)>=len(divisor):
        scale=result[-1]/divisor[-1];offset=len(result)-len(divisor)
        for i,value in enumerate(divisor):result[offset+i]-=scale*value
        result.pop()
    return result
def determinant(matrix):
    rows=[list(row) for row in matrix];answer=F(1)
    for col in range(len(rows)):
        pivot=next(i for i in range(col,len(rows)) if rows[i][col])
        if col!=pivot:rows[col],rows[pivot]=rows[pivot],rows[col];answer=-answer
        value=rows[col][col];answer*=value
        for i in range(col+1,len(rows)):
            scale=rows[i][col]/value
            rows[i]=[a-scale*b for a,b in zip(rows[i],rows[col])]
    return answer


def algebra(slug,p):
    if slug=="cubic_mixed_invariant":
        x,y=quadratic(F(1),-p["sum"],p["product"])
        return x*x*y+x*y*y
    if slug=="bounded_congruence_solution":
        m,n=int(p["modulus_m"]),int(p["modulus_n"])
        matches=[x for x in range(m*n) if x%m==p["residue_m"] and x%n==p["residue_n"]]
        if len(matches)!=1:raise ValueError("Congruences do not determine a unique bounded integer")
        return F(matches[0])
    if slug=="arithmetic_square_sum":return sum(((p["a"]*j+p["b"])**2 for j in range(int(p["low"]),int(p["high"])+1)),F(0))
    if slug=="quadratic_integral_endpoint":
        length=p["length"];constant=p["constant"]
        coefficient=solve_linear([[length**3/3]],[p["integral"]-constant*length])[0]
        return polynomial([constant,0,coefficient],length)
    if slug=="cyclic_weighted_three_system":return solve_linear([[2,1,0],[0,3,1],[1,0,2]],p["rhs"])[2]
    if slug=="quadratic_vertex_value":
        a,r,s=p["a"],p["root1"],p["root2"];vertex=solve_linear([[2*a]],[a*(r+s)])[0]
        return a*(vertex-r)*(vertex-s)
    if slug=="quadratic_equal_values_constant":return solve_linear([[p["u"],1],[p["v"],1]],[p["value"]-p["a"]*p["u"]**2,p["value"]-p["a"]*p["v"]**2])[1]
    if slug=="cubic_forward_extrapolation":return polynomial(solve_linear([[F(i)**j for j in range(4)] for i in range(4)],p["values"]),4)
    if slug=="linear_divisor_remainder":return remainder([p["d"],p["c"],p["b"],p["a"]],[-p["t"],1])[0]
    if slug=="quadratic_divisor_linear_coefficient":return remainder([F(0),F(0),F(0),F(1)],[-p["b"],-p["a"],1])[1]
    if slug=="partial_fraction_coefficient":return solve_linear([[1,1],[p["b"],p["a"]]],[p["u"],p["v"]])[0]
    if slug=="weighted_geometric_four_terms":
        term=F(1);answer=F(0)
        for j in range(1,5):term*=p["ratio"];answer+=j*term
        return answer
    if slug=="telescoping_reciprocal_sum":return sum((F(1,j*(j+1)) for j in range(int(p["low"]),int(p["high"])+1)),F(0))
    if slug=="piecewise_charge_inverse":
        candidates=(p["total"]/p["low_rate"],(p["total"]-(p["low_rate"]-p["high_rate"])*p["threshold"])/p["high_rate"])
        good=[x for i,x in enumerate(candidates) if x>=0 and ((x<=p["threshold"]) if i==0 else (x>p["threshold"]))]
        if len(good)!=1:raise ValueError("Piecewise inverse is not unique")
        return good[0]
    if slug=="nested_absolute_positive_sum":
        bound=int(abs(p["center"])+p["inner"]+p["outer"]+1)
        roots=[F(x) for x in range(1,bound+1) if abs(abs(x-p["center"])-p["inner"])==p["outer"]]
        # All constants are integers, so the two successive absolute inversions have integer roots.
        return sum(roots,F(0))
    if slug=="affine_fixed_point":return solve_linear([[1-p["a"]]],[p["b"]])[0]
    if slug=="affine_composition_commutator":
        f=lambda t:p["a"]*t+p["b"];g=lambda t:p["c"]*t+p["d"]
        values={f(g(t))-g(f(t)) for t in (0,1,7)}
        if len(values)!=1:raise ValueError("Composition difference depends on input")
        return values.pop()
    if slug=="inverse_matrix_offdiagonal":return solve_linear([[p["a"],p["b"]],[p["c"],p["d"]]],[0,1])[0]
    if slug=="canceled_pole_domain":
        roots=quadratic(F(1),-p["target"],p["a"]*p["target"]-p["a"]**2)
        good=[x for x in set(roots) if x!=p["a"]]
        if len(good)!=1:raise ValueError("Rational equation not uniquely solvable in domain")
        return good[0]
    if slug=="exponent_difference_value":return solve_linear([[p["u"]]],[p["v"]])[0]
    if slug=="rational_asymptote_offset":
        target=p["a"]+p["delta"]
        return solve_linear([[p["a"]-target]],[target*p["d"]-p["b"]])[0]
    if slug=="mean_after_removal_inverse":return solve_linear([[p["removed_count"]]],[p["n"]*p["old_mean"]-(p["n"]-p["removed_count"])*p["new_mean"]])[0]
    if slug=="triple_intersection_inverse":
        triple=p["union"]-sum(p["singles"])+sum(p["pairs"])
        ab,ac,bc=p["pairs"];a,b,c=p["singles"]
        atoms=[triple,ab-triple,ac-triple,bc-triple,a-ab-ac+triple,b-ab-bc+triple,c-ac-bc+triple]
        if min(atoms)<0 or sum(atoms)!=p["union"]:raise ValueError("Inconsistent Venn constraints")
        return triple
    if slug=="three_by_three_determinant":return determinant(p["matrix"])
    raise ValueError("Unknown algebra template "+slug)


class Q:
    """Rational SI quantity; dimensions are length, mass, time, temperature, A, B."""
    def __init__(self,value,dimensions=(0,0,0,0,0,0)):self.value=fraction(value);self.dimensions=dimensions
    def __add__(self,other):
        if self.dimensions!=other.dimensions:raise ValueError("Incompatible dimensions in sum")
        return Q(self.value+other.value,self.dimensions)
    def __sub__(self,other):return self+Q(-other.value,other.dimensions)
    def __mul__(self,other):
        other=other if isinstance(other,Q) else Q(other)
        return Q(self.value*other.value,tuple(a+b for a,b in zip(self.dimensions,other.dimensions)))
    def __truediv__(self,other):
        other=other if isinstance(other,Q) else Q(other)
        return Q(self.value/other.value,tuple(a-b for a,b in zip(self.dimensions,other.dimensions)))
    def __pow__(self,power):return Q(self.value**power,tuple(a*power for a in self.dimensions))
    def in_unit(self,unit):
        result=self/unit
        if any(result.dimensions):raise ValueError("Output dimensions disagree with requested unit")
        return result.value

M=Q(1,(1,0,0,0,0,0));KG=Q(1,(0,1,0,0,0,0));SEC=Q(1,(0,0,1,0,0,0));KELVIN=Q(1,(0,0,0,1,0,0))
CM=M/100;MM=M/1000;GRAM=KG/1000;LITRE=M**3/1000;MINUTE=SEC*60;HOUR=SEC*3600;DAY=HOUR*24
NEWTON=KG*M/SEC**2;JOULE=NEWTON*M;WATT=JOULE/SEC;AUNIT=Q(1,(0,0,0,0,1,0));BUNIT=Q(1,(0,0,0,0,0,1))


def units(slug,p):
    # Every input is converted to SI before conservation/scaling is applied.
    if slug=="belt_linear_speed":return ((CM*p["diameter_cm"]*F(314,100))*(Q(p["rpm"])/MINUTE)).in_unit(M/SEC)
    if slug=="hydraulic_output_stroke":return ((CM**2*p["area1_cm2"])*(CM*p["stroke1_cm"])/(CM**2*p["area2_cm2"])).in_unit(CM)
    if slug=="centrifugal_force_ratio":
        force1=KG*(CM*p["r1"])*(Q(p["n1"])/MINUTE)**2;force2=KG*(CM*p["r2"])*(Q(p["n2"])/MINUTE)**2
        return (force2/force1).in_unit(Q(1))
    if slug=="series_spring_extension":return ((NEWTON*p["force_n"])/(NEWTON/M*p["k1_npm"])+(NEWTON*p["force_n"])/(NEWTON/M*p["k2_npm"])).in_unit(CM)
    if slug=="flywheel_energy_removed":
        inertia=(JOULE*p["initial_j"])/(Q(p["speed1"])/SEC)**2
        return (JOULE*p["initial_j"]-inertia*(Q(p["speed2"])/SEC)**2).in_unit(JOULE)
    if slug=="thermal_gap_closure":return ((M*p["l1_m"])*(Q(p["alpha"])/KELVIN)*(KELVIN*p["delta_c"])+(M*p["l2_m"])*(Q(p["beta"])/KELVIN)*(KELVIN*p["delta_c"])).in_unit(MM)
    if slug=="ice_melt_equilibrium":
        heat=JOULE*1000/KG/KELVIN*p["heat"];latent=JOULE*1000/KG*p["latent"]
        available=(KG*p["water_kg"])*heat*(KELVIN*p["water_c"])-(KG*p["ice_kg"])*latent
        if available.value<0:raise ValueError("Not all ice melts")
        return (available/((KG*(p["water_kg"]+p["ice_kg"]))*heat)).in_unit(KELVIN)
    if slug=="mixed_absolute_humidity":
        water=(M**3*p["volume1"])*(GRAM/M**3*p["concentration1"])+(M**3*p["volume2"])*(GRAM/M**3*p["concentration2"])
        return (water/(M**3*(p["volume1"]+p["volume2"]))).in_unit(GRAM/M**3)
    if slug=="pipe_area_velocity":
        flow=(M/SEC*p["speed1"])*(CM*p["diameter1"])**2
        return (flow/(CM*p["diameter2"])**2).in_unit(M/SEC)
    if slug=="evaporating_reservoir_fill":
        net=LITRE/HOUR*p["inflow_lph"]-(M**2*p["area_m2"])*(MM/HOUR*p["evap_mmph"])
        if net.value<=0:raise ValueError("Reservoir never fills")
        return ((LITRE*p["target_l"])/net).in_unit(HOUR)
    if slug=="continuous_dosing_yield":return ((LITRE/MINUTE*p["flow_lpm"])*(GRAM/1000/LITRE*p["target_mgpl"])/p["yield"]).in_unit(GRAM/HOUR)
    if slug=="evaporation_target_concentration":
        solute=LITRE*p["volume"]*p["initial"];target=solute/p["final"]
        return ((LITRE*p["volume"]-target)/(LITRE/HOUR*p["rate"])).in_unit(HOUR)
    if slug=="radiative_power_ratio":
        constant=WATT/KELVIN**4
        return ((constant*(KELVIN*p["temperature2_k"])**4)/(constant*(KELVIN*p["temperature1_k"])**4)).in_unit(Q(1))
    if slug=="thin_lens_object_distance":
        reciprocal=Q(1)/(CM*p["focal_cm"])-Q(1)/(CM*p["image_cm"])
        return (Q(1)/reciprocal).in_unit(CM)
    if slug=="optical_two_material_time":
        vacuum_speed=M/SEC*300000000
        time=(CM*p["length1_cm"])/(vacuum_speed/p["index1"])+(CM*p["length2_cm"])/(vacuum_speed/p["index2"])
        return time.in_unit(SEC/1000000000)
    if slug=="pulsed_peak_power":
        cycle_energy=(WATT*p["average_w"])*(SEC*(p["on_s"]+p["off_s"]))
        return (cycle_energy/(SEC*p["on_s"])).in_unit(WATT)
    if slug=="compressed_transfer_time":
        bits=Q(p["size_mb"]*1000000)*p["compression"]*(1+p["overhead"])*8
        return (bits/(Q(p["link_mbps"]*1000000)/SEC)).in_unit(SEC)
    if slug=="relative_clock_drift":return ((SEC*p["offset_s"])/(SEC/DAY*(p["gain_spd"]+p["loss_spd"]))).in_unit(HOUR)
    if slug=="currency_round_trip_fees":
        received=(AUNIT*p["amount_a"])*(BUNIT/AUNIT*p["rate_b_per_a"])*(1-p["fee"])
        return (received*(AUNIT/BUNIT*p["rate_a_per_b"])*(1-p["fee"])).in_unit(AUNIT)
    if slug=="payload_dependent_fuel":
        base=LITRE/(M*1000)*p["base_lpkm"];extra=LITRE/(M*1000)/KG*p["extra_lpkmkg"]
        return ((M*1000*p["distance1"])*(base+extra*(KG*p["payload_kg"]))+(M*1000*p["distance2"])*base).in_unit(LITRE)
    if slug=="orbital_squared_period_ratio":
        constant=SEC**2/M**3
        return ((constant*(M*p["radius2"])**3)/(constant*(M*p["radius1"])**3)).in_unit(Q(1))
    if slug=="wave_beat_period":return (Q(1)/(Q(p["hz2"])/SEC-Q(p["hz1"])/SEC)).in_unit(SEC/1000)
    if slug=="diffusion_length_time":
        coefficient=(SEC*p["old_seconds"])/(MM*p["length1_mm"])**2
        return (coefficient*(MM*p["length2_mm"])**2).in_unit(MINUTE)
    if slug=="sheet_purchase_with_waste":
        finished=(CM*p["length_cm"])*(CM*p["width_cm"])*(CM*p["thickness_cm"])*(GRAM/CM**3*p["density_gpcm3"])
        return (finished/(1-p["waste"])).in_unit(KG)
    raise ValueError("Unknown unit template "+slug)


DERIVERS={"reasoning":reasoning,"evidence":evidence,"algebra":algebra,"units":units}
METHODS={"reasoning":"Enumerate finite color paths, label subsets, or full color orderings; compute normalized conditional masses and moments.",
         "evidence":"Enumerate normalized joint hidden states, sensor readings, channels and transition events; solve inverse marginal constraints separately.",
         "algebra":"Recover exact roots or solve constraints by rational Gaussian elimination, polynomial division, exhaustive integer-root checks or independent evaluation.",
         "units":"Convert each input to rational SI quantities; enforce dimension compatibility and conservation/scaling before converting the requested output unit."}
def derive(task):
    if type(task["probability"]) is not bool:raise ValueError("Probability flag must be boolean")
    if task["parameters"]!=task["generator_params"]:raise ValueError("Semantic parameter aliases differ")
    return fraction(DERIVERS[task["family"]](task["template_id"],params(task)))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def audit():
    # Importing only the unchanged bounded calculator here cannot construct a semantic answer.
    sys.path.insert(0,str(ROOT))
    from calculator import evaluate_expression
    manifest=json.loads(BANK.read_text(encoding="utf-8"));tasks=manifest["tasks"]
    if len(tasks)!=192 or len({t["group_id"] for t in tasks})!=96:raise ValueError("Wrong planned bank size")
    independent_mismatches=[];witness_mismatches=[];reviewed=[]
    for task in tasks:
        value=derive(task)
        if value!=fraction(task["gold_fraction"]):independent_mismatches.append(task["id"])
        if evaluate_expression(task["witness_expression"])!=value:witness_mismatches.append(task["id"])
        if task["probability"] and not 0<=value<=1:raise ValueError("Probability flag/reference disagreement")
        if task["variant_index"]==1:
            reviewed.append({"group_id":task["group_id"],"family":task["family"],"template_id":task["template_id"],
                             "independent_method":METHODS[task["family"]],"novelty_class":task["novelty_class"],
                             "independent_novelty_review":"A new declared dependency/query shape with both variants in one group; related prior shapes are explicitly labeled. This is not proof of mathematical independence."})
    if independent_mismatches:raise ValueError("Independent reference mismatch: "+str(independent_mismatches))
    if witness_mismatches:raise ValueError("Calculator witness mismatch: "+str(witness_mismatches))
    prior=[];inputs={str(BANK.relative_to(ROOT)).replace('\\','/'):sha(BANK)}
    for name in PRIOR_NAMES:
        path=ROOT/"config"/name;document=json.loads(path.read_text(encoding="utf-8"));prior.extend(document.get("tasks",[]));inputs["config/"+name]=sha(path)
    for path in (Path(__file__),ROOT/"experiments/three_arm_study/bank.py",ROOT/"calculator.py"):
        inputs[str(path.relative_to(ROOT)).replace('\\','/')]=sha(path)
    duplicate_prompts=len({t["prompt"] for t in tasks}&{t.get("prompt") for t in prior})
    reused_groups=len({t["group_id"] for t in tasks}&{t.get("group_id") for t in prior})
    if duplicate_prompts or reused_groups:raise ValueError("Prior prompt/group reused")
    return {"schema_version":1,"manifest_id":manifest["manifest_id"],"questions":192,"groups":96,"model_calls":0,
            "independent_reference_mismatches":0,"calculator_witness_mismatches":0,"input_sha256":inputs,
            "calculator_witness_bounds":{"maximum_expression_characters":max(len(t["witness_expression"]) for t in tasks),
                                         "maximum_ast_nodes":max(len(list(ast.walk(ast.parse(t["witness_expression"],mode="eval")))) for t in tasks),
                                         "unchanged_limits":{"expression_characters":1000,"ast_nodes":200,"depth":40}},
            "maximum_question_characters":max(len(t["prompt"]) for t in tasks),
            "prior_prompt_duplicates":duplicate_prompts,"reused_prior_group_ids":reused_groups,
            "novelty_group_counts":dict(Counter(t["novelty_class"] for t in tasks if t["variant_index"]==1)),
            "novelty_scope":manifest["source"]["novelty_scope"],"reviewed_groups":reviewed,
            "semantic_binding":"The frozen input_sha256 binds complete prompts, semantic parameters, flags, aliases and witnesses. Independent derivations use parameters only; bank validation separately binds prompts to deterministic construction. Read-only human review examines wording and conditional information sets."}
def json_bytes(value):return (json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);choice=parser.add_mutually_exclusive_group(required=True);choice.add_argument("--write",action="store_true");choice.add_argument("--check",action="store_true");args=parser.parse_args(argv)
    try:
        report=audit();data=json_bytes(report)
        if args.write:
            if OUTPUT.exists():raise ValueError("Refusing to overwrite frozen independent audit")
            OUTPUT.write_bytes(data)
        elif OUTPUT.read_bytes()!=data:raise ValueError("Frozen independent audit or bound inputs changed")
        print(json.dumps({"status":"verified" if args.check else "created","questions":192,"groups":96,"independent_reference_mismatches":0,"calculator_witness_mismatches":0,"model_calls":0}));return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print(f"Three-arm independent audit failed: {exc}",file=sys.stderr);return 1
if __name__=="__main__":raise SystemExit(main())
