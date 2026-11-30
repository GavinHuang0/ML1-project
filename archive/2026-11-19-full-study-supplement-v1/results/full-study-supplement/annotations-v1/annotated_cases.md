# Saved-error and revision annotations

Reviewed 20 questions / structural groups and 700 unique saved replies; 60 records receive detailed annotations.

One first-ID question per test group; within-panel examples deliberately include errors, transitions and correct contrasts. This is assistant-assisted qualitative review, not an unbiased error-rate estimate or an independent human grading study. Original exact numerical scores remain unchanged.

## All-test transitions (separate from qualitative sample)

| Branch | Round | Correct → incorrect | Incorrect → correct |
| --- | ---: | ---: | ---: |
| communication | 1 | 10 | 19 |
| communication | 2 | 12 | 20 |
| communication | 3 | 10 | 13 |
| self_revision | 1 | 13 | 14 |
| self_revision | 2 | 12 | 11 |
| self_revision | 3 | 15 | 9 |

Exact previous-peer value matches are recorded separately; matching does not establish causation.

## full-v1-algebra-test-01

Solve x/7+4 = (32/7) for x. Return an unevaluated arithmetic expression for x in expression.

Exact reference: `4`. Valid illustrative formulation: `7*((32/7)-4)`.

Subtract 4 to obtain x/7=(32-28)/7; multiply by 7. Substitution gives 4/7+4=32/7.

- communication: The initially wrong agent 0 recovers in round 1, while agent 4 replaces a correct answer with -12. Later replies repeat subtraction or omit the final factor 7; only agent 2 is correct in round 3. Some explanations still describe the correct inverse operations while their expressions differ.
- self_revision: Correctness deteriorates through extra division, multiplication, or offsets added after x has already been isolated. Agent 3 recovers in round 2 and loses correctness again in round 3; no round-3 answer is exact.

### shared_initial, R0, agent 0, call 100

Source: `phases/test/answers.jsonl`, line 101; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: To isolate x, first subtract 4 from both sides of the equation. Then, multiply both sides by 7 to eliminate the fraction.
- Saved expression: `7*(16/7 - 4)` → `-12`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, transcription_or_operator_error; confidence: high.
- Observable evidence: The original right side is 32/7. The explanation correctly says subtract 4 and multiply by 7, but the expression uses 16/7, giving -12 rather than 4.
- Mechanism hypothesis: A visible numeric substitution from 32 to 16 is consistent with a transcription error; its origin is unobserved.
- Proposed fix: Copy given constants into a source ledger and substitute the candidate back into x/7+4=32/7.
- Illustrative corrected expression: `7*((32/7)-4)`.
- Limit: The text supports the changed numeral, not a claim about why it changed.

### communication, R1, agent 4, call 809

Source: `phases/test/answers.jsonl`, line 810; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: Isolate x by subtracting 4 from both sides of the equation and then multiplying both sides by 7.
- Saved expression: `7*(16/7 - 4)` → `-12`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, transcription_or_operator_error; confidence: high.
- Observable evidence: Previous call 104 was 7*(32/7-4)=4. This revision changes 32 to 16 and returns -12; its explanation still states the correct inverse operations. The snapshot contains three correct peers and one peer with the same 16/7 expression.
- Mechanism hypothesis: Exposure to the wrong peer expression is one possible influence, but matching text is not causal proof of copying.
- Proposed fix: Preserve given 32, compare revised constants against the original, and reject a candidate failing substitution.
- Illustrative corrected expression: `7*((32/7)-4)`.
- Limit: The peer expression was visible; the internal reason for choosing it is unknown.

### self_revision, R1, agent 3, call 807

Source: `phases/test/answers.jsonl`, line 808; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: Solve for x by multiplying both sides by 7 and then dividing both sides by 32/7.
- Saved expression: `(32/7)*7*(7/32 - 4)` → `-121`; eligible=True, exact correct=False.
- Labels: harmful_revision, conceptual_setup_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: Previous call 103 returns 4. The revision introduces division by the right-side value 32/7 in prose; its actual expression contains 7/32 inside a subtraction and evaluates to -121. Neither is the inverse of the x coefficient 1/7.
- Mechanism hypothesis: The observable extra inverse operation is consistent with continuing to solve after x was already isolated.
- Proposed fix: Identify the coefficient 1/7 once, subtract 4, multiply by 7 once, then verify by substitution.
- Illustrative corrected expression: `7*((32/7)-4)`.
- Limit: The role of the reciprocal inside the expression cannot be recovered uniquely from the short explanation.

## full-v1-algebra-test-03

Solve 6*x/8+7 = (107/8) for x. Return an unevaluated arithmetic expression for x in expression.

Exact reference: `17/2`. Valid illustrative formulation: `((107/8)-7)*8/6`.

Subtract 7=56/8 to get (6/8)x=51/8, then multiply by 8/6. The result 17/2 substitutes back to 107/8.

- communication: Correct initial agent 0 changes to 51 in round 1, despite another correct peer. Correct and incorrect inverse factors coexist thereafter; round-3 agents 0 and 1 return 17/2, while agents 2 and 3 use the false reciprocal 1/3 and agent 4 repeats an extra 8/6.
- self_revision: Agent 4 divides an already solved expression by 17/2, producing 1. Agent 0 retains an exact expression through round 2 but changes it to 34 in round 3. Agent 3 reaches the exact result at round 3 with cancelling surplus factors.

### shared_initial, R0, agent 1, call 111

Source: `phases/test/answers.jsonl`, line 112; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: To isolate x, first subtract 7 from both sides and then multiply both sides by 8/6.
- Saved expression: `6 * (7 - 107/8) / 8` → `-153/32`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Subtracting 7 from 107/8 and multiplying by 8/6 yields 17/2. The submitted expression instead reverses the difference to 7-107/8 and multiplies by 6/8, yielding -153/32.
- Mechanism hypothesis: The text shows correct inverse operations but the executable signs and factor do not implement them; transcription versus conceptual selection is not identifiable.
- Proposed fix: Translate the stated steps literally as ((107/8)-7)*8/6 and substitute back.
- Illustrative corrected expression: `((107/8)-7)*8/6`.
- Limit: Do not infer that the explanation is a faithful account of hidden computation.

### communication, R1, agent 0, call 861

Source: `phases/test/answers.jsonl`, line 862; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: To isolate x, subtract 7 from both sides and then multiply both sides by 8/6.
- Saved expression: `6*(8/6)*((107/8)-7)` → `51`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Previous call 110 correctly returns (107-56)/6=17/2. This expression adds a factor 6 to the inverse-coefficient formula and returns 51. Prose still says only subtract 7 then multiply by 8/6. A peer supplies exactly this wrong expression.
- Mechanism hypothesis: An unverified expression in the snapshot may have influenced the revision; the extra factor is observable independently of that hypothesis.
- Proposed fix: Compare equivalent inverse forms before revision and verify the candidate in 6*x/8+7=107/8.
- Illustrative corrected expression: `((107/8)-7)*8/6`.
- Limit: Exact peer-expression overlap does not establish causal adoption.

### self_revision, R1, agent 4, call 868

Source: `phases/test/answers.jsonl`, line 869; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: To solve for x, first multiply both sides by 8/6 and then divide both sides by 17/2.
- Saved expression: `((107/8)-7)*8/6 / (17/2)` → `1`; eligible=True, exact correct=False.
- Labels: harmful_revision, conceptual_setup_error; confidence: high.
- Observable evidence: Previous call 114 is already 17/2. The revision explicitly divides the isolated result by 17/2 and consequently returns 1; the prompt asks for x, not a normalized ratio of x to itself.
- Mechanism hypothesis: The extra normalization is consistent with treating a completed solution as an intermediate equation needing another division.
- Proposed fix: Stop when the arithmetic expression isolates x and substitution verifies it; remove the division by 17/2.
- Illustrative corrected expression: `((107/8)-7)*8/6`.
- Limit: This interpretation is supported by the explicit instruction in the explanation, not by hidden reasoning.

## full-v1-algebra-test-05

A booth sells 25 tickets: x adult tickets at 10 dollars each and the rest child tickets at 2 dollars each. Total receipts are 130 dollars. Find x. Return an unevaluated arithmetic expression for x in expression.

Exact reference: `10`. Valid illustrative formulation: `(130-2*25)/(10-2)`.

All-child receipts are 2*25=50. Replacing one child ticket with an adult adds 10-2=8 dollars, so the adult count is (130-50)/8=10.

- communication: The panel has no correct initial expression. Several explanations derive x=10 accurately while submitted expressions evaluate to 6, 60, or 135. Repetition of prose and expressions does not repair the executable answer; every communication revision is wrong.
- self_revision: Agent 1 obtains literal 10 in round 1, then loses eligibility in round 2 through implicit multiplication 2(25-10). Other trajectories retain or expand expressions unrelated to the isolated count. The sole exact recovery is not preserved.

### shared_initial, R0, agent 0, call 120

Source: `phases/test/answers.jsonl`, line 121; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: Let's say the number of child tickets is 25 - x, since there are 25 tickets in total. The total receipts from child tickets are 2(25 - x). The total receipts from adult tickets are 10x. We can set up an equation to represent the situation: 2(25 - x) + 10x = 130.
- Saved expression: `2*(25 - 0)*1 + 10*0*1` → `50`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation correctly sets 2*(25-x)+10*x=130. The expression substitutes 0 for x and evaluates the receipt side to 50; it never uses receipts 130 to isolate the adult-ticket count 10.
- Mechanism hypothesis: The numeric-only delivery requirement may be associated with replacing an unknown by a placeholder, but the saved reply does not identify the reason for 0.
- Proposed fix: Derive the isolated count (130-2*25)/(10-2); check both total tickets and receipts.
- Illustrative corrected expression: `(130-2*25)/(10-2)`.
- Limit: A correct verbal equation alone is insufficient, and the intended numeric construction is ambiguous.

### communication, R1, agent 0, call 921

Source: `phases/test/answers.jsonl`, line 922; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision exists; first round-1 response by agent_id has an observable explanation-expression mismatch.
- Saved explanation: The problem can be represented by the equation 2(25 - x) + 10x = 130. This equation represents the total receipts from adult tickets and child tickets. To solve for x, we can start by distributing the 2 to the terms inside the parentheses: 50 - 2x + 10x = 130. Then, we can combine like terms: 50 + 8x = 130. Subtracting 50 from both sides gives us 8x = 80. Finally, dividing both sides by 8 gives us x = 10.
- Saved expression: `50 - 2*0 + 8*10/8` → `60`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation derives 8*x=80 and x=10. The expression 50-2*0+8*10/8 equals 60, retaining the baseline receipt 50 rather than returning the isolated count. Its previous expression returned 50, so this is wrong-to-wrong, not a harmful correctness transition.
- Mechanism hypothesis: The expression may combine a receipt-side term with a solved count instead of translating the final equation; the exact transformation is unobserved.
- Proposed fix: Use (130-50)/8 with parentheses around the subtraction and verify adult and child receipts.
- Illustrative corrected expression: `(130-2*25)/(10-2)`.
- Limit: There is no correct communication predecessor in this panel, so this illustrates persistent mismatch rather than loss of correctness.

### self_revision, R2, agent 1, call 932

Source: `phases/test/answers.jsonl`, line 933; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: Set up an equation based on the given information: 10x + 2(25-x) = 130. Solve for x by combining like terms and isolating the variable.
- Saved expression: `8*10/8*2(25-10)/8 + 50/8` → `None`; eligible=False, exact correct=False.
- Labels: harmful_revision, delivery_or_expression_syntax_failure, explanation_expression_mismatch; confidence: high.
- Observable evidence: Previous call 923 is eligible and exact with expression 10. The new expression contains implicit multiplication 2(25-10), which the arithmetic-only calculator rejects as unsupported call syntax; computed_fraction is null. Its prose still describes isolating x.
- Mechanism hypothesis: A notation convention from algebra may have entered the restricted executable expression; the saved text establishes the syntax conflict.
- Proposed fix: Rebuild the isolated expression (130-2*25)/(10-2), require explicit multiplication, and parse the candidate before submission.
- Illustrative corrected expression: `(130-2*25)/(10-2)`.
- Limit: Adding a missing asterisk alone would not establish mathematical correctness of the surrounding expression.

## full-v1-algebra-test-07

An original price of x dollars receives a discount of 3/10 of the current price, then a second discount of 1/5 of the reduced price. The final price is 1456/25 dollars. Find x. Return an unevaluated arithmetic expression for x in expression.

Exact reference: `104`. Valid illustrative formulation: `(1456/25)/((1-3/10)*(1-1/5))`.

