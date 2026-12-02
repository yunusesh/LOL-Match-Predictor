# League Draft Predictor Test Plan

1. **Dataset**

The dataset, *Patch 25.14+ League of Legends Ranked Games*, was obtained from Kaggle and contains approximately **100,000 match records**. It will be used to train and test the Random Forest model for predicting match outcomes. 

In the dataset, the data has a lot of extra data and complexity that we do not need here.  
The original formatting (only including draft data) looks like:

| Attribute | Expected Data Type  | Description  |
| :---- | :---- | :---- |
| gameID  | float | Unique match identifier. |
| participants | List: Player | A list of the 10 participants of the match, with all the draft data for each player. |
| teamId | int | Identifies which team the player is on. |
| lane | string | Identifies the player’s role (Top, Jungle, Middle, Bottom, Support). |
| summoner1Id | int | Summoner spell slot 1 identifier. |
| summoner2Id | int | Summoner spell slot 2 identifier. |
| styles | List: Selection  | A list containing the primary and secondary runes a player selected. |
| primaryStyle | int | Unique primary rune identifier. |
| secondaryStyle | int | Unique secondary rune identifier. |
| championId | Int  | Unique champion identifier. |
| teams | List: Team | A list containing the two teams, their bans, and a “win” boolean. |
| bans | List: int | A list containing a team’s champion bans. |
| win | bool | A boolean indicating whether the team won the match. |

Since there is a lot of data, we simplified it for our model by creating a “DraftSlot” object indicating all of the player data.

| Attribute | Expected Data Type | Description |
| :---- | :---- | :---- |
| slotId | int  | Indicator of the player’s position on the team (1-5). |
| team | teamSide | Enum (Blue, Red) Identifies which team the player is on. |
| role  | string | Indicates what role the player is playing (Top, Jungle, Middle, Bottom, Support). |
| championId | int | Unique champion identifier. |
| build | Build | Build object including primaryRune, secondaryRune, summoner spell 1, and summoner spell 2\. |
| isBan | boolean | Boolean indicating whether the player’s turn is to ban or to pick. |
| isLocked | boolean | Boolean indicating whether the player’s slot is locked. |
| pickOrder | int | Unique identifier of the player’s turn in the draft. |

Then, our final HistoricalMatch object looks a lot simpler.

| Attribute | Expected Data Type | Description |
| :---- | :---- | :---- |
| matchId | int | Unique match identifier. |
| winner | teamSide | Enum (Blue, Red) indicating which team won. |
| blueTeam | List: DraftSlot | A list of every player on the blue team in the draft. |
| redTeam | List: DraftSlot | A list of every player on the red team in the draft. |

### **1.2 Training and testing**

The dataset contains approximately 100,000 historical League of Legends matches. We plan to use an 80/20 split, allocating approximately 80,000 matches (80%) for training and 20,000 matches (20%) for testing. The training set will be used to train the Random Forest and its Decision Trees, while the testing set will evaluate the model's ability to predict outcomes on previously unseen matches. The split will be performed at the match level to prevent the same match from appearing in both sets.

2. **Test Cases**

**Test Fixtures**

The unit tests below share the mock data. All IDs are the Riot API IDs used in the Kaggle Patch dataset. When a match is loaded, teamId 100 becomes BLUE and teamId 200 becomes RED, and teamPosition UTILITY becomes the Support role.

**ID key.** 

Runes (called perks in the dataset) are tied to IDs.

Rune trees: 8000 Precision, 8100 Domination, 8200 Sorcery, 8300 Inspiration, 8400 Resolve. Summoner spells: 3 Exhaust, 4 Flash, 6 Ghost, 7 Heal, 11 Smite, 12 Teleport, 14 Ignite.

**Feature encoding.** 

A FeatureVector holds 50 Float values. The index of a value is (teamOffset \+ roleIndex) × 5 \+ field, where teamOffset is 0 for Blue and 5 for Red; 

roleIndex is Top 0, Jungle 1, Middle 2, Bottom 3, Support 4;

field is championId 0, primaryRuneId 1, secondaryRuneId 2, spell1Id 3, spell2Id 4\. 

An empty selection is encoded as \-1.0. Bans are tracked in the draft state but are not features. HistoricalDataset.featureCount \= 50\.