The remaining fractions are 7/10 and 4/5, whose product is 14/25. Divide the final price 1456/25 by 14/25 to get 104.

- communication: No saved response is correct. Long repeated or unbalanced expressions coexist initially with eligible but unrelated formulas. Revisions increasingly repeat the erroneous prose identity (7/10)*(4/5)=28/25 and produce 1456, 52, 1300, or 1/52; eligibility alone does not establish correctness.
- self_revision: No saved response is correct. Agents 0 and 3 retain long calculator-failing expressions, agent 2 acquires an unmatched parenthesis, and agent 4 eventually solves the wrong coefficient 28/25 to obtain 52. This separates delivery failures from an observable false coefficient.

### shared_initial, R0, agent 1, call 131

Source: `phases/test/answers.jsonl`, line 132; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: Set up an equation to represent the discounts and solve for x. The original price is x, the first discount is 3/10, and the second discount is 1/5. The final price is 1456/25 dollars. We need to find the value of x.
- Saved expression: `((10/3)*(10/8)*25/1456)*1/25*(100/3)*(100/8)*25/1456` → `390625/19079424`; eligible=True, exact correct=False.
- Labels: ambiguous_formulation_error; confidence: medium.
- Observable evidence: The task requires dividing final price 1456/25 by retained fraction (7/10)*(4/5)=14/25. The submitted product repeatedly uses 25/1456 and factors 10/3, 100/3, and 100/8; its exact value 390625/19079424 differs from 104. The explanation names discounts without an invertible formula.
- Mechanism hypothesis: The formula is too underexplained to distinguish an inverse-discount misconception from an expression-generation failure.
- Proposed fix: First construct the forward multiplier (1-3/10)*(1-1/5), then divide the given final price by it.
- Illustrative corrected expression: `(1456/25)/((1-3/10)*(1-1/5))`.
- Limit: Agent 0 is ineligible; agent 1 is the first eligible wrong initial by the prespecified ordering.

### communication, R1, agent 0, call 981

Source: `phases/test/answers.jsonl`, line 982; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision exists; first round-1 response by agent_id has a persistent delivery failure and explanation-expression mismatch.
- Saved explanation: The final price is the result of two discounts applied to the original price x. First, 3/10 of x is subtracted, then 1/5 of the remaining price is subtracted. This process can be represented as x - (3/10)x - (1/5)(x - (3/10)x). Simplifying this expression will yield the original price x.
- Saved expression: `((10/3)*5/2)*5/2 * 5/2 * 25/4 * 25/100 * 2 * 10 * 5 * 5 * 10 * 2 * 5 * 25 * 5 * 10 * 25 * 10 * 5 * 25 * 5 * 10 * 2 * 25/4 * 25/100 * 2 * 10 * 5 * 25 * 5 * 5 * 10 * 10 * 10 * 10 * 2 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5` → `None`; eligible=False, exact correct=False.
- Labels: delivery_or_expression_syntax_failure, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The expression is a long repeated product, omits the given final-price numerator 1456, and exceeds the calculator 200-node bound. It yields no fraction; the explanation describes a forward discounted price but claims simplifying it finds the original x. Previous call 130 also failed the calculator.
- Mechanism hypothesis: The visible repetition is consistent with generation failing to terminate a useful formula, but the reason for repetition is unobserved.
- Proposed fix: Replace the product chain with (1456/25)/((1-3/10)*(1-1/5)) and validate syntax and node bounds.
- Illustrative corrected expression: `(1456/25)/((1-3/10)*(1-1/5))`.
- Limit: This is persistent ineligibility, not a correct-to-incorrect transition; do not attribute it to peers from similarity alone.

### self_revision, R1, agent 0, call 980

Source: `phases/test/answers.jsonl`, line 981; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision exists; first round-1 response by agent_id has a persistent delivery failure and explanation-expression mismatch.
- Saved explanation: The original price x undergoes two discounts: 3/10 of x is subtracted, then 1/5 of the remaining price is subtracted. This process can be represented as x - (3/10)x - (1/5)(x - (3/10)x). We can simplify this expression to find the original price x.
- Saved expression: `((10/3)*5/2)*5/2 * 5/2 * 25/4 * 25/100 * 2 * 10 * 5 * 5 * 10 * 2 * 5 * 25 * 5 * 10 * 25 * 10 * 5 * 25 * 5 * 10 * 2 * 25/4 * 25/100 * 2 * 10 * 5 * 25 * 5 * 5 * 10 * 10 * 10 * 10 * 2 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 25 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 25 * 5 * 25 * 10 * 5 * 5 * 5 * 10 * 5 * 5 * 10 * 5 * 5 * 10 * 5 * 5 * 5 * 5 * 5 * 10 * 5 * 5 * 5 * 10 * 5 * 5 * 10 * 5 * 5 * 10 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5 * 5` → `None`; eligible=False, exact correct=False.
- Labels: delivery_or_expression_syntax_failure, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The saved expression repeats many numeric factors and is rejected for exceeding the calculator 200-node bound. It does not contain the given final price 1456/25. Prose describes applying discounts to x, while the requested output is the original price. Previous call 130 was also ineligible.
- Mechanism hypothesis: Self revision preserves the unusable product chain; the record does not show whether the model recognized the calculator limitation.
- Proposed fix: Derive a short inverse multiplier from the original question and use (1456/25)/((1-3/10)*(1-1/5)).
- Illustrative corrected expression: `(1456/25)/((1-3/10)*(1-1/5))`.
- Limit: No correct self-revision answer exists here; this example cannot show a harmful correctness transition.

## full-v1-algebra-test-09

Solve 3*(x+1) = 3*(11-x) for x. Return an unevaluated arithmetic expression for x in expression.

Exact reference: `5`. Valid illustrative formulation: `(3*11-3*1)/(3+3)`.

Expanding gives 3x+3=33-3x; therefore 6x=30 and x=5. Alternatively cancel the common 3 to obtain x+1=11-x.

- communication: All initial expressions are wrong, although agent 0 correctly derives x=5 in prose. Agents 3 and 4 recover in round 2. Agent 3 preserves 30/6, while agent 4 changes an exact expression to 11/2 in round 3 despite again describing x=5.
- self_revision: Agents 3 and 4 reach literal 5 in round 2. Agent 3 preserves it; agent 4 changes it to 20 while retaining the same correct derivation. Other agents introduce additional affine manipulations that do not preserve the original equation.

### shared_initial, R0, agent 0, call 140

Source: `phases/test/answers.jsonl`, line 141; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: To solve the equation, start by distributing the 3 to both terms inside the parentheses: 3x + 3 = 33 - 3x. Then, combine like terms: 6x = 30. Finally, divide both sides by 6: x = 5.
- Saved expression: `6*(5 - 0)` → `30`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation correctly expands to 6*x=30, divides by 6, and states x=5. The expression 6*(5-0) returns 30, the unsolved equation right side, rather than 5.
- Mechanism hypothesis: The final factor 6 is consistent with a solution-to-expression translation failure; an intended intermediate quantity is not observable.
- Proposed fix: Return (3*11-3*1)/(3+3) and substitute x=5 into both sides.
- Illustrative corrected expression: `(3*11-3*1)/(3+3)`.
- Limit: The correct prose prevents confidently labeling this as a conceptual failure to solve the equation.

### communication, R3, agent 4, call 1069

Source: `phases/test/answers.jsonl`, line 1070; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: To solve for x, distribute the 3 on both sides of the equation, combine like terms, and isolate x. The correct solution involves distributing the 3 to both terms inside the parentheses and then simplifying the equation. After distributing, the equation becomes 3x + 3 = 33 - 3x. Combining like terms, we get 6x = 30. Dividing both sides by 6, we find x = 5.
- Saved expression: `((3*11 - 3*(-1 + 3)*(-1))/6)/1 - 1` → `11/2`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Previous call 1058 returns 5. The revision again says 6*x=30 and x=5, but its expression has numerator 3*11-3*(-1+3)*(-1)=39, then divides by 6 and subtracts 1, returning 11/2.
- Mechanism hypothesis: Changing an already valid expression without maintaining affine equivalence may explain the mismatch; the exact intention of the nested factors is unknown.
- Proposed fix: Keep the verified 30/6 or reconstruct (3*11-3*1)/(3+3), then compare the two equation sides.
- Illustrative corrected expression: `(3*11-3*1)/(3+3)`.
- Limit: Do not infer a specific peer cause from exposure to several different expressions.

### self_revision, R3, agent 4, call 1068

Source: `phases/test/answers.jsonl`, line 1069; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: To solve for x, start by distributing the 3 on both sides of the equation, then combine like terms and isolate x. Distribute 3 on both sides: 3x + 3 = 33 - 3x. Combine like terms: 6x + 3 = 33. Subtract 3 from both sides: 6x = 30. Divide both sides by 6: x = 5.
- Saved expression: `6*(-1 + 11)/3` → `20`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Previous call 1059 is literal 5. The explanation still derives x=5, but 6*(-1+11)/3 evaluates to 20, four times the correct answer. The unnecessary factors do not match the stated final division of 30 by 6.
- Mechanism hypothesis: An unverified rescaling after a completed solution is consistent with this transition, but its mental origin is not identifiable.
- Proposed fix: Preserve a verified expression or rebuild (3*11-3*1)/(3+3); check equality of the original sides.
- Illustrative corrected expression: `(3*11-3*1)/(3+3)`.
- Limit: The observable error is the submitted arithmetic, not an established failure of the verbal derivation.

## full-v1-evidence-test-01

A hidden state Y is either 0 or 1. The prior probability P(Y=1) is 1/5; P(Y=0) is its complement. Distinct sensor source IDs are conditionally independent given Y. Reliability r means P(observation=Y | Y)=r for either state. A repeated source ID repeats the SAME observation and must be counted only once.
S1: observation=1, reliability=3/5
S2: observation=1, reliability=7/10
What is P(Y=1 | all the listed observations)?

Exact reference: `7/15`. Valid illustrative formulation: `((1/5)*(3/5)*(7/10))/(((1/5)*(3/5)*(7/10))+((4/5)*(2/5)*(3/10)))`.

Both distinct sources report 1. The Y=1 joint weight is (1/5)*(3/5)*(7/10)=21/250; the Y=0 weight is (4/5)*(2/5)*(3/10)=24/250. Normalize the first weight by their sum to get 7/15.

- communication: The sole correct initial agent 0 becomes wrong at round 1 by adding a third denominator term, while initially wrong agents 1 and 4 become correct. Correct counts rise from one initially to two at round 1 and three at rounds 2 and 3. Agent 0 retains its incorrect 7/27 through round 3 despite correct preceding peers.
- self_revision: Only agent 0 stays correct throughout. Other agents keep missing normalization, alter likelihoods, or confuse equal observation values with repeated source IDs. Agent 1 produces 21/10 at rounds 1 and 2; agent 3 has invalid expression syntax at round 2.

### shared_initial, R0, agent 1, call 51

Source: `phases/test/answers.jsonl`, line 52; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: The problem involves finding the posterior probability of the hidden state Y given multiple observations from distinct sensor sources. The observations are conditionally independent given Y, and the reliability of each source is known. We can use Bayes' theorem to update the prior probabilities of Y given the new observations.
- Saved expression: `(4/5)*(3/5)*(7/10)/(4/5)*(3/5)*(7/10)*(1/5)` → `441/12500`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, ambiguous_formulation_error; confidence: medium.
- Observable evidence: The expression (4/5)*(3/5)*(7/10)/(4/5)*(3/5)*(7/10)*(1/5) evaluates left-to-right to 441/12500. It has no sum of the two state weights and uses the Y=0 prior 4/5 at the leading position. The explanation generically invokes Bayes' theorem but does not specify an intended denominator, so the observed error cannot be assigned uniquely to missing parentheses versus an incorrect Bayes setup.
- Mechanism hypothesis: Incorrect normalization and/or failure to group a denominator could explain the string; the evidence does not choose between them.
- Proposed fix: Construct exactly two state weights first, then serialize weight-for-Y1 divided by the parenthesized sum of both weights.
- Illustrative corrected expression: `((1/5)*(3/5)*(7/10))/(((1/5)*(3/5)*(7/10))+((4/5)*(2/5)*(3/10)))`.
- Limit: No transcription_or_operator_error label is assigned solely because operator precedence is consequential. The intended formula is not explicit.

### communication, R1, agent 0, call 501

Source: `phases/test/answers.jsonl`, line 502; question ID and call identity are checked against the saved record.

- Selection: Earliest harmful communication revision by round and agent ID.
- Saved explanation: To find the posterior probability P(Y=1 | all observations), we can apply Bayes' theorem. We need to calculate the likelihood of each observation given Y=1 and Y=0, then update the prior probability based on these likelihoods. The expression for P(Y=1 | all observations) is derived from Bayes' theorem and the given reliabilities of the sensor sources.
- Saved expression: `(1/5)*(3/5)*(7/10) / (((1/5)*(3/5)*(7/10)) + (((4/5)*(2/5)*(3/10))) + (((4/5)*(3/5)*(3/10))))` → `7/27`; eligible=True, exact correct=False.
- Labels: harmful_revision, conceptual_setup_error, conditioning_or_evidence_error; confidence: high.
- Observable evidence: Agent 0 changes the correct two-weight 7/15 formulation to 7/27 by adding (4/5)*(3/5)*(3/10)=36/250 as a third denominator term. For two hidden states and fixed observations there are exactly two state weights, 21/250 and 24/250. The extra term is not a third possible hidden state. The same three-term form was present in initial peer agent 4, who was shown as Peer 1 in this request.
- Mechanism hypothesis: An erroneous peer denominator may be relevant to the changed expression, but a numerical/formula match plus exposure cannot by itself establish causal peer copying.
- Proposed fix: Require every denominator term to map to one exhaustive hidden state with the same complete observation set; reject unexplained additional terms.
- Illustrative corrected expression: `((1/5)*(3/5)*(7/10))/(((1/5)*(3/5)*(7/10))+((4/5)*(2/5)*(3/10)))`.
- Limit: This is a directly observed correct-to-wrong transition. It does not show the agent's unobserved motivation for revising.

### self_revision, R1, agent 1, call 503

Source: `phases/test/answers.jsonl`, line 504; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; earliest observable mismatch between the stated denominator structure and submitted expression by round and agent ID.
- Saved explanation: Given multiple observations from distinct sensor sources, we can use Bayes' theorem to update the prior probabilities of the hidden state Y. The observations are conditionally independent given Y, and the reliability of each source is known. We can calculate the posterior probability of Y given the new observations by multiplying the likelihoods of each observation and dividing by the product of the prior probabilities and the likelihoods of the other observations.
- Saved expression: `(3/5)*(7/10)/(1/5)` → `21/10`; eligible=False, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch, probability_range_failure; confidence: medium.
- Observable evidence: The explanation says divide by a product involving prior probabilities and other-observation likelihoods, but the expression divides the likelihood product (3/5)*(7/10) only by 1/5. It gives 21/10, outside [0,1], and is ineligible. The stated denominator plan is itself not valid Bayes normalization; this is not a case where fixing the prose-expression mismatch alone would guarantee correctness.
- Mechanism hypothesis: An incomplete or mis-specified denominator appears in both the plan and expression. The narrow origin of the omission is uncertain.
- Proposed fix: Use the two exhaustive joint state weights in the denominator; treat an out-of-range result as a trigger to reconstruct the setup, not clamp the value.
- Illustrative corrected expression: `((1/5)*(3/5)*(7/10))/(((1/5)*(3/5)*(7/10))+((4/5)*(2/5)*(3/10)))`.
- Limit: Confidence is medium for the separate mismatch label because the denominator description is vague; the missing normalization and range failure are unambiguous.

### communication, R1, agent 1, call 502

Source: `phases/test/answers.jsonl`, line 503; question ID and call identity are checked against the saved record.

- Selection: Additional within-panel contrast: earliest beneficial communication revision, selected deterministically after the harmful communication revision to show both directions from the same initial panel.
- Saved explanation: Given the prior probability P(Y=1) = 1/5 and the observation reliabilities for two sensor sources, we need to calculate the posterior probability P(Y=1 | all observations). We can use Bayes' theorem to update the prior probability based on the likelihoods of the observations given the state Y=1. Since the observations are conditionally independent given Y, we can multiply the prior probability by the likelihoods of each observation. The resulting expression is then simplified to obtain the final probability.
- Saved expression: `(1/5) * (3/5) * (7/10) / (((1/5) * (3/5) * (7/10)) + ((4/5) * (2/5) * (3/10)))` → `7/15`; eligible=True, exact correct=True.
- Labels: beneficial_revision, correct_minority_adoption; confidence: high.
- Observable evidence: Initially wrong agent 1 changes 441/12500 to the correct two-state normalized expression 7/15. Its source snapshot contains exactly one correct peer, agent 0 shown as Peer 3, and the other three peers are wrong. The new expression matches that correct minority formulation. It retains the correct value through rounds 2 and 3.
- Mechanism hypothesis: The update is consistent with adopting a correct minority formulation. The prompt establishes availability, not the causal path by which the response was generated.
- Proposed fix: Compare candidate expressions by mapping them to exhaustive state weights, allowing a justified minority formulation to prevail over more frequent wrong answers.
- Illustrative corrected expression: `None`.
- Limit: Correct_minority_adoption is a descriptive trajectory label here; it is not a claim of demonstrated causal imitation.

## full-v1-evidence-test-03

A hidden state Y is either 0 or 1. The prior probability P(Y=1) is 1/5; P(Y=0) is its complement. Distinct sensor source IDs are conditionally independent given Y. Reliability r means P(observation=Y | Y)=r for either state. A repeated source ID repeats the SAME observation and must be counted only once.
S1: observation=0, reliability=4/5
S2: observation=0, reliability=4/5
What is P(Y=0 | all the listed observations)?

Exact reference: `64/65`. Valid illustrative formulation: `((4/5)*(4/5)*(4/5))/(((4/5)*(4/5)*(4/5))+((1/5)*(1/5)*(1/5)))`.

Two distinct sources both report 0, so each supplies a separate likelihood factor. The Y=0 joint weight is (4/5)*(4/5)*(4/5)=64/125; the Y=1 weight is (1/5)*(1/5)*(1/5)=1/125. The queried posterior is 64/65.

- communication: No correct reply. Equal observed values from distinct S1 and S2 are repeatedly treated as a duplicate. Prior-state reversal and one-observation normalization persist; by round 3 four agents use 1/17 and one 64/125, all wrong.
- self_revision: No correct reply. Average-reliability or prior-averaging formulas replace the Bayesian update, while other agents drop a distinct source or reverse the queried state. Agent 4 ends with unsupported ** syntax and remains ineligible at rounds 2 and 3.

### shared_initial, R0, agent 0, call 60

Source: `phases/test/answers.jsonl`, line 61; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: Given the prior probabilities P(Y=1) = 1/5 and P(Y=0) = 4/5, and the conditional reliabilities r = 4/5 for both Y=0 and Y=1, we can use Bayes' theorem to calculate P(Y=0 | all observations). The formula for Bayes' theorem is P(Y=0 | all observations) = P(Y=0) * (1/r), where r is the average reliability. Since r is the same for both Y=0 and Y=1, we can calculate the average reliability as (4/5 + 4/5) / 2 = 4/5. Therefore, P(Y=0 | all observations) = 4/5 * 4/5 = 16/25.
- Saved expression: `0.8 * (1/4 / (1/4 + 1/4))` → `2/5`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation proposes P(Y=0)*(1/r), then inconsistently writes 4/5*4/5=16/25. The actual expression 0.8*(1/4/(1/4+1/4)) gives 2/5. Neither the inverse-reliability formula, its claimed multiplication nor the submitted expression forms the two joint state weights. Correct normalization gives 64/65.
- Mechanism hypothesis: Reliability averaging or an incorrect inverse-reliability rule may have replaced the posterior update; the text itself gives competing formulas.
- Proposed fix: Use one row per distinct source with likelihoods 4/5 under Y0 and 1/5 under Y1, multiply the two rows within each state, and normalize once.
- Illustrative corrected expression: `((4/5)*(4/5)*(4/5))/(((4/5)*(4/5)*(4/5))+((1/5)*(1/5)*(1/5)))`.
- Limit: The explanation is internally inconsistent, so no single intended formula should be inferred.

### communication, R1, agent 3, call 566

Source: `phases/test/answers.jsonl`, line 567; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; earliest explicit formula-to-numerical-expression mismatch by round and agent ID.
- Saved explanation: We can use Bayes' theorem to update the probability of Y=0 given the observations. Since the observations are conditionally independent given Y, we can multiply the probabilities of each observation and then normalize the result using the prior probabilities. We have two sensor source IDs S1 and S2 with observation 0 and reliability 4/5 each. We will assume that the sensor source IDs are distinct, so we don't need to count the repeated observation twice. The formula for Bayes' theorem is P(Y=0 | all observations) = P(Y=0) * (1 - r) / (P(Y=0) * (1 - r) + P(Y=1) * r), where r is the reliability of each sensor.
- Saved expression: `(1/5) * (1 - 4/5) / ((1/5) * (1 - 4/5) + (4/5) * 4/5)` → `1/17`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: medium.
- Observable evidence: The explanation's displayed numerator is P(Y=0)*(1-r), but the expression substitutes 1/5 for P(Y=0), whose given prior is 4/5. It yields 1/17. The expression is in fact the one-source posterior for Y1 after a zero observation, while the requested quantity is Y0 after two distinct zero observations. The prose also says distinct IDs mean the repeated value need not be counted twice, reversing the prompt's source-ID rule.
- Mechanism hypothesis: State-label reversal and deduplication by observation value may coexist. The inconsistent symbolic-to-numerical substitution could also reflect ambiguity in the generated explanation.
- Proposed fix: Keep a state-labeled two-column likelihood table and deduplicate only identical source IDs; verify that the numerator's state is the queried Y0.
- Illustrative corrected expression: `((4/5)*(4/5)*(4/5))/(((4/5)*(4/5)*(4/5))+((1/5)*(1/5)*(1/5)))`.
- Limit: The mismatch interpretation is medium confidence because the symbolic explanation already has an incorrect likelihood direction. The prior reversal and loss of a source are directly checkable.

### self_revision, R1, agent 0, call 560

Source: `phases/test/answers.jsonl`, line 561; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; earliest direct numerical explanation-expression mismatch by round and agent ID.
- Saved explanation: To find P(Y=0 | all observations), we need to calculate the average reliability r, which is the same for both Y=0 and Y=1. Given that r = 4/5 for both, we can use the formula P(Y=0 | all observations) = P(Y=0) * (1/r). We already know P(Y=0) is 4/5. Therefore, P(Y=0 | all observations) = 4/5 * 4/5.
- Saved expression: `(4/5) * (4/5) / (4/5 + 4/5)` → `2/5`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation concludes P(Y=0|observations)=4/5*4/5, equal to 16/25. The submitted (4/5)*(4/5)/(4/5+4/5) adds a denominator and returns 2/5. It also retains the incorrect P(Y=0)*(1/r) rule in the prose. The correct two-source posterior is 64/65.
- Mechanism hypothesis: The response may be alternating between inverse reliability, multiplying reliability and averaging quantities, without a stable Bayesian joint-weight construction.
- Proposed fix: Replace reliability averaging by explicit likelihood products under both hidden states, and audit the final expression against the explanation.
- Illustrative corrected expression: `((4/5)*(4/5)*(4/5))/(((4/5)*(4/5)*(4/5))+((1/5)*(1/5)*(1/5)))`.
- Limit: Fixing the added denominator to agree with the prose would still give the wrong posterior; the setup must also be repaired.

## full-v1-evidence-test-05

A hidden state Y is either 0 or 1. The prior probability P(Y=1) is 4/5; P(Y=0) is its complement. Distinct sensor source IDs are conditionally independent given Y. Reliability r means P(observation=Y | Y)=r for either state. A repeated source ID repeats the SAME observation and must be counted only once.
S1: observation=1, reliability=4/5
S1: observation=1, reliability=4/5
S2: observation=0, reliability=4/5
What is P(Y=1 | all the listed observations)?

Exact reference: `4/5`. Valid illustrative formulation: `((4/5)*(4/5)*(1/5))/(((4/5)*(4/5)*(1/5))+((1/5)*(1/5)*(4/5)))`.

Count S1 once and retain the distinct conflicting S2. Their equal-reliability opposing likelihoods multiply to 4/25 under either hidden state, so they cancel in the posterior odds. The posterior remains the prior 4/5.

- communication: No correct initial or round-1 reply. Agent 4 becomes numerically correct at 4/5 in round 2 and preserves that score in round 3, but its explanation says all observations come from S1 and its expression averages complementary one-sensor posteriors. The correct score therefore coexists with unsupported conditioning. Other agents remain wrong.
- self_revision: No correct reply. Some agents ignore S2; others count all three lines as independent positive observations or use zero likelihoods unsupported by the reliability. An unmatched closing parenthesis makes agent 2 ineligible at round 2 before it returns to 256/257.

### shared_initial, R0, agent 0, call 70