**Draft D1 (complete draft).** 

A mock ranked game in the dataset's format:

matchId 5328471187

winner \= BLUE.

| Pick | Team / slot | Role | Champion (ID) | Runes (primary / secondary) | Spells | Features |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| 1 | Blue / 2 | Jungle | Vi (254) | 8000 / 8100 | 4 / 11 | 5–9 |
| 2 | Red / 2 | Jungle | Lee Sin (64) | 8000 / 8100 | 4 / 11 | 30–34 |
| 3 | Red / 3 | Middle | Ahri (103) | 8100 / 8200 | 4 / 14 | 35–39 |
| 4 | Blue / 3 | Middle | Orianna (61) | 8200 / 8300 | 4 / 12 | 10–14 |
| 5 | Blue / 4 | Bottom | Jinx (222) | 8000 / 8200 | 4 / 7 | 15–19 |
| 6 | Red / 4 | Bottom | Ezreal (81) | 8000 / 8300 | 4 / 7 | 40–44 |
| 7 | Red / 5 | Support | Lux (99) | 8200 / 8300 | 4 / 14 | 45–49 |
| 8 | Blue / 5 | Support | Thresh (412) | 8400 / 8300 | 4 / 14 | 20–24 |
| 9 | Blue / 1 | Top | K'Sante (897) | 8400 / 8300 | 4 / 12 | 0–4 |
| 10 | Red / 1 | Top | Darius (122) | 8000 / 8400 | 4 / 6 | 25–29 |

**Bans (D1–D3).** Blue: 157 Yasuo, 238 Zed, 234 Viego, 145 Kai'Sa, 111 Nautilus. Red: 799 Ambessa, 59 Jarvan IV, 134 Syndra, 110 Varus, 526 Rell. For D1, unavailable holds these 10 bans plus the 10 picks (20 IDs).