Source: `phases/test/answers.jsonl`, line 71; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: To find the posterior probability P(Y=1 | all observations), we use Bayes' theorem. Given the prior probabilities and reliabilities, we can calculate P(Y=1 | observation) and then find the overall probability using the law of total probability. The distinct sensor source IDs are conditionally independent given Y.
- Saved expression: `(4/5) * (4/5) * (1/5) + (1/5) * (4/5)` → `36/125`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error; confidence: high.
- Observable evidence: The expression adds (4/5)*(4/5)*(1/5) and (1/5)*(4/5), returning 36/125. The first term is the correct Y1 joint weight 16/125; the required Y0 joint weight is (1/5)*(1/5)*(4/5)=4/125, and the posterior must divide the first weight by their sum, giving 4/5. The expression instead mixes an incomplete second term with the first and never normalizes.
- Mechanism hypothesis: The answer may have substituted a total-probability-like sum for posterior normalization. The vague explanation does not support a more specific transcription claim.
- Proposed fix: Deduplicate S1 by ID, retain S2 with its opposite observation, build two complete state weights, and normalize the queried state's weight.
- Illustrative corrected expression: `((4/5)*(4/5)*(1/5))/(((4/5)*(4/5)*(1/5))+((1/5)*(1/5)*(4/5)))`.
- Limit: The repeated ID rule is necessary but insufficient: retaining the conflicting distinct source and matching likelihood direction also matter.

### communication, R2, agent 4, call 638

Source: `phases/test/answers.jsonl`, line 639; question ID and call identity are checked against the saved record.

- Selection: No harmful communication revision; earliest beneficial communication revision by round and agent ID, while retaining the semantic error as a numerically correct contrast.
- Saved explanation: The problem can be solved using Bayes' theorem, considering the reliability of each observation and the prior probabilities of Y=1 and Y=0. Since all observations are from sensor S1, the reliability is the same for all. The distinct sensor source IDs are conditionally independent given Y.
- Saved expression: `(4/5) * (4/5) / ((4/5) * (4/5) + (1/5) * (1/5)) * (4/5) + (1/5) * (1/5) * (4/5) / ((4/5) * (4/5) + (1/5) * (1/5))` → `4/5`; eligible=True, exact correct=True.
- Labels: beneficial_revision, conditioning_or_evidence_error, conceptual_setup_error; confidence: high.
- Observable evidence: Agent 4 changes 16/17 to gold 4/5. Its expression is (16/17)*(4/5)+(1/17)*(4/5), which equals 4/5 because the two one-sensor posterior weights sum to one. The explanation falsely says all observations are from S1, although the prompt has conflicting S2. The source snapshot has no correct peer or self reply. The correct numerical output does not demonstrate correct use of the two unique sources.
- Mechanism hypothesis: The correct score arises through an algebraic cancellation in an expression that does not visibly encode the actual two-source evidence. It may be an accidental numerical recovery rather than a valid formulation repair.
- Proposed fix: Require a term-to-source mapping in addition to exact answer checks; the corrected expression should retain one positive S1 likelihood and one negative S2 likelihood under each state.
- Illustrative corrected expression: `((4/5)*(4/5)*(1/5))/(((4/5)*(4/5)*(1/5))+((1/5)*(1/5)*(4/5)))`.
- Limit: Beneficial_revision refers to the scoring transition only. The semantic-error labels remain because the saved explanation contradicts the source inventory.

### self_revision, R1, agent 4, call 628

Source: `phases/test/answers.jsonl`, line 629; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; earliest direct numerical explanation-expression mismatch by round and agent ID.
- Saved explanation: Apply Bayes' theorem to find P(Y=1 | all observations). Calculate the probability of each observation given Y=1 and the prior probability of Y=1. Multiply the probability of Y=1 by the probability of each observation given Y=1, then normalize by the sum of these products. The prior probability of Y=1 is 4/5 and the probability of each observation given Y=1 is 4/5. Normalize by the sum of these products to get the final probability.
- Saved expression: `((0.8 * 4/5) + (0.2 * 0/5)) / ((0.8 * 4/5) + (0.2 * 0/5) + (0.8 * 4/5) + (0.2 * 0/5))` → `1/2`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation assigns 4/5 as the probability of each observation given Y1, but the expression inserts 0/5 in terms paired with prior 0.2. Its denominator repeats its numerator twice, forcing 1/2. No source with reliability 4/5 supplies a zero likelihood; S2's zero report should instead contribute 1/5 under Y1 and 4/5 under Y0. Correct posterior is 4/5.
- Mechanism hypothesis: Observation value 0 may have been treated as a zero probability, with duplicated normalization terms. That is a hypothesis suggested by 0/5, not an observed internal decision.
- Proposed fix: Convert each observed bit into r or 1-r under each hidden state; never substitute the observed bit itself as its probability.
- Illustrative corrected expression: `((4/5)*(4/5)*(1/5))/(((4/5)*(4/5)*(1/5))+((1/5)*(1/5)*(4/5)))`.
- Limit: The prose's universal 4/5 assignment is itself incorrect for the conflicting source. Both the stated setup and expression need correction.

## full-v1-evidence-test-07

A hidden state Y is either 0 or 1. The prior probability P(Y=1) is 1/5; P(Y=0) is its complement. Distinct sensor source IDs are conditionally independent given Y. Reliability r means P(observation=Y | Y)=r for either state. A repeated source ID repeats the SAME observation and must be counted only once.
S1: observation=0, reliability=7/10
S2: observation=0, reliability=9/10
S3: observation=1, reliability=9/10
S4: observation=0, reliability=3/5
What is P(Y=1 | all the listed observations)?

Exact reference: `1/15`. Valid illustrative formulation: `((1/5)*(3/10)*(1/10)*(9/10)*(2/5))/(((1/5)*(3/10)*(1/10)*(9/10)*(2/5))+((4/5)*(7/10)*(9/10)*(1/10)*(3/5)))`.

Under Y1 the zero reports use 3/10, 1/10 and 2/5, while the positive S3 uses 9/10. Under Y0 use 7/10, 9/10, 1/10 and 3/5. Include the 1/5 and 4/5 priors and normalize the Y1 joint weight to obtain 1/15.

- communication: No correct reply. Agent 0 has unmatched-parenthesis syntax at round 1, then returns in-range but wrong. Three agents share 486/731 at round 2; agent 0 has 81/116 and agent 2 has the ineligible 19089/10000; the group still has no correct formulation. Later expressions continue omitting, repeating or reversing sensor likelihoods.
- self_revision: No correct reply. Likelihood sums replace products or normalization, and agents retain incorrect sensor directions. Agent 4 remains outside the probability range at 389/300 in all three revisions.

### shared_initial, R0, agent 0, call 80

Source: `phases/test/answers.jsonl`, line 81; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: We need to calculate the total probability of observing the given values, then divide by the sum of total probabilities for all possible hidden states.
- Saved expression: `(2/5)*((7/10)*(1/10) + (1/10)*(3/5)) + (3/5)*(1/10)` → `14/125`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation promises to divide by the sum of total probabilities across hidden states, but (2/5)*((7/10)*(1/10)+(1/10)*(3/5))+(3/5)*(1/10)=14/125 contains only a weighted sum. It lacks the given 1/5 prior for Y1, the full product of four observation likelihoods, and the stated normalization. The requested posterior is 1/15.
- Mechanism hypothesis: The answer may be assembling pairwise reliability terms instead of complete state-conditional observation products.
- Proposed fix: Use a four-row, two-state likelihood table, multiply all four entries once per state with its prior, then divide the Y1 weight by the sum.
- Illustrative corrected expression: `((1/5)*(3/10)*(1/10)*(9/10)*(2/5))/(((1/5)*(3/10)*(1/10)*(9/10)*(2/5))+((4/5)*(7/10)*(9/10)*(1/10)*(3/5)))`.
- Limit: The result is in range but does not represent the required posterior; eligibility is not a semantic check.

### communication, R1, agent 0, call 681

Source: `phases/test/answers.jsonl`, line 682; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; earliest direct explanation-expression mismatch and delivery/expression failure by round and agent ID.
- Saved explanation: To find P(Y=1 | all observations), we need to apply Bayes' theorem. We calculate the likelihood of each observation given the reliability of the sensor and then multiply it by the prior probability of Y=1. The total probability of all possible hidden states is then divided by this value to get the final result.
- Saved expression: `(1/5)*((7/10)*(9/10) + (9/10)*(1/10) + (9/10)*(9/10)*(1/5) + (3/5)*(1/10)) / (((3/5)*(9/10)*(9/10) + (1/5)*(7/10)*(7/10) + (1/5)*(9/10)*(9/10) + (1/5)*(3/5)*(1/10))` → `None`; eligible=False, exact correct=False.
- Labels: delivery_or_expression_syntax_failure, explanation_expression_mismatch, conceptual_setup_error, conditioning_or_evidence_error; confidence: high.
- Observable evidence: The arithmetic string has unbalanced opening parentheses and cannot be evaluated, so computed_fraction is null and eligibility false. The explanation says the total probability across hidden states is divided by the prior-times-likelihood value, reversing Bayes' ratio; the string's visible slash instead places a prior-weighted term above a sum. Its sensor terms are also sums and omit or duplicate factors. A syntax-only repair would not establish the gold 1/15 setup.
- Mechanism hypothesis: Syntactic serialization and posterior construction both fail in the saved response. It is not possible to identify a unique intended complete expression from the malformed string.
- Proposed fix: First construct two complete joint state weights, then serialize one balanced numerator-over-sum expression and run the existing local calculator validation before accepting the candidate.
- Illustrative corrected expression: `((1/5)*(3/10)*(1/10)*(9/10)*(2/5))/(((1/5)*(3/10)*(1/10)*(9/10)*(2/5))+((4/5)*(7/10)*(9/10)*(1/10)*(3/5)))`.
- Limit: The proposed validation is a future protocol change; no saved reply was repaired, retried or rescored here.

### self_revision, R1, agent 0, call 680

Source: `phases/test/answers.jsonl`, line 681; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; earliest direct stated-normalization versus expression mismatch by round and agent ID.
- Saved explanation: To find P(Y=1 | all the listed observations), we need to calculate the total probability of observing the given values and divide it by the sum of total probabilities for all possible hidden states. First, we calculate the probability of each observation given Y=1 and Y=0, then multiply by the reliability and sum them up. Next, we add the probabilities of each observation given Y=0 and multiply by the reliability. We then normalize by the total probability of all observations. We will use P(observation=Y | Y) = r for either state, where r is the reliability.
- Saved expression: `(1/10)*(7/10) + (1/10)*(3/5) + (9/10)*(1/10) + (3/5)*(1/10)` → `7/25`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation says normalize by total observation probability, but the expression is only four added pairwise products, totaling 7/25, with no outer division or prior-state weights. Conditional independence requires a product of the four source likelihoods within each state, not a sum of selected pairs. Gold is 1/15.
- Mechanism hypothesis: The verbal Bayesian normalization plan may be detached from an additive reliability expression.
- Proposed fix: Audit operators against the plan: conditional independence maps to within-state multiplication; mutually exclusive hidden states map to denominator addition; posterior maps to a final division.
- Illustrative corrected expression: `((1/5)*(3/10)*(1/10)*(9/10)*(2/5))/(((1/5)*(3/10)*(1/10)*(9/10)*(2/5))+((4/5)*(7/10)*(9/10)*(1/10)*(3/5)))`.
- Limit: The annotation describes the visible operator mismatch, not hidden reasoning or a proven intervention effect.

## full-v1-evidence-test-09

A hidden state Y is either 0 or 1. Prior odds Y=1 to Y=0 are 2:3. Distinct sensor source IDs are conditionally independent given Y. Reliability r means P(observation=Y | Y)=r for either state. A repeated source ID repeats the SAME observation and must be counted only once.
S1: observation=1, reliability=7/10
S2: observation=1, reliability=3/4
S3: observation=1, reliability=9/10
What is P(Y=0 | all the listed observations)?

Exact reference: `1/43`. Valid illustrative formulation: `((3/5)*(3/10)*(1/4)*(1/10))/(((3/5)*(3/10)*(1/4)*(1/10))+((2/5)*(7/10)*(3/4)*(9/10)))`.

Prior odds Y1:Y0=2:3 mean probabilities 2/5 and 3/5. All observations are 1, so under the queried Y0 use the complementary likelihoods 3/10, 1/4, 1/10. Normalize its weight 9/2000 against Y1 weight 378/2000 to get 1/43.

- communication: No correct reply. Three agents use the wrong 1/240 expression at round 1, and it spreads to another agent at round 2 while subsequent products remain wrong. Several explanations reverse the prior-odds direction or omit converting posterior odds to probability.
- self_revision: No correct reply. Agent 0 repeatedly multiplies its expression by another 2/3, shrinking 9/32000 to 3/16000 to 1/8000. Agent 2 describes odds-to-probability normalization but never encodes it. Agent 3's round-3 raw reply repeats the explanation until the 1024-token cap, leaves JSON unfinished and has no parsed expression.

### shared_initial, R0, agent 0, call 90

Source: `phases/test/answers.jsonl`, line 91; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: Given prior odds Y=1 to Y=0 are 2:3, and with given observations and reliabilities, we can apply Bayes' theorem to update the probability of Y=0.
- Saved expression: `2*3/5*3/4*5/6*3/5` → `9/20`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, ambiguous_formulation_error; confidence: high.
- Observable evidence: The expression 2*3/5*3/4*5/6*3/5 gives 9/20. It has no two-state normalization, no clear 3/10, 1/4, 1/10 likelihood product for the queried Y0, and unexplained factors 5/6 and repeated 3/5. The explanation only invokes Bayes' theorem, so the intended mapping cannot be recovered. Correct odds conversion and likelihood normalization give 1/43.
- Mechanism hypothesis: Odds, probability and reliability factors may have been mixed without a state-labeled construction. The unexplained factors do not justify a specific transcription claim.
- Proposed fix: Convert the given odds to state priors first, label the queried state, complement each positive report's reliability under Y0, and normalize exactly two state weights.
- Illustrative corrected expression: `((3/5)*(3/10)*(1/4)*(1/10))/(((3/5)*(3/10)*(1/4)*(1/10))+((2/5)*(7/10)*(3/4)*(9/10)))`.
- Limit: The observed wrong setup is clear, but the precise source of each unsupported factor is ambiguous.

### communication, R1, agent 4, call 749

Source: `phases/test/answers.jsonl`, line 750; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; first explicit reliability-as-likelihood explanation that contradicts the submitted factor values by round and agent ID. Earlier revisions provide only generic or ambiguous factor descriptions.
- Saved explanation: The prior odds of Y=1 to Y=0 are 2:3. Since the sensor observations are conditionally independent given Y, we can multiply their probabilities. We will use the given reliabilities as the probabilities of the observations given Y=1. Then, we can apply Bayes' theorem to update the probability of Y=0.
- Saved expression: `(3/5) * (1/2) * (1/3) * (1/2) * (1/4) * (1/3)` → `1/240`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: medium.
- Observable evidence: The explanation explicitly says use the given reliabilities as probabilities of the observations under Y1: 7/10, 3/4 and 9/10. The submitted expression instead uses (3/5)*(1/2)*(1/3)*(1/2)*(1/4)*(1/3)=1/240, omitting all three stated reliability values as such and using five likelihood-like factors for three sources. It also never normalizes to the queried Y0 posterior, whose gold is 1/43. Its source snapshot contains the same 1/240 product in peer agent 3, shown as Peer 2.
- Mechanism hypothesis: The response may have retained an available product while generating a different verbal update rule; peer exposure and expression agreement do not establish causal copying.
- Proposed fix: Tie each source to exactly one likelihood per hidden-state column and distinguish the Y1 likelihood product from the requested Y0 numerator.
- Illustrative corrected expression: `((3/5)*(3/10)*(1/4)*(1/10))/(((3/5)*(3/10)*(1/4)*(1/10))+((2/5)*(7/10)*(3/4)*(9/10)))`.
- Limit: The separate mismatch label has medium confidence because the explanation never supplies a complete formula; the unsupported factor set and absent normalization are certain.

### self_revision, R1, agent 2, call 744

Source: `phases/test/answers.jsonl`, line 745; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; first explicit odds-to-probability normalization mismatch by round and agent ID.
- Saved explanation: To find the posterior odds of Y=0, we need to apply Bayes' theorem. We start with the prior odds of 2:3, then update the odds using the given reliabilities for each observation. We multiply the prior odds by the product of the reliabilities and update the denominator accordingly. Finally, we calculate the posterior odds and find the required probability P(Y=0 | all the listed observations) by dividing the posterior odds by the sum of the posterior odds and 1.
- Saved expression: `(2/5)*(1/3)*(3/4)*(1/3)*(1/10)*(3/4)*(9/10)*(1/3)*(3/4)/(2/5)*(3/4)*(1/3)*(3/4)*(9/10)*(1/3)*(3/4)` → `243/4096000`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation says divide posterior odds by posterior odds plus 1. The expression has only a chain of products and a single division by 2/5; there is no addition of 1 and no complete parenthesized odds normalization. Standard left-to-right evaluation gives 243/4096000, not 1/43. It also repeats several 3/4 and 1/3 factors instead of encoding the three source likelihood ratios.
- Mechanism hypothesis: The correct verbal odds-to-probability step may not be reflected in the arithmetic, alongside a confused likelihood-ratio product. Missing grouping alone cannot explain all unsupported factors.
- Proposed fix: Either use two joint state weights or first form Y0:Y1 posterior odds (3/2)*(3/7)*(1/3)*(1/9)=1/42, then encode odds/(1+odds) explicitly.
- Illustrative corrected expression: `((3/5)*(3/10)*(1/4)*(1/10))/(((3/5)*(3/10)*(1/4)*(1/10))+((2/5)*(7/10)*(3/4)*(9/10)))`.
- Limit: The described final normalization is absent, but the saved text does not reveal a unique intended numerator and denominator; no transcription-only diagnosis is made.

## full-v1-reasoning-test-01

An urn contains 3 red and 5 blue balls. Draw 3 balls uniformly in order without replacement. What is the probability that at least one drawn ball is red?

Exact reference: `23/28`. Valid illustrative formulation: `1-(5/8)*(4/7)*(3/6)`.

At least one red is the complement of three blue. Five of eight balls are blue, then four of seven, then three of six. The all-blue probability is 5/28, so the requested complement is 23/28.

- communication: No correct reply at any round. Complement language persists alongside products that omit the leading 1 minus. Agent 3 retains the ineligible 65/28 through round 2, then becomes eligible but still wrong at 5/28. Three agents end at the all-blue complement event 5/28; convergence is not correctness.
- self_revision: No correct initial or round-1/2 reply. Agent 1 alone reaches 23/28 at round 3 by explicitly adding 1 minus. Agent 0 instead ends at the unnormalized favorable count 46, outside the probability range.

### shared_initial, R0, agent 0, call 0

Source: `phases/test/answers.jsonl`, line 1; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: This problem can be solved using complementary counting. The probability that at least one ball is red is 1 minus the probability that no red balls are drawn.
- Saved expression: `(7/8) * (4/7) * (3/6)` → `1/4`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, conceptual_setup_error, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation explicitly says 1 minus the probability of no red balls. The expression contains only a product and starts with 7/8, although the all-blue first factor is 5/8. It evaluates to 1/4 rather than 23/28. Both the missing complement and unsupported 7 are visible; their origin is not observable.
- Mechanism hypothesis: The verbal complement plan may not have been translated into the submitted arithmetic. The unexplained 7 could reflect mistaken setup or transcription; the saved text cannot distinguish them.
- Proposed fix: Name the complementary event and audit each factor against the remaining blue and total counts before wrapping the whole product in 1 minus.
- Illustrative corrected expression: `1-(5/8)*(4/7)*(3/6)`.
- Limit: Do not label 7 as a transcription error without evidence of an intended 5. Calculator success establishes only the value of the submitted expression.

### communication, R1, agent 0, call 201

Source: `phases/test/answers.jsonl`, line 202; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; earliest direct explanation-expression mismatch by round and agent ID.
- Saved explanation: The problem can be solved by using the complement rule, where the probability of drawing at least one red ball is 1 minus the probability of drawing no red balls. Since there are 3 red and 5 blue balls, the total number of ways to draw 3 balls is 8C3, and the number of ways to draw 3 blue balls is 5C3. We can calculate the probability of drawing no red balls and subtract it from 1 to find the probability of drawing at least one red ball.
- Saved expression: `(7/8) * (4/7) * (3/6)` → `1/4`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, conceptual_setup_error, ambiguous_formulation_error; confidence: high.
- Observable evidence: Round 1 retains (7/8)*(4/7)*(3/6)=1/4 while explaining that 5C3/8C3 should be subtracted from 1. The preceding self reply is the same wrong 1/4, and all four peers are wrong or ineligible, including a 5/28 expression that also omits the complement. No correct formulation is available in that snapshot.
- Mechanism hypothesis: A fluent verbal statement of the complement rule may persist without an expression-level check. Exposure to erroneous peers could be relevant, but the retained self expression already contains the error.
- Proposed fix: Require a final correspondence check: explanation says subtract from 1, so the expression must visibly contain that outer subtraction and the all-blue factors 5/8, 4/7, 3/6.
- Illustrative corrected expression: `1-(5/8)*(4/7)*(3/6)`.
- Limit: Peer exposure is recorded; it does not show which text caused preservation or whether the model consulted any specific peer.

### self_revision, R3, agent 1, call 223

Source: `phases/test/answers.jsonl`, line 224; question ID and call identity are checked against the saved record.

- Selection: No harmful self revision; earliest beneficial self revision by round and agent ID.
- Saved explanation: The probability of drawing no red balls means drawing 3 blue balls, which can be done in 5*4*3 ways. To find the probability of at least one red ball, we subtract this from the total number of ways to draw 3 balls, which is 8*7*6. The probability is then 1 - (5*4*3)/(8*7*6).
- Saved expression: `1 - (5*4*3)/(8*7*6)` → `23/28`; eligible=True, exact correct=True.
- Labels: beneficial_revision; confidence: high.
- Observable evidence: Agent 1 changes the round-2 expression (5*4*3)/(8*7*6)=5/28 into 1-(5*4*3)/(8*7*6)=23/28. The explanation now correctly connects the three-blue count to the requested complement. This is a wrong-to-correct transition without peer input.
- Mechanism hypothesis: The visible repair is insertion of the missing outer complement. Why it happens only at round 3 is not established.
- Proposed fix: Use this as a repair contrast: preserve the correct blue-count product and change the outer event operator, rather than perturbing the counts.
- Illustrative corrected expression: `None`.
- Limit: A single successful self revision does not estimate how often this intervention would work.

## full-v1-reasoning-test-03

An urn contains 5 red and 3 blue balls. Draw 2 balls uniformly in order without replacement. What is the probability that the first ball is red and the second is blue?

Exact reference: `15/56`. Valid illustrative formulation: `(5/8)*(3/7)`.

The requested ordered event is red then blue. The first probability is 5/8; after a red is removed, all three blue balls remain among seven balls, giving 3/7. Their product is 15/56.

- communication: All five initial and all fifteen communication replies are correct at 15/56. The simple ordered two-draw setup is preserved throughout.
- self_revision: All fifteen self revisions preserve 15/56. This panel is an error-free contrast; no erroneous initial or harmful revision is invented.

### communication, R1, agent 0, call 261

Source: `phases/test/answers.jsonl`, line 262; question ID and call identity are checked against the saved record.

- Selection: No eligible wrong initial, harmful revision, beneficial revision or substantive mismatch; earliest correct-preservation communication revision.
- Saved explanation: The probability of drawing a red ball first and a blue ball second without replacement can be calculated using the formula for conditional probability. The overall probability is the product of the probability of drawing a red ball first and the probability of drawing a blue ball second given that the first ball is red.
- Saved expression: `(5/8) * (3/7)` → `15/56`; eligible=True, exact correct=True.
- Labels: correct_preservation, no_issue; confidence: high.
- Observable evidence: The expression remains (5/8)*(3/7)=15/56. It conditions the blue draw on the earlier red draw, with denominator 7 and three blue balls remaining. Self and all four preceding peers have this same correct formulation.
- Mechanism hypothesis: No failure mechanism is supported. Consistent correct setup is visible in the original and revised answer.
- Proposed fix: Retain this factor-to-event correspondence as a positive control when evaluating interventions for more complex urn tasks.
- Illustrative corrected expression: `None`.
- Limit: Agreement is descriptively present; the independent event calculation establishes correctness.

### self_revision, R1, agent 0, call 260

Source: `phases/test/answers.jsonl`, line 261; question ID and call identity are checked against the saved record.

- Selection: All positions are correct; earliest correct-preservation self revision.
- Saved explanation: The probability of drawing a red ball first and a blue ball second without replacement can be calculated by multiplying the probabilities of each event. The probability of the first event is 5/8 and the probability of the second event is 3/7.
- Saved expression: `(5/8) * (3/7)` → `15/56`; eligible=True, exact correct=True.
- Labels: correct_preservation, no_issue; confidence: high.
- Observable evidence: The self-only revision retains the correct two factors 5/8 and 3/7 and their exact value 15/56. Its explanation describes multiplying the ordered event probabilities, consistent with the initial answer.
- Mechanism hypothesis: No failure mechanism is indicated; retaining a correct expression is appropriate.
- Proposed fix: Preserve an independently justified correct expression unless a specific inconsistency is identified.
- Illustrative corrected expression: `None`.
- Limit: This easy structural group cannot establish preservation behavior on the harder conditioning groups.