**Draft D2 (incomplete draft).** D1 stopped after pick 6: currentTurn \= 7, isComplete \= false. Picks 7–10 (Lux, Thresh, K'Sante, Darius) are empty, so the Blue Top, Blue Support, Red Top and Red Support slots have championId \= \-1 and no build.

unavailable holds 16 IDs (10 bans \+ 6 picks).

**Draft D3 (recommendation draft).** D1 with the Blue Support slot (Thresh) set to isLocked \= false; every other slot is locked. The requesting team is BLUE. The recommendation tests use a mock prediction model whose baseline for D3 is blueWinProbability \= 0.46 (a predicted loss).

**Expected vector E2 (D2 encoded).** \[0–4\] \-1, \-1, \-1, \-1, \-1 · \[5–9\] 254, 8000, 8100, 4, 11 · \[10–14\] 61, 8200, 8300, 4, 12 · \[15–19\] 222, 8000, 8200, 4, 7 · \[20–24\] \-1 ×5 · \[25–29\] \-1 ×5 · \[30–34\] 64, 8000, 8100, 4, 11 · \[35–39\] 103, 8100, 8200, 4, 14 · \[40–44\] 81, 8000, 8300, 4, 7 · \[45–49\] \-1 ×5.

**Dataset M20.** 20 mock HistoricalMatch records in the Kaggle format with matchIds 5300000001–5300000020: 11 BLUE wins and 9 RED wins.

* Full data: training size \= floor(0.8 × N) and testing size \= N − floor(0.8 × N), which is 80,000 / 20,000 when N \= 100,000.

## **1\. RandomForest::Predict**

**Scenario:** The forest passes the D1 feature vector to every decision tree, counts the BLUE and RED votes and turns the vote share into win probabilities. Case B is called twice with the same vector.

**Inputs**

* **Case A:** a mock RandomForest with treeCount \= 5 and isModelLoaded \= true. Its trees return BLUE, BLUE, RED, BLUE, BLUE.  
* **Case B:** the trained model (treeCount \= 101, maxDepth \= 12).  
* **Feature vector:** D1 encoded.  
* **Known outcome:** BLUE (D1 winner).

**Expected outcome**

* **A:** PredictionResult {predictedOutcome \= BLUE, blueWinProbability \= 0.80, redWinProbability \= 0.20, confidenceScore \= 0.80}.  
* **B:** Both probabilities (r1 and r2) are between 0.0 and 1.0 and sum to 1.0. predictedOutcome is the side with the higher probability.  
* Both calls return identical results.

**Assertions**

```java
// A
assertEquals(BLUE, r.predictedOutcome)
assertEquals(0.80, r.blueWinProbability); assertEquals(0.20, r.redWinProbability)
// B
assertEquals(1.0, r.blueWinProbability + r.redWinProbability)
assertEquals(r.blueWinProbability > 0.5 ? BLUE : RED, r.predictedOutcome)
assertEquals(r1, r2)
```

## **2\. DecisionTree::Predict**

**Scenario:** The tree compares each vector's values with the node thresholds, goes left when the value is less than or equal to the threshold and right otherwise, and stops at a leaf, whose predictedClass it returns.

**Inputs**

* **Tree T1:** the root splits on feature 5 (Blue Jungle championId) at 200.0. Its left child is a RED leaf. Its right child splits on feature 35 (Red Middle championId) at 110.0, with a BLUE leaf on the left and a RED leaf on the right.  
* **Vector V1:** D1 (f\[5\] \= 254 Vi, f\[35\] \= 103 Ahri). Known outcome: BLUE.  
* **Vector V2:** D1 with f\[5\] \= 64 (Lee Sin).  
* **Vector V3:** D1 with f\[35\] \= 268 (Azir).  
* **Vector V4**: D1 with f\[5\] \= 200.0.

**Expected outcome**

* **V1:** 254 \> 200 goes right, then 103 ≤ 110 goes left: BLUE.  
* **V2:** 64 ≤ 200 goes left: RED.  
* **V3:** goes right, then 268 \> 110 goes right: RED.  
* **V4:** goes left, then 200 \<= 200 goes left: RED.  
* The input vectors are not modified.

**Assertions**

```java
assertEquals(BLUE, t1.predict(v1))
assertEquals(RED, t1.predict(v2))
assertEquals(RED, t1.predict(v3))
assertEquals(RED, t1.predict(v4))
```

**3\. AIDraftBot::chooseBestCandidate**

**Scenario:** The Optimal bot adds each candidate to a copy of D2 in the Red Support slot, encodes the copy, sends it to the prediction model and keeps the candidate with the highest RED win probability.

**Inputs**

* **Bot:** mode \= OPTIMAL, drafting for RED.  
* **Draft:** D2 at currentTurn \= 7 (Red Support pick), unavailable \= 16 IDs.  
* **Candidates:** \[99 Lux, 89 Leona, 201 Braum, 25 Morgana\].  
* **Case A mock model (redWinProbability):** Lux 0.47, Leona 0.53, Braum 0.51, Morgana 0.44.  
* **Case B mock model:** Lux 0.48, Leona 0.46, Braum 0.45, Morgana 0.41 (no candidate wins).

**Expected outcome**

* **A:** returns 89 (Leona, 0.53). It has the highest probability and turns the predicted loss into a win.  
* **B:** no candidate reaches 0.50, so the bot returns the best one: 99 (Lux, 0.48).  
* The model is called exactly 4 times (once per candidate).  
* D2 is unchanged: currentTurn \= 7, Red Support championId \= \-1, unavailable size \= 16\.

**Assertions**

```java
assertEquals(89, botA.chooseBestCandidate(candidates, d2))
assertEquals(99, botB.chooseBestzCandidate(candidates, d2))
assertFalse(d2.unavailable.contains(result))
verify(mockModel, times(4)).predict(any())
assertEquals(d2Snapshot, d2)
```

## **4\. PredictionController::encodeDraft**

**Scenario:** The controller turns each slot of the in-progress draft into its 5 features, in the fixed index order, and writes \-1.0 for each field of the empty slots.

**Inputs**

* **Controller:** a PredictionController instance.  
* **Draft:** D2.  
* **Expected vector:** E2.  
* **Second draft:** D1.

**Expected outcome**

* A FeatureVector with exactly 50 values that equals E2: 30 filled values and 20 values of \-1.0 (indices 0–4, 20–24, 25–29 and 45–49).  
* The 10 bans do not appear in the vector, and D2 is not modified.  
* D1 encodes to 50 values with no \-1.0 entries.

**Assertions**

```java
assertNotNull(fv)
assertEquals(50, fv.features.size())
assertEquals(E2, fv.features)   // element by element
assertEquals(20, count(fv.features, -1.0))
assertEquals(254.0, fv.getFeature(5)); assertEquals(-1.0, fv.getFeature(20))
assertEquals(0, count(encodeDraft(d1).features, -1.0))
```

## **5\. RecommendationController::generateRecommendations**

**Scenario:** The controller gets the current win probability, retrieves the candidate changes, scores each one with the model and keeps those that reach 0.50 or more. It ranks them by ease of change (RUNE\_SWAP, then SPELL\_SWAP, then CHAMPION\_SWAP), breaking ties by higher win probability. Then the rank 1 recommendation is applied.

**Inputs**

* **Draft:** D3 (requesting team BLUE). Mock model's blueWinProbability \= 0.46.  
* **Case B:** the same draft with every candidate scored 0.49 or lower.  
* **Mock scores for the candidates from evaluateDraftChanges:**

| Type | Slot | Change | blueWinProbability |
| ----- | ----- | ----- | ----- |
| RUNE\_SWAP | 4 (Jinx) | secondary 8200 → 8300 | 0.49 |
| SPELL\_SWAP | 1 (K'Sante) | 12 → 14 | 0.51 |
| SPELL\_SWAP | 3 (Orianna) | 12 → 14 | 0.52 |
| CHAMPION\_SWAP | 5 | Thresh 412 → Braum 201 | 0.55 |
| The other 56 candidates | — | — | 0.46 or lower |

**Expected outcome**

A RecoveryPlan with recoveryFound \= true, currentOutcome \= 0.46 and 3 recommendations:

| Rank | Type | Slot | Change | blueWinProbability |
| ----- | ----- | ----- | ----- | ----- |
| 1 | SPELL\_SWAP | 3 | "12" → "14" | 0.52 |
| 2 | SPELL\_SWAP | 1 | "12" → "14" | 0.51 |
| 3 | CHAMPION\_SWAP | 5 | "412" → "201" | 0.55 |

* The rune swap (0.49) is left out because it does not reach a win.  
* Applying rank 1 sets Orianna's spell2Id to 14, and the new prediction is BLUE (0.52).  
* **B:** recoveryFound \= false and the recommendation list is empty.

**Assertions**

```java
assertNotNull(plan); assertTrue(plan.recoveryFound)
assertEquals(0.46, plan.currentOutcome)
assertEquals(3, plan.recommendations.size())
assertEquals(List.of(1, 2, 3), ranks); assertEquals(List.of(3, 1, 5), targetSlotIds)
assertTrue(no recommendation has type RUNE_SWAP)
// After applyRecommendation(d3, rank1):
assertEquals(14, orianna.build.spell2Id); assertEquals(BLUE, predict(newDraft).predictedOutcome)
// B
assertFalse(plan.recoveryFound); assertTrue(plan.recommendations.isEmpty())
```

## **6\. RecommendationController::evaluateDraftChanges**

**Scenario:** The method goes through every Blue slot and every selection, replaces it with each allowed alternative from the catalog and returns each valid result as a DraftAdjustment candidate.

**Inputs**

* **Draft:** D3 (requesting team BLUE; only the Blue Support slot is unlocked).  
* **Mocked catalog:** champions {412 Thresh, 201 Braum, 89 Leona, 111 Nautilus}; rune trees {8000, 8100, 8200, 8300, 8400}; spells {3, 4, 7, 11, 12, 14}.  
* **Rules:** one change per candidate; champion swaps only in unlocked slots; primary and secondary rune trees must differ; no duplicate spells; Smite only in Jungle, and the Jungle keeps Smite.

**Expected outcome**

A List of 60 candidates:

| Type | Count | How it adds up |
| ----- | ----- | ----- |
| CHAMPION\_SWAP | 2 | Thresh → Braum 201 or Leona 89; Nautilus 111 is banned |
| SPELL\_SWAP | 28 | 6 each for Top, Middle, Bottom and Support (3 allowed spells × 2 spell slots); 4 for Jungle (Flash → 3, 7, 12 or 14\) |
| RUNE\_SWAP | 30 | 6 per slot × 5 slots (3 primary \+ 3 secondary options) |

Red slots and D3 itself are unchanged.

**Assertions**

```java
assertNotNull(list); assertEquals(60, list.size())
assertEquals(2, count(CHAMPION_SWAP)); assertEquals(28, count(SPELL_SWAP)); assertEquals(30, count(RUNE_SWAP))
assertTrue(no candidate recommends "111" or any ID in d3.unavailable)
assertTrue(no candidate has primary == secondary rune, duplicate spells, or Smite outside Jungle)
assertTrue(every targetSlotId is a Blue slot from 1 to 5)
assertEquals(d3Snapshot, d3)
```

## **7\. TreeNode::Evaluate**

**Scenario:** N1 reads the value at index 30 and compares it with 100.0. It returns its left child when the value is less than or equal to the threshold, and its right child otherwise. A leaf returns itself.

**Inputs**

* Node N1: featureID \= 30 (Red Jungle championId), threshold \= 100.0, left \= leaf L (RED), right \= leaf R (BLUE).  
* Vector V1: D1 (f\[30\] \= 64, Lee Sin).  
* Vector V2: D1 with f\[30\] \= 104 (Graves).  
* Vector V3: D1 with f\[30\] \= 100.0 (exactly the threshold).  
* Leaf call: L.evaluate(V1).

**Expected outcome**

* V1: 64 ≤ 100 returns L.  
* V2: 104 \> 100 returns R.  
* V3: 100.0 ≤ 100.0 returns L.  
* Leaf: returns L itself.

**Assertions**

```java
assertSame(L, n1.evaluate(v1))
assertSame(R, n1.evaluate(v2))
assertSame(L, n1.evaluate(v3))
assertSame(L, L.evaluate(v1))
```

**8\. HistoricalDataset::getBootstrapSample**

**Scenario:** The dataset draws a sample of matches with replacement, using the random generator passed in, and returns it as a new HistoricalDataset without changing the original records.

**Inputs**

* **Dataset**: M20 (20 matches, matchIds 5300000001–5300000020).  
* **Case A** (mock random generator): sampleSize \= 20; nextInt(20) returns, in order: 0, 4, 4, 7, 12, 19, 19, 19, 2, 8, 15, 11, 4, 0, 6, 17, 13, 9, 3, 10\.  
* **Case B** (real random generator): new Random(42), sampleSize \= 20, run 1,000 times.

**Expected outcome**

* A: The sample is exactly the matches at those 20 indices, in that order: 5300000001, 5300000005, 5300000005, 5300000008, …  
* A, duplicates and gaps: the sample has 15 unique matches. Index 4 (5300000005) and index 19 (5300000020) appear 3 times each, and index 0 (5300000001) appears twice. Five matches are never picked: 5300000002, 5300000006, 5300000015, 5300000017 and 5300000019\.  
* A, labels: each sampled match keeps its original winner.  
* B: every sample has 20 matches, all from M20. The average number of unique matches per sample is between 12.3 and 13.3. The theory says 20 × (1 − (19/20)²⁰) ≈ 12.83.  
* M20 is unchanged: still 20 records in their original order.

**Assertions**

```java
// A
assertEquals(expectedIdsA, idsOf(sampleA))            // the 20 IDs, in order
assertEquals(15, new HashSet<>(idsOf(sampleA)).size())
assertEquals(3, frequency(idsOf(sampleA), 5300000005L))
assertEquals(3, frequency(idsOf(sampleA), 5300000020L))
assertEquals(2, frequency(idsOf(sampleA), 5300000001L))
assertTrue(disjoint(idsOf(sampleA), List.of(5300000002L, 5300000006L, 5300000015L, 5300000017L, 5300000019L)))
// B
for each sample: assertEquals(20, s.size()); assertTrue(m20Ids.containsAll(idsOf(s)))
assertTrue(avgUnique >= 12.3 && avgUnique <= 13.3)
```

### **9\. HistoricalDataset::maskDraft**

**Scenario:** The dataset makes a copy of a complete historical match, uses the random generator to choose which slots to empty, sets those slots to championId \= \-1 with no build, and returns the copy with the original matchId and winner. The original match is not changed.

(this is how incomplete draft data is dealt with)

**Inputs**

* **Match:** D1 (complete, matchId 5328471187, winner \= BLUE).  
* **Case A:** slotsToBlank \= 4\. A mock random generator's `nextInt(10)` returns 0, 4, 4, 5, 9\. The repeated 4 tests that duplicate picks are skipped.  
* **Case B:** slotsToBlank \= 10, with a real `new Random(42)`.

**Expected outcome**

* **A:** slots 0, 4, 5 and 9 (Blue Top K'Sante, Blue Support Thresh, Red Top Darius, Red Support Lux) are emptied. The second 4 is skipped, so `nextInt` is called 5 times for 4 slots.  
* **A:** the masked copy encodes to exactly **E2**, because these are the same 4 slots that are empty in D2.  
* **A:** the other 6 slots are identical to D1. matchId \= 5328471187 and winner \= BLUE.  
* **B:** all 10 slots are emptied, so the copy encodes to 50 values of \-1.0. winner is still BLUE.  
* **All cases:** the original D1 is unchanged and still has all 10 picks.

**Assertions**

```java
PredictionController pc = new PredictionController();

// A
HistoricalMatch maskedA = dataset.maskDraft(d1, 4, mockRng);
assertNotSame(d1, maskedA)
assertEquals(5328471187L, maskedA.matchId); assertEquals(BLUE, maskedA.winner)
assertEquals(E2, pc.encodeSlots(maskedA.blue, maskedA.red).features)      // element by element
assertEquals(4, countEmptySlots(maskedA))
for each blanked slot: assertEquals(-1, s.championId); assertNull(s.build)
for each other slot: assertEquals(d1Slot, maskedSlot)
verify(mockRng, times(5)).nextInt(10)
// B
HistoricalMatch maskedC = dataset.maskDraft(d1, 10, new Random(42));
assertEquals(50, count(pc.encodeSlots(maskedB.blue, maskedB.red).features, -1.0))
assertEquals(BLUE, maskedB.winner)

```

3. **System-wise Testing**

**System Requirement 1.1: Offline Model Training & Pipeline**  
**Objective:** Verify that the system can train and validate a Random Forest model using historical League of Legends match data. 

| Test Scenario | Expected Result | Verification Method |
| :---- | :---- | :---- |
| Load and train using a valid historical match dataset. | The model trains successfully and becomes available for predictions. | Verify that training is complete successfully, and the model is properly loaded. |
| Dataset contains missing, duplicated, or invalid records.  | Preprocessing handles or rejects invalid records according to the defined rules. | Verify that missing data is filled accordingly, duplicated data is deleted, and invalid records are removed. |
| Train with an empty dataset.  | Training is rejected without crashing. | Verify that an error is thrown instead of a crash. |
| Validate trained model using match data. | Model generates predictions that can be compared with actual winners  | Check prediction results and evaluation output. |

### **System Requirement 1.2: Real-Time Live Draft Prediction** 

**Objective:** Verify that users can manually select champions, runes, and spells and receive updated win probabilities throughout drafting.

| Test Scenario | Expected Result | Verification Method |
| :---- | :---- | :---- |
| The user starts a new draft. | Empty draft board initializes successfully. | Verify that the empty currentDraftState object exists in the backend. |
| The user selects a valid champion. | Selection is saved and the predicted outcome updates. | Verify that the UI matches the backend draft state. Verify that the predicted outcome properly updates considering the new selection.  |
| The user changes a rune or summoner spell.  | Selection is saved and the predicted outcome updates. | Verify that the UI matches the backend draft state. Verify that the predicted outcome properly updates considering the new selection.  |
| The user requests a prediction with an incomplete draft. | The system generates an outcome without requiring all selections. | Verify that the predicted outcome is generated. |
| The user attempts to select an unavailable champion. | Invalid selection is rejected and draft remains unchanged. | Verify that the UI and backend do not update with the invalid selection. |
| The user completes all draft selections. | Final prediction is displayed. | Verify completed draft and predicted outcome. |

**System Requirement 2: Draft Recommendations**   
**Objective:** Verify that the system evaluates possible draft changes and recommends adjustments that improve the team's predicted win probability. 

| Test Scenario | Expected Result | Verification Method |
| :---- | :---- | :---- |
| The User requests recommendations for a valid draft. | The system evaluates possible changes and returns a RecoveryPlan. | Verify that a RecoveryPlan is returned with a list of possible recommendations. |
| Multiple beneficial recommendations are available. | The system returns a list of recommendations, ranked by ease of substitution (less changes and lower impact changes are prioritized). | Verify that the returned list contains valid recovery plans that will turn a loss into  a win. Compare candidate scores and recommendation order to confirm the list order prioritizes recommendations properly. |
| No beneficial adjustments exist.  | System returns a RecoveryPlan object with no recommendation list, and recoveryFound \= false. | Verify that the RecoveryPlan object has recoveryFound \== false, and that there is no list of recommendations returned. |
| The User applies a valid recommendation.  | The system updates the draft and outputs the new predicted outcome of a win. | Verify that the applied recommendation changes the draft, and the new predicted outcome to a win. |
| Recommended change conflicts with an unavailable champion. | The system rejects the recommendation and does not end up in the final RecoveryPlan. | Verify that the draft is not updated, and the RecoveryPlan object does not contain the invalid recommendation.  |
| A draft is already predicted to result in a win. | The system does not recommend any changes because the precondition is not met. | Submit a draft with a predicted win result and verify that the recommendation feature is not executed. |

**System Requirement 3: AI Draft Practice**  
**Objective:** Verify that users can practice drafting against an AI opponent using Random and Optimal selection modes.

| Test Scenario | Expected Result | Verification Method |
| :---- | :---- | :---- |
| The user initiates a new Draft session with the AI bot and selects a mode. | The system initializes a blank draft state with the correct AI mode loaded (random or optimal), and begins the drafting sequence. | Verify that the empty draft state is generated, the correct AI mode is loaded, and the selected difficulty is correctly loaded. Verify that the draft sequence begins. |
| The draft reaches the AI bot’s turn while Random mode is selected. | The AI selects a random champion, with random runes and random summoner spells. | Verify that the champion selected is random, and that the selection is available (not already picked or banned).  |
| The draft reaches the AI bot’s turn while Optimal mode is selected. | The AI evaluates available selections through the prediction model and selects the best option, or the option that will result in a win. | Verify that the selection made is the optimal, or one of the optimal choices, by evaluating the available selections independently from the bot. Verify that the selection is available. |

# 

4. # **Acceptance Testing for Non-Functional Requirements**

**Non-Functional Requirement 1: Performance / Latency**

* Requirement: The backend response time must remain under 2.0 seconds for 95% of requests.  
* Test method: Run automated performance test scripts to measure backend response times under simulated load.  
* Verification Criteria: Verification is achieved if   
  * Pass Condition: When evaluating test logs, the latency is less than 2 seconds (\<2.0s) for at least 95% of requests.  
  * Fail Condition: The system takes 2.0 seconds (\>=2.0s) or longer to return a win probability for more than 5% of the simulated draft updates.

**Non-Functional Requirement 2: Usability**

* Requirement: 60% of test participants must complete a draft setup without assistance and without encountering navigation errors, and rate the usability of the interface.  
* Test Method: User Acceptance Testing (UAT) sessions using a sample group of test users performing mock drafts.  
* Verification Criteria: Verification is achieved if  
  * Pass Condition: Out of a sample of 10 users, at least 6 users successfully lock in a 10-champion draft without asking for help, and rate the usability of the interface above a score of 6\.  
  * Fail Condition: Out of a sample of 10 users, fewer than 6 users successfully lock in a 10-champion draft without asking for help, or fewer than 6 users rate the usability of the interface above a 6 out of 10\.

**Non-Functional Requirement 3: Machine Learning Predictive Accuracy**

* Requirement: The prediction model must demonstrate at least 55% predictive accuracy across all test runs.  
* Test Method: Using K-Fold cross-validation performed on a held-out dataset of historical League of Legends matches.  
* Verification Criteria: Verification is achieved if  
  * Pass Condition: The mean predictive accuracy across all folds is \>= 55%.  
  * Fail Condition: The model’s predictive accuracy drops to 55% or lower on the held-out evaluation data, indicating it is not yet reliable enough for competitive use.