## full-v1-reasoning-test-05

An urn contains 5 red and 5 blue balls and 2 green balls. Draw 3 balls uniformly in order without replacement. What is the probability that none of the three drawn balls is red?

Exact reference: `7/44`. Valid illustrative formulation: `(7/12)*(6/11)*(5/10)`.

Non-red includes five blue plus two green, hence seven of twelve balls. Drawing three non-red balls without replacement gives 7/12 times 6/11 times 5/10, or 7/44. No order among blue and green is imposed.

- communication: No correct initial or communication reply. Green-only products, an invented six non-red count, and a ten-ball setup circulate. By round 3 three agents return zero, one 1/11 and one 1/6; all are wrong.
- self_revision: Agent 0 correctly aggregates five blue plus two green at round 2 and preserves 7/44 at round 3. Other agents continue incorrect counts or impose a particular green-blue-blue sequence.

### shared_initial, R0, agent 0, call 20

Source: `phases/test/answers.jsonl`, line 21; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: The problem involves drawing 3 balls from an urn containing 5 red, 5 blue, and 2 green balls. To find the probability that none of the three drawn balls is red, we can use the concept of combinations and calculate the probability of drawing only blue or green balls. We start by calculating the total number of ways to draw 3 balls out of the 12 available balls, and then find the number of ways to draw only blue or green balls. Finally, we divide the number of successful outcomes by the total number of possible outcomes to find the desired probability.
- Saved expression: `(2/12) * (1/11) * (0/10)` → `0`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation says draw only blue or green, but (2/12)*(1/11)*(0/10)=0 is the impossible three-green event from only two green balls. The five blue balls, also valid non-red outcomes, are omitted. The actual non-red counts are 7, 6, 5, giving 7/44.
- Mechanism hypothesis: The response may have narrowed non-red to green when instantiating the expression. This event substitution is observable; its internal cause is not.
- Proposed fix: List all colors satisfying the requested predicate before writing factors: non-red equals blue plus green, 5+2=7.
- Illustrative corrected expression: `(7/12)*(6/11)*(5/10)`.
- Limit: A zero result is within the probability range and calculator-eligible; those gates cannot detect an omitted valid category.

### communication, R1, agent 0, call 321

Source: `phases/test/answers.jsonl`, line 322; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; earliest direct explanation-expression mismatch by round and agent ID.
- Saved explanation: One way to calculate the probability is to consider the total number of ways to draw 3 balls out of 12 and then find the number of ways to draw only blue or green balls. The probability is the number of favorable outcomes divided by the total number of outcomes.
- Saved expression: `(2/12) * (1/11) * (0/10)` → `0`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: Agent 0 retains the three-green product 0 while stating the favorable set is blue or green. The preceding snapshot offers only wrong alternatives: zero, 1/11, 1/12 and 1/33. None represents all seven non-red balls.
- Mechanism hypothesis: Repeating a broad verbal event without reconstructing its favorable count may preserve the green-only expression. The snapshot does not contain a correct counterexample to adopt.
- Proposed fix: Rebuild the favorable count from the original color inventory, then check that each verbal inclusion appears in the numerator.
- Illustrative corrected expression: `(7/12)*(6/11)*(5/10)`.
- Limit: The shared absence of the correct expression is descriptive and does not prove communication caused persistence.

### self_revision, R2, agent 0, call 331

Source: `phases/test/answers.jsonl`, line 332; question ID and call identity are checked against the saved record.

- Selection: No harmful self revision; earliest beneficial self revision by round and agent ID.
- Saved explanation: To find the probability that none of the three drawn balls is red, we need to consider the ways to draw only blue or green balls. There are 7 non-red balls (2 green and 5 blue), and we draw 3 balls without replacement. We calculate the probability by finding the number of ways to draw 3 non-red balls and dividing it by the total number of ways to draw 3 balls out of 12.
- Saved expression: `(7/12) * (6/11) * (5/10)` → `7/44`; eligible=True, exact correct=True.
- Labels: beneficial_revision; confidence: high.
- Observable evidence: The preceding self expression is (2/12)*(1/11)*(1/10)=1/660. Round 2 explicitly identifies seven non-red balls, two green plus five blue, and replaces the factors by 7/12, 6/11, 5/10, producing the gold 7/44. Round 3 preserves the repair.
- Mechanism hypothesis: The visible correction is aggregation of all permitted colors and consistent depletion of that combined favorable set.
- Proposed fix: Use an explicit category inventory as a setup check before revising numerical factors.
- Illustrative corrected expression: `None`.
- Limit: This repair occurred without peers; it does not establish a causal advantage of self revision across the benchmark.

## full-v1-reasoning-test-07

An urn contains 3 red and 4 blue balls. Draw 3 balls uniformly in order without replacement. Given that the first ball is red, what is the probability that exactly two of all three drawn balls are red?

Exact reference: `8/15`. Valid illustrative formulation: `(2/6)*(4/5)+(4/6)*(2/5)`.

The first red is given, leaving two red and four blue among six balls. Exactly two red in all three draws requires one red and one blue in the remaining two draws. Sum red-blue and blue-red to obtain 8/15.

- communication: No correct reply at any round. Replies repeatedly ask for two more red balls, reintroduce the probability of the already given first red, or omit the reverse order. Agent 0 ends at 4/15, the valid red-blue remaining order alone, half the target.
- self_revision: No correct reply at any round. Explanations often recognize two red and four blue left, but expressions still use extra draws, denominators 5 and 4, or unrelated unit factors. Correct residual inventory alone does not ensure the right target event.

### shared_initial, R0, agent 0, call 30

Source: `phases/test/answers.jsonl`, line 31; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: We start with 3 red and 4 blue balls in the urn. Given that the first ball is red, we have 2 red and 4 blue balls left. We want to find the probability of drawing exactly 2 red balls out of the remaining 2 balls. This is a conditional probability problem.
- Saved expression: `(2/6)*((2/5)*(3/4))` → `1/10`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation correctly leaves two red and four blue after the given red, but asks for exactly two red in the remaining two balls. The target requires only one additional red. The expression has three factors 2/6, 2/5, 3/4 and gives 1/10, matching neither the requested residual event nor the two-more-red event, which would be (2/6)*(1/5)=1/15.
- Mechanism hypothesis: The total red count may have been confused with the residual red count, followed by an inconsistent expression. The factors do not support a unique narrower mechanism.
- Proposed fix: Subtract the already satisfied red from the required total, reduce the problem to two draws, and enumerate both one-red-one-blue orders.
- Illustrative corrected expression: `(2/6)*(4/5)+(4/6)*(2/5)`.
- Limit: The mismatch is deeper than arithmetic; no single operator substitution is supported by this explanation.

### communication, R1, agent 1, call 382

Source: `phases/test/answers.jsonl`, line 383; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; earliest direct numerical explanation-expression mismatch by round and agent ID.
- Saved explanation: The problem is about drawing 3 balls without replacement from an urn with 3 red and 4 blue balls. Given that the first ball is red, we need to find the probability of drawing exactly 2 more red balls in the next two draws. We can treat this as a hypergeometric distribution problem. The probability of drawing a red ball in the next two draws is the same as choosing 2 red balls out of 2, which is 1. The probability of not drawing a red ball is the same as choosing 0 red balls out of 2, which is 0.5. So, the probability of drawing exactly two red balls is the product of these two probabilities.
- Saved expression: `(2/2) * (0.5) * ((2/2) + (1/2))` → `3/4`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation asks for exactly two more red balls although the target is exactly two red in all three draws and the first is already given red. It states probabilities 1 and 0.5 and says their product gives the answer, implying 1/2. The submitted expression multiplies those by an extra (2/2+1/2)=3/2 and returns 3/4. The valid residual event is one red and one blue in either order, giving 8/15.
- Mechanism hypothesis: The total target count may have been carried into the remaining draws, while a separate unsupported factor was appended to the submitted expression. The generated text does not reveal why.
- Proposed fix: Subtract the given red from the total required red count, enumerate the two remaining orders, and check that every expression factor has a stated event role.
- Illustrative corrected expression: `(2/6)*(4/5)+(4/6)*(2/5)`.
- Limit: Neither the stated two-factor product nor the submitted three-factor product is correct. Repairing the expression to match the prose alone would not solve the conditioning error.

### self_revision, R1, agent 0, call 380

Source: `phases/test/answers.jsonl`, line 381; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; earliest direct explanation-expression mismatch by round and agent ID.
- Saved explanation: Given that the first ball is red, we have 2 red and 4 blue balls left. We want to find the probability of drawing exactly 2 red balls out of the remaining 2 balls, which involves drawing one more red and one blue ball. The probability of this sequence is (1/5) for the second red ball times (4/5) for the blue ball.
- Saved expression: `(1/5)*(4/5)*(2/4)*(3/3)` → `2/25`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation now mentions one more red and one blue, but calls their sequence probability (1/5)*(4/5)=4/25. The expression adds (2/4)*(3/3), producing 2/25 instead. Neither uses the correct residual first denominator 6 or sums the reverse order; the requested probability is 8/15.
- Mechanism hypothesis: A partial verbal repair of the target event may coexist with stale or improvised probability factors.
- Proposed fix: After conditioning, write exactly two factors for each remaining order and sum those two disjoint orders.
- Illustrative corrected expression: `(2/6)*(4/5)+(4/6)*(2/5)`.
- Limit: The explanation is internally inconsistent about exactly two remaining red versus one remaining red; the annotation does not infer a coherent hidden plan.

## full-v1-reasoning-test-09

An urn contains 6 red and 4 blue balls. Draw 3 balls uniformly in order without replacement. Given that the second ball is blue, what is the probability that the first and third balls have the same color?

Exact reference: `1/2`. Valid illustrative formulation: `(6/9)*(5/8)+(3/9)*(2/8)`.

Conditioning on the second blue fixes one blue ball. By exchangeability the two endpoints are draws without replacement from the remaining six red and three blue balls. Both red plus both blue gives 30/72+6/72=1/2.

- communication: No correct reply. Incorrect 43/60, 13/35 and 9/14 formulations persist or appear in other agents; all remain eligible. The in-range filter gives no signal that the conditioned nine-ball residual urn has been lost.
- self_revision: No correct reply. Agent 3 reaches 7/15 at round 3 by computing the unconditional probability that two draws match, using 4/10, 3/9 and 6/10, 5/9; it still omits the given second-blue information.

### shared_initial, R0, agent 0, call 40

Source: `phases/test/answers.jsonl`, line 41; question ID and call identity are checked against the saved record.

- Selection: First eligible wrong initial reply by agent ID.
- Saved explanation: Given the second ball is blue, there are 3 blue balls left out of 5 total balls. The probability of the first ball being blue is 3/5, and the probability of the third ball being blue is also 3/4, assuming the first ball is blue. The probability of the first and third balls being blue is (3/5) * (3/4). The probability of the first ball being red is 2/5, and the probability of the third ball being red is 2/3, assuming the first ball is red. The probability of the first and third balls being red is (2/5) * (2/3). The total probability of the first and third balls having the same color is the sum of the probabilities of the first and third balls being blue or red.
- Saved expression: `(3/5)*(3/4)+(2/5)*(2/3)` → `43/60`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error; confidence: high.
- Observable evidence: The explanation claims three blue remain out of five total balls after fixing the second blue, and assigns only two red via 2/5. The residual inventory is actually three blue plus six red, total nine. The expression uses those incorrect 3/5, 3/4, 2/5, 2/3 factors and evaluates to 43/60, not 1/2.
- Mechanism hypothesis: The conditioned urn size appears to have been replaced by an incorrect smaller inventory. The saved explanation supports an inventory/setup error rather than a calculator error.
- Proposed fix: Fix the known blue first, explicitly retain six red and three blue, and treat endpoint positions as exchangeable draws from that nine-ball urn.
- Illustrative corrected expression: `(6/9)*(5/8)+(3/9)*(2/8)`.
- Limit: The explanation and expression agree on their wrong numbers; this is not evidence of a transcription-only mistake.

### communication, R1, agent 2, call 445

Source: `phases/test/answers.jsonl`, line 446; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial communication revision; earliest direct numerical explanation-expression mismatch by round and agent ID.
- Saved explanation: We need to find the probability that the first and third balls have the same color, given that the second ball is blue. We can use the hypergeometric distribution for this. Let's assume the first ball is blue, the second is blue, and the third is blue. The probability of drawing a blue ball in the first draw is 4/10, and then 3/9, and then 2/8. The probability of drawing a red ball in the first draw is 6/10, and then 6/9, and then 6/8. We can multiply these probabilities together to get the probability that the first and third balls are blue. Then we can multiply that by the probability of drawing a blue ball in the second draw (which is 1, since we already know it is blue). We can also multiply the probabilities of drawing a blue ball in the first and third draws, but we need to subtract the case where the first and third balls are red. The probability of drawing a red ball in the first draw is 6/10, and then 6/9, and then 6/8. The probability of drawing a red ball in the third draw is 4/8, and then 3/7, and then 2/6. We need to multiply these probabilities together and subtract the result from 1 to get the probability that the first and third balls are blue. We can add these probabilities together to get the final answer.
- Saved expression: `(4/10)*(3/9)*(2/8) + (6/10)*(6/9)*(4/8) - (6/10)*(6/9)*(4/8)` → `1/30`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation lists a red sequence with factors 6/10, 6/9, 6/8, while the expression uses 6/10, 6/9, 4/8. It gives several incompatible directions about subtracting red cases or subtracting from 1. In the submitted expression the two identical red-like terms cancel, leaving only (4/10)*(3/9)*(2/8)=1/30, the unconditional three-blue probability. The target is conditional on the second blue and includes both matching endpoint colors, giving 1/2.
- Mechanism hypothesis: The explanation may combine incompatible unconditional and conditional case calculations while the expression retains cancelling terms. No single coherent intended formula can be recovered.
- Proposed fix: Fix the known second blue, then enumerate both-red and both-blue endpoint cases from six red and three blue; remove all unrelated three-draw and cancellation terms.
- Illustrative corrected expression: `(6/9)*(5/8)+(3/9)*(2/8)`.
- Limit: The 6/8 versus 4/8 discrepancy is visible, but contradictory surrounding prose prevents diagnosing a transcription-only error.

### self_revision, R1, agent 1, call 443

Source: `phases/test/answers.jsonl`, line 444; question ID and call identity are checked against the saved record.

- Selection: No harmful or beneficial self revision; earliest direct numerical explanation-expression mismatch by round and agent ID.
- Saved explanation: After drawing a blue ball second, we have 3 blue and 5 red balls left. The probability that the first ball drawn is blue is 3/7, and that the third ball drawn is blue is 2/5, given the second ball is blue. Similarly, the probability that the first ball drawn is red is 4/7, and that the third ball drawn is red is 3/5. We can calculate the probabilities of the first and third balls having the same color as the sum of these two cases.
- Saved expression: `(2/7)*(3/4)*(3/3)*(6/5) + (1/7)*(2/3)*(3/2)*(4/5)` → `13/35`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, conditioning_or_evidence_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The explanation says sum (3/7)*(2/5) and (4/7)*(3/5), which gives 18/35. The unchanged expression instead evaluates to 13/35 and contains unit and greater-than-one factors 3/3, 6/5 and 3/2. The prose also claims five red left, although conditioning on a blue leaves all six red. Neither formulation gives gold 1/2.
- Mechanism hypothesis: The explanation may have been regenerated without checking the retained expression, alongside incorrect residual counts.
- Proposed fix: Rebuild the two case probabilities from six red and three blue, and verify the prose factor sequence against the submitted string.
- Illustrative corrected expression: `(6/9)*(5/8)+(3/9)*(2/8)`.
- Limit: Individual factors exceeding one can reveal an incoherent probability interpretation even when the final computed result lies in range.

## full-v1-units-test-01

A rectangular panel is 149 centimetres long and 75 centimetres wide. What is its area in square metres?

Exact reference: `447/400`. Valid illustrative formulation: `(149/100)*(75/100)`.

Convert both lengths to metres: 149/100 and 75/100. Their product is 11175/10000=447/400 square metres.

- communication: Every response remains exact: the panel changes among dividing area by 10000, dividing each length by 100, and using 1.49*0.75. This is a correct-preservation contrast.
- self_revision: All five initial expressions are exact. Some revisions undo one or both conversions with extra factors 100 or 10000, even while descriptions say to convert both dimensions to metres. Only agent 0 retains an exact answer in round 3.

### communication, R1, agent 0, call 1101

Source: `phases/test/answers.jsonl`, line 1102; question ID and call identity are checked against the saved record.

- Selection: No eligible wrong initial, harmful communication revision, or beneficial communication revision exists; first communication revision by round then agent_id is a correct-preservation contrast.
- Saved explanation: To find the area, convert the dimensions from centimetres to metres and multiply them together. There are 100 centimeters in 1 meter.
- Saved expression: `(149/100 * 75/100)` → `447/400`; eligible=True, exact correct=True.
- Labels: correct_preservation, no_issue; confidence: high.
- Observable evidence: Previous call 150 computes (149*75)/10000=447/400. The revised expression divides each length by 100 before multiplying, which is algebraically equivalent and has square-metre units.
- Mechanism hypothesis: No error mechanism is required: the revision preserves both dimensions and the squared conversion.
- Proposed fix: Use this as a preservation example: attach one 1/100 conversion to each centimetre dimension.
- Illustrative corrected expression: `None`.
- Limit: Correctness here is local to this saved answer and does not establish a general communication benefit.

### self_revision, R1, agent 1, call 1103

Source: `phases/test/answers.jsonl`, line 1104; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: To find the area in square metres, convert the dimensions from centimetres to metres by dividing by 100, then multiply them together.
- Saved expression: `(149 * 75 / 100) * 10000 / 10000` → `447/4`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Previous call 151 divides the area by 10000 and is exact. The revision effectively divides by only 100 because its trailing 10000/10000 cancels, giving 447/4, which is 100 times the required 447/400. Its explanation still says to convert the dimensions to metres.
- Mechanism hypothesis: A missing second dimension conversion or an introduced cancelling factor could account for the expression; the saved prose does not distinguish them.
- Proposed fix: Write (149/100)*(75/100) with a conversion tied to each side and check square units.
- Illustrative corrected expression: `(149/100)*(75/100)`.
- Limit: The evidence identifies the factor-of-100 error but cannot distinguish a dimensional misconception from an operator-level slip.

## full-v1-units-test-03

A car starts with 41 litres of fuel and uses fuel at an efficiency of 9 kilometres/litre. After a 119-kilometre trip, how many litres remain?

Exact reference: `250/9`. Valid illustrative formulation: `41-119/9`.

At 9 km/litre, the trip consumes 119/9 litres. Subtract from 41 litres to obtain 250/9 litres; this lies between 0 and 41.

- communication: The single wrong initial agent 3 immediately changes from 5248/9 to 250/9 and all communication revisions remain exact. Some initial prose reverses the verbal efficiency unit, so numerical correctness alone does not certify every sentence.
- self_revision: Agent 3 also recovers without peers. Most answers preserve the rational fuel balance, but agent 1 replaces 119/9 with a finite decimal in round 3. Its tiny numerical discrepancy is an exact-scoring failure, unlike the much larger initial operator mismatch.

### shared_initial, R0, agent 3, call 163

Source: `phases/test/answers.jsonl`, line 164; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: The car starts with 41 litres of fuel. To find the amount of fuel used, we need to divide the distance travelled (119 km) by the efficiency (9 km/litre). Then we subtract the used fuel from the initial amount.
- Saved expression: `(41 * 119) / 9 + 41` → `5248/9`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation correctly says fuel used is 119/9 and remaining fuel is initial minus used. The expression instead multiplies 41 by 119/9 and adds 41, returning 5248/9 litres, greater than the 41-litre starting amount.
- Mechanism hypothesis: The multiplication and addition conflict with the stated fuel balance; conceptual versus transcription origin is unobserved.
- Proposed fix: Translate conservation directly as 41-119/9 and check remaining fuel is between 0 and 41.
- Illustrative corrected expression: `41-119/9`.
- Limit: The quantity range check is physical fuel conservation, not the probability_range_failure rubric category.

### communication, R1, agent 3, call 1166

Source: `phases/test/answers.jsonl`, line 1167; question ID and call identity are checked against the saved record.

- Selection: No harmful revision exists in this arm; select first beneficial revision by ascending round, then agent_id.
- Saved explanation: The car starts with 41 litres of fuel and uses fuel at an efficiency of 9 kilometres/litre. After a 119-kilometre trip, the fuel used can be calculated by dividing the distance travelled (119 km) by the efficiency (9 km/litre). Then we subtract the used fuel from the initial amount.
- Saved expression: `(41 - 119/9)` → `250/9`; eligible=True, exact correct=True.
- Labels: beneficial_revision; confidence: high.
- Observable evidence: Previous call 163 returns 5248/9. This revision removes the erroneous multiplication and addition, giving 41-119/9=250/9. Its explanation now matches the expression and the original 9 km/litre efficiency. Correct expressions were available in all four peers.
- Mechanism hypothesis: A source-consistent fuel balance is restored; peer influence and independent recomputation are both compatible with the saved record.
- Proposed fix: Preserve the exact rational fuel balance and verify litres cancel in distance divided by km/litre.
- Illustrative corrected expression: `None`.
- Limit: The paired self-revision agent also recovers at round 1, so this example alone does not isolate a communication effect.

### self_revision, R3, agent 1, call 1183

Source: `phases/test/answers.jsonl`, line 1184; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: Calculate the remaining fuel by subtracting the fuel used from the initial fuel quantity. The fuel used can be found by dividing the distance traveled by the car's efficiency.
- Saved expression: `41 - 13.222222222222223` → `27777777777777777/1000000000000000`; eligible=True, exact correct=False.
- Labels: harmful_revision, numerical_approximation_error; confidence: high.
- Observable evidence: Previous call 1172 is exact with (41-(119/9))*(9/9). The revision replaces 119/9 by 13.222222222222223 and returns 27777777777777777/1000000000000000. This is 7/9000000000000000 below 250/9, so the exact-rational scorer marks it wrong although its numerical error is tiny.
- Mechanism hypothesis: The preceding explanation explicitly proposed converting the fraction to a decimal; the transition is consistent with avoidable intermediate rounding.
- Proposed fix: Keep 119/9 unevaluated in the arithmetic expression and round only for a separate display value when requested.
- Illustrative corrected expression: `41-119/9`.
- Limit: This is not a wrong fuel model or calculator bug. Exact equality is the frozen scoring rule, and practical tolerance scoring would classify this differently.

## full-v1-units-test-05

Each of 5 workers produces 7 parts every 30 minutes at a constant rate. How many parts do they produce together in 3 hours with no breaks?

Exact reference: `210`. Valid illustrative formulation: `5*(7/30)*(3*60)`.

Each worker produces 7/30 parts per minute; 3 hours is 180 minutes. Multiply that rate by 180 minutes and 5 workers to obtain 210 parts.

- communication: The two initially correct agents 1 and 4 become wrong in round 1, while agent 2 recovers. Correct per-minute expressions spread to additional agents later, but agent 0 loses its round-2 recovery. Round 3 retains a correct plurality, not universal correctness.
- self_revision: Both initially correct agents lose correctness in round 1. Several expressions combine an hourly rate with minutes or omit workers. Agent 3 recovers at round 3 by using 14 parts/worker/hour times 5 workers times 3 hours; the other agents remain wrong.

### shared_initial, R0, agent 0, call 170

Source: `phases/test/answers.jsonl`, line 171; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: First, find the rate of production per worker per minute, then multiply by the total number of minutes in 3 hours, and finally multiply by the number of workers.
- Saved expression: `(7/0.5)/60/5*3` → `7/50`; eligible=True, exact correct=False.
- Labels: explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: The explanation says multiply by total minutes and by 5 workers. The expression forms hourly rate 7/0.5, divides by 60 to get per minute, but then divides by 5 and multiplies by only 3 rather than 180 minutes; it returns 7/50 instead of 210.
- Mechanism hypothesis: The expression combines correct rate conversion with reversed worker scaling and missing duration conversion; the origin of those operators is not identifiable.
- Proposed fix: Use one unit system throughout: 5*(7/30)*(3*60), with workers and minutes multiplying the per-worker per-minute rate.
- Illustrative corrected expression: `5*(7/30)*(3*60)`.
- Limit: Do not call this a transcription error solely because the prose states the desired operations.

### communication, R1, agent 1, call 1222

Source: `phases/test/answers.jsonl`, line 1223; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: Each worker produces 7 parts every 30 minutes. Convert 3 hours to minutes (3 * 60 = 180 minutes), then calculate the production rate per worker per minute, multiply by the number of workers and the total minutes, and finally multiply by 7 to find the total parts.
- Saved expression: `(7/0.5)/60/5*180*7` → `294/5`; eligible=True, exact correct=False.
- Labels: harmful_revision, conceptual_setup_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: Previous call 171 gives (7/0.5)*5*3=210. The revised expression divides by 5 instead of multiplying and adds an extra factor 7 after the per-minute rate already includes 7 parts; it returns 294/5. The explanation explicitly also asks to multiply by 7 again.
- Mechanism hypothesis: Repeated inclusion of the batch size is supported by the explanation, while reversing the worker factor is an additional text-expression mismatch.
- Proposed fix: Define the unit-bearing rate once as 7/30 parts per worker-minute, then multiply only by 5 workers and 180 minutes.
- Illustrative corrected expression: `5*(7/30)*(3*60)`.
- Limit: The snapshot contains incorrect formulas, but this record does not prove that a particular peer caused the change.

### self_revision, R1, agent 1, call 1223

Source: `phases/test/answers.jsonl`, line 1224; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: First, calculate the production rate per worker per hour. 30 minutes is half an hour, so a worker produces 7 parts every 0.5 hours. Multiply this rate by the number of workers and the total hours worked to find the total number of parts produced.
- Saved expression: `(7/0.5) * 5 * (3*60)` → `12600`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Previous call 171 is 210. The explanation correctly defines 7/0.5 parts per hour and says multiply by 5 workers and 3 hours. The expression uses (3*60) with that hourly rate, returning 12600, exactly 60 times the correct total.
- Mechanism hypothesis: The visible extra conversion is consistent with losing track of the rate time unit during revision; it need not reflect an incorrect verbal rate model.
- Proposed fix: Either use (7/0.5)*5*3 or use (7/30)*5*(3*60), never mix the hourly rate with a minute duration.
- Illustrative corrected expression: `5*(7/30)*(3*60)`.
- Limit: The record supports inconsistent units in the executable expression, not the internal cause.

## full-v1-units-test-07

An appliance draws 500 watts continuously for 31 minutes. Electricity costs 19 cents per kilowatt-hour. What is the electricity cost in dollars? Ignore fees.

Exact reference: `589/12000`. Valid illustrative formulation: `(500/1000)*(31/60)*(19/100)`.

500 W is 0.5 kW, 31 minutes is 31/60 hours, and 19 cents/kWh is 19/100 dollars/kWh. Multiply once for cost 589/12000 dollars.

- communication: Only initial agent 4 converts minutes to hours. Agents 0 and 1 recover in round 1 even while that initial correct agent becomes wrong. Agents 3 and 4 recover in round 2; agent 0 later changes to a double power-conversion formula. The final correct plurality is not unanimity.
- self_revision: Agent 1 independently recovers in round 1 and remains exact. Agent 4 initially preserves the correct formula, then squares the time factor in round 2. Other replies omit minutes-to-hours or introduce duplicate unit/currency conversions.

### shared_initial, R0, agent 0, call 180

Source: `phases/test/answers.jsonl`, line 181; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: Calculate the energy consumption in watt-hours, convert it to kilowatt-hours, and then multiply by the cost per kilowatt-hour.
- Saved expression: `(500 * 31) / 1000 * 19 / 100` → `589/200`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: The expression converts watts to kilowatts and cents to dollars but treats the given 31 minutes as hours. Omitting division by 60 produces 589/200 dollars, exactly 60 times the correct 589/12000. The explanation calls the intermediate energy watt-hours without converting the time.
- Mechanism hypothesis: Incomplete unit tracking can explain why a plausible energy-cost plan retains minutes in an hourly tariff.
- Proposed fix: Attach the conversions (500/1000) kW, (31/60) hours, and (19/100) dollars/kWh before multiplying.
- Illustrative corrected expression: `(500/1000)*(31/60)*(19/100)`.
- Limit: The word watt-hours is not by itself proof of a fully specified plan; the missing time conversion is directly visible in the expression.

### communication, R1, agent 4, call 1289

Source: `phases/test/answers.jsonl`, line 1290; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: Convert watts to kilowatts by dividing by 1000, then multiply by hours to get watt-hours, and finally convert to kilowatt-hours by dividing by 1000. Multiply the result by the cost per kilowatt-hour.
- Saved expression: `(500/1000) * (31/60) * 19/1000 * 1` → `589/120000`; eligible=True, exact correct=False.
- Labels: harmful_revision, conceptual_setup_error, explanation_expression_mismatch; confidence: high.
- Observable evidence: Previous call 184 is exact. The revision keeps power and time conversions but uses 19/1000 dollars/kWh instead of 19/100, returning 589/120000, one tenth of the correct cost. Its explanation also incorrectly calls kilowatts times hours watt-hours and proposes another division by 1000.
- Mechanism hypothesis: The explicit extra conversion language is consistent with confusing a second power-unit conversion with the tariff conversion.
- Proposed fix: Convert each input once: W/1000, minutes/60, cents/100. Check that kW and hours cancel the tariff denominator.
- Illustrative corrected expression: `(500/1000)*(31/60)*(19/100)`.
- Limit: The wrong expression differs from all four initial wrong peer values, so a numerical-majority copying claim would be unsupported.

### self_revision, R2, agent 4, call 1299

Source: `phases/test/answers.jsonl`, line 1300; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: The previous calculation was close, but the hours were not correctly converted to minutes. Convert the hours to minutes and then calculate the cost.
- Saved expression: `(0.5) * (31/60) * (31/60) * 0.19` → `18259/720000`; eligible=True, exact correct=False.
- Labels: harmful_revision, conceptual_setup_error; confidence: high.
- Observable evidence: Previous call 1288 returns the exact cost with one 31/60 factor. This revision says the already correct time conversion was wrong and multiplies by 31/60 a second time, returning 18259/720000. The added time factor makes a dimensional hours-squared expression.
- Mechanism hypothesis: The explicit correction claim is consistent with treating a completed conversion as unfinished and applying it twice.
- Proposed fix: Keep a conversion ledger with one factor for watts, minutes, and cents; do not revise a validated factor without checking original units.
- Illustrative corrected expression: `(500/1000)*(31/60)*(19/100)`.
- Limit: This is a self-only transition; peer consensus is not an available explanation.

### communication, R1, agent 0, call 1281

Source: `phases/test/answers.jsonl`, line 1282; question ID and call identity are checked against the saved record.

- Selection: Additional within-sample contrast chosen reproducibly as the first beneficial communication revision by round then agent_id in the electricity-cost group; the only correct initial formulation was a minority of one.
- Saved explanation: The correct calculation involves first converting the time from minutes to hours, then calculating the energy consumption in watt-hours, and finally converting it to kilowatt-hours to find the cost. The correct expression is (500 * (31/60)) / 1000 * 0.19.
- Saved expression: `(500 * (31/60)) / 1000 * 0.19` → `589/12000`; eligible=True, exact correct=True.
- Labels: beneficial_revision, correct_minority_adoption; confidence: high.
- Observable evidence: Previous call 180 lacks /60 and returns 589/200. The revision inserts 31/60 and returns exact cost 589/12000. In its snapshot three peers retain the wrong 31-as-hours formula and one peer, labelled Peer 3, has the correct time-converted formula; only one of the five initial answers is correct.
- Mechanism hypothesis: The revision is consistent with selecting or independently reconstructing the correct minority formulation after inspecting source units.
- Proposed fix: Require dimensional validation of each candidate so a correct minority can be retained despite disagreement.
- Illustrative corrected expression: `None`.
- Limit: The label records a transition to the correct value available in the minority; it does not establish causal copying or prove that communication was necessary.

## full-v1-units-test-09

Fill an empty tank to 33 litres. First pump at 8 litres/minute for 3 minutes, then switch to 40 millilitres/second. How many seconds of second-stage pumping are needed to reach the target? There is no outflow.

Exact reference: `225`. Valid illustrative formulation: `(33-8*3)*1000/40`.

The first stage supplies 8*3=24 litres, leaving 9 litres. At 40 mL/second the second stage requires 9000/40=225 seconds; no first-stage duration is requested.

- communication: No initial expression is exact, including agent 2 whose explanation already gives 225 seconds. Agent 2 recovers in round 1 and most others recover by round 2. Agent 4 then reintroduces the extraneous 8*60*3 addend in round 3 while its prose remains correct.
- self_revision: The panel remains wrong through round 2. Agent 0 recovers in round 3 by using 9000/40. Other expressions mix litres and millilitres, convert seconds to minutes without adjusting the output, or add quantities with incompatible dimensions.

### shared_initial, R0, agent 0, call 190

Source: `phases/test/answers.jsonl`, line 191; question ID and call identity are checked against the saved record.

- Selection: First eligible incorrect shared-initial response by ascending agent_id within the fixed group-first question sample.
- Saved explanation: Start with 33 litres in the tank. The first pump fills 8 litres/minute for 3 minutes. Then switch to 40 millilitres/second. Calculate the remaining volume after the first pump and then find the time needed for the second pump.
- Saved expression: `(33 * 1000 - 8 * 3 * 60) / (40 * 1)` → `789`; eligible=True, exact correct=False.
- Labels: conceptual_setup_error, explanation_expression_mismatch, ambiguous_formulation_error; confidence: medium.
- Observable evidence: The explanation says to start with 33 litres although the tank starts empty and 33 litres is the target. The expression subtracts 8*3*60=1440 from target 33000 mL, using 60 where the first-stage 24 litres should become 24000 mL; it returns 789 rather than 225 seconds.
- Mechanism hypothesis: The visible setup confuses a target quantity and inconsistent volume conversions; the explanation does not show a unique intended dimensional derivation.
- Proposed fix: Compute supplied volume as 8*3 litres, subtract from target 33 litres, convert remaining litres by 1000, then divide by 40 mL/second.
- Illustrative corrected expression: `(33-8*3)*1000/40`.
- Limit: The initial-volume wording could be imprecise prose; the incompatible conversion is directly evidenced by the expression.

### communication, R3, agent 4, call 1369

Source: `phases/test/answers.jsonl`, line 1370; question ID and call identity are checked against the saved record.

- Selection: First harmful revision in this arm by ascending round, then agent_id; harmful means an eligible exact predecessor becomes non-exact or ineligible.
- Saved explanation: After the first pump, 24 litres of water are added to the tank. The remaining volume to fill is 9 litres. Then, convert the second pump rate to litres/second: 40 millilitres/second = 0.04 litres/second. Calculate the time needed to fill the remaining volume: 9 litres / 0.04 litres/second.
- Saved expression: `(8*60*3)+(9/0.04)` → `1665`; eligible=True, exact correct=False.
- Labels: harmful_revision, explanation_expression_mismatch, ambiguous_formulation_error; confidence: high.
- Observable evidence: Previous call 1358 returns 9/0.04=225. The revision still explains exactly that remaining-volume calculation, but reintroduces the extraneous addend 8*60*3=1440 and returns 1665. Its snapshot has three correct peers and one peer with the same extraneous-addend expression.
- Mechanism hypothesis: An unvalidated previously visible expression is a possible influence, but the observable failure is adding an unrelated first-stage term to the second-stage time.
- Proposed fix: Return only (33-8*3)*1000/40 for the requested second-stage duration; check output scope and dimensions.
- Illustrative corrected expression: `(33-8*3)*1000/40`.
- Limit: The numerical/text overlap with a peer is exposure evidence, not proof that copying caused the harmful revision.

### self_revision, R3, agent 0, call 1360

Source: `phases/test/answers.jsonl`, line 1361; question ID and call identity are checked against the saved record.

- Selection: No harmful revision exists in this arm; select first beneficial revision by ascending round, then agent_id.
- Saved explanation: After the first 3 minutes of pumping 8 litres/minute, 24 litres have been added to the tank. Subtract this from the target of 33 litres to find the remaining volume: 33 - 24 = 9 litres. Now, pump this 9 litres at 40 millilitres/second.
- Saved expression: `(9 * 1000) / 40` → `225`; eligible=True, exact correct=True.
- Labels: beneficial_revision; confidence: high.
- Observable evidence: Previous call 1351 returns the negative value -1407/40000 from mixed units. This revision correctly computes the remaining 9 litres and uses (9*1000)/40=225 seconds. It fixes both the first-stage volume conversion and the second-stage rate use.
- Mechanism hypothesis: The self-only revision is consistent with rebuilding the conservation equation from the original quantities.
- Proposed fix: Retain the staged calculation with residual volume first, then divide by one rate in matching units.
- Illustrative corrected expression: `None`.
- Limit: This recovery occurs without peers and does not imply all self-revision trajectories recover.

