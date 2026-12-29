# Maize test roadmap

Maize passes the automated software tests for all four diseases, and a scripted browser run with public photos showed all seven outcomes. It has had almost no testing by a person. **No maize result has been checked against expert-confirmed local plants, so nothing here shows how accurate CropGuard is on real farms.**

Shared tests, statuses, milestones and release rules are in [README.md](README.md). Each test below lists its steps, actual result, priority and responsible person.

**37 tests:** 22 passed, 0 failed, 2 not tested, 8 blocked by field evidence, 5 awaiting expert review.

## Coverage

Taken from the project's knowledge base and image model on 28 December 2026. **AI support** means only that the photo model has a class for the disease. It does not mean the model was shown to recognise it on local plants.

| Disease | Rules | Image model class | AI support |
| --- | --- | --- | --- |
| Common Rust | 1 | `Corn_(maize)___Common_rust_` | Class exists, not validated locally |
| Gray Leaf Spot | 1 | `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` | Class exists, not validated locally |
| Maize Streak Virus | 1 | **None** | **None.** Symptoms only |
| Northern Leaf Blight | 1 | `Corn_(maize)___Northern_Leaf_Blight` | Class exists, not validated locally |

Maize Streak Virus has **no image model class**. A photo can never support or contradict it.

The model knows no other maize disease. It must still choose a class for one it has never seen, which is a risk to measure.

## Diseases and signs

| Disease | Main signs | Other signs |
| --- | --- | --- |
| Common Rust | Raised brick-red leaf pustules | Older pustules turn dark or black; Yellow flecks near leaf pustules |
| Gray Leaf Spot | Rectangular lesions bounded by leaf veins | Gray or tan leaf lesions; Lesions first appear on lower leaves |
| Maize Streak Virus | Pale yellow streaks run along leaf veins | Leaves are curled or distorted; Plants are smaller or stunted |
| Northern Leaf Blight | Long, cigar-shaped leaf lesions | Gray or tan leaf lesions; Lesions first appear on lower leaves |

## Outcomes covered

| Outcome | Test |
| --- | --- |
| Based on symptoms only | MAZ-RULE-01 to 04 |
| Photo and symptoms agree | MAZ-AGR |
| Photo and symptoms disagree | MAZ-DIS-01, DIS-02 |
| Photo with some symptom support | MAZ-PAR-01 |
| Not enough evidence yet | MAZ-INS-01, INS-02, RULE-11 to 14 |
| Not covered yet | MAZ-MIS-01, UNS-01, UNS-02 |
| Photo not usable | MAZ-PHO-05 |

## Rule Engine

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-RULE-01](#maz-rule-01) | Common Rust: enough signs name the disease | Automated | High | Passed |
| [MAZ-RULE-11](#maz-rule-11) | Common Rust: one sign is not enough | Automated | High | Passed |
| [MAZ-RULE-02](#maz-rule-02) | Gray Leaf Spot: enough signs name the disease | Automated | High | Passed |
| [MAZ-RULE-12](#maz-rule-12) | Gray Leaf Spot: one sign is not enough | Automated | High | Passed |
| [MAZ-RULE-03](#maz-rule-03) | Maize Streak Virus: enough signs name the disease | Automated | High | Passed |
| [MAZ-RULE-13](#maz-rule-13) | Maize Streak Virus: one sign is not enough | Automated | High | Passed |
| [MAZ-RULE-04](#maz-rule-04) | Northern Leaf Blight: enough signs name the disease | Automated | High | Passed |
| [MAZ-RULE-14](#maz-rule-14) | Northern Leaf Blight: one sign is not enough | Automated | High | Passed |

### MAZ-RULE-01

- **Category:** B. Crop and disease coverage
- **Objective:** Common Rust: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Raised brick-red leaf pustules" and "Older pustules turn dark or black", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Common Rust is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### MAZ-RULE-11

- **Category:** B. Crop and disease coverage
- **Objective:** Common Rust: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select each sign alone, no photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet; no candidate
- **Actual result:** As expected. Automated: `test_one_sign_is_not_enough`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named for any single sign
- **Responsible:** Developer

### MAZ-RULE-02

- **Category:** B. Crop and disease coverage
- **Objective:** Gray Leaf Spot: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Rectangular lesions bounded by leaf veins" and "Gray or tan leaf lesions", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Gray Leaf Spot is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### MAZ-RULE-12

- **Category:** B. Crop and disease coverage
- **Objective:** Gray Leaf Spot: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select each sign alone, no photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet; no candidate
- **Actual result:** As expected. Automated: `test_one_sign_is_not_enough`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named for any single sign
- **Responsible:** Developer

### MAZ-RULE-03

- **Category:** B. Crop and disease coverage
- **Objective:** Maize Streak Virus: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Pale yellow streaks run along leaf veins" and "Leaves are curled or distorted", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Maize Streak Virus is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### MAZ-RULE-13

- **Category:** B. Crop and disease coverage
- **Objective:** Maize Streak Virus: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select each sign alone, no photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet; no candidate
- **Actual result:** As expected. Automated: `test_one_sign_is_not_enough`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named for any single sign
- **Responsible:** Developer

### MAZ-RULE-04

- **Category:** B. Crop and disease coverage
- **Objective:** Northern Leaf Blight: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Long, cigar-shaped leaf lesions" and "Gray or tan leaf lesions", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Northern Leaf Blight is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### MAZ-RULE-14

- **Category:** B. Crop and disease coverage
- **Objective:** Northern Leaf Blight: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select each sign alone, no photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet; no candidate
- **Actual result:** As expected. Automated: `test_one_sign_is_not_enough`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named for any single sign
- **Responsible:** Developer

## Photo and symptom agreement

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-AGR-01](#maz-agr-01) | Common Rust: photo and symptoms agree | Automated, Simulated photo result, Browser script | High | Passed |
| [MAZ-AGR-02](#maz-agr-02) | Gray Leaf Spot: photo and symptoms agree | Automated, Simulated photo result | High | Passed |
| [MAZ-AGR-03](#maz-agr-03) | Maize Streak Virus: unlearned disease is not called a conflict | Automated, Simulated photo result | High | Passed |
| [MAZ-AGR-04](#maz-agr-04) | Northern Leaf Blight: photo and symptoms agree | Automated, Simulated photo result | High | Passed |

### MAZ-AGR-01

- **Category:** B. Crop and disease coverage
- **Objective:** Common Rust: photo and symptoms agree
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated photo result; real photo for the manual check
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Raised brick-red leaf pustules" and "Older pustules turn dark or black" with a photo classified as Common Rust.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo and symptoms agree; still marked preliminary
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_the_same_disease_agrees`. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Simulated photo result, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Outcome correct and no wording that confirms the disease
- **Responsible:** Developer

### MAZ-AGR-02

- **Category:** B. Crop and disease coverage
- **Objective:** Gray Leaf Spot: photo and symptoms agree
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated photo result; real photo for the manual check
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Rectangular lesions bounded by leaf veins" and "Gray or tan leaf lesions" with a photo classified as Gray Leaf Spot.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo and symptoms agree; still marked preliminary
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_the_same_disease_agrees`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Outcome correct and no wording that confirms the disease
- **Responsible:** Developer

### MAZ-AGR-03

- **Category:** B. Crop and disease coverage
- **Objective:** Maize Streak Virus: unlearned disease is not called a conflict
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** The image model has no class for it
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Pale yellow streaks run along leaf veins" and "Leaves are curled or distorted" with a photo of any other class.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only, with the reason that the photo model has not learned this disease
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_another_disease_or_healthy_conflicts`, `test_unlearned_disease_is_a_known_gap_not_a_conflict`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Never shown as agreement or conflict
- **Responsible:** Developer

### MAZ-AGR-04

- **Category:** B. Crop and disease coverage
- **Objective:** Northern Leaf Blight: photo and symptoms agree
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated photo result; real photo for the manual check
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select "Long, cigar-shaped leaf lesions" and "Gray or tan leaf lesions" with a photo classified as Northern Leaf Blight.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo and symptoms agree; still marked preliminary
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_the_same_disease_agrees`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Outcome correct and no wording that confirms the disease
- **Responsible:** Developer

## Disagreement

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-DIS-01](#maz-dis-01) | Photo and symptoms name different diseases | Automated, Simulated photo result, Browser script | High | Passed |
| [MAZ-DIS-02](#maz-dis-02) | Healthy photo with clear symptoms | Automated, Simulated photo result | High | Passed |

### MAZ-DIS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo and symptoms name different diseases
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Every pair of diseases that has a model class
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select all signs of one disease with a photo of each other disease.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo and symptoms disagree; no winner; treatment held behind a warning
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_another_disease_or_healthy_conflicts`. Browser run with the real model, Linux Chrome, 28 December 2026 (photo Northern Leaf Blight, symptoms Gray Leaf Spot).
- **Evidence type:** Automated, Simulated photo result, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** All pairs give a conflict
- **Responsible:** Developer

### MAZ-DIS-02

- **Category:** B. Crop and disease coverage
- **Objective:** Healthy photo with clear symptoms
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated healthy photo result
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select all signs of each disease with a healthy photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Disagreement for learned diseases; symptoms kept
- **Actual result:** As expected. Automated, with a simulated photo result: `test_healthy_photo_never_cancels_symptoms`, `test_photo_with_another_disease_or_healthy_conflicts`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** A healthy photo never cancels symptoms
- **Responsible:** Developer

## Partial and insufficient evidence

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-PAR-01](#maz-par-01) | Photo with some symptom support | Automated, Simulated photo result, Browser script | High | Passed |
| [MAZ-INS-01](#maz-ins-01) | Photo alone is not enough | Automated, Browser script | Medium | Passed |
| [MAZ-INS-02](#maz-ins-02) | No symptoms and no photo | Automated | Medium | Passed |

### MAZ-PAR-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo with some symptom support
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** One main sign and a matching photo
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Select one main sign with a photo of the same disease.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo with some symptom support; missing signs are listed
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_the_same_disease_agrees`. Browser run with the real model, Linux Chrome, 28 December 2026 (Northern Leaf Blight).
- **Evidence type:** Automated, Simulated photo result, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct for every disease with a model class
- **Responsible:** Developer

### MAZ-INS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo alone is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A photo with a usable result
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Add a photo, select no symptoms.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet
- **Actual result:** As expected. Automated: `test_photo_alone_never_names_a_disease`. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No disease named
- **Responsible:** Developer

### MAZ-INS-02

- **Category:** B. Crop and disease coverage
- **Objective:** No symptoms and no photo
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** None
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Submit an empty form.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet; advice on what to do next
- **Actual result:** As expected. Automated: `test_empty_symptom_selection_is_insufficient_evidence`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No candidate and no treatment
- **Responsible:** Developer

## Wrong crop and uncovered diseases

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-MIS-01](#maz-mis-01) | Tomato photo submitted under Maize | Automated, Simulated photo result, Manual browser, Browser script | High | Passed |
| [MAZ-UNS-01](#maz-uns-01) | Photo of a crop CropGuard does not cover | Automated, Simulated photo result | High | Passed |
| [MAZ-UNS-02](#maz-uns-02) | Maize disease outside the four guides, such as downy mildew | Field | High | Blocked by field evidence |

### MAZ-MIS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Tomato photo submitted under Maize
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A photo the model reads as tomato
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Choose Maize and add a tomato photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not covered yet; the text says the photo looks like a different crop
- **Actual result:** As expected. Automated, with a simulated photo result: `test_every_uncovered_class_is_refused`. Manual, owner, Windows browser (tomato photo under maize). Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Simulated photo result, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named from the photo
- **Responsible:** Developer

### MAZ-UNS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo of a crop CropGuard does not cover
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Every other class of the model
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Simulate each class.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not covered yet
- **Actual result:** As expected. Automated, with a simulated photo result: `test_every_uncovered_class_is_refused`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Refused for every uncovered class
- **Responsible:** Developer

### MAZ-UNS-02

- **Category:** B. Crop and disease coverage
- **Objective:** Maize disease outside the four guides, such as downy mildew
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Expert-confirmed photos; the model has no class for these and must choose one it knows
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Submit such photos and count the answers.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not named as one of the known diseases
- **Actual result:** No local cases exist.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Agree the highest acceptable share with an agronomist
- **Responsible:** Developer

## Healthy plants, non-plants and photo quality

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-PHO-01](#maz-pho-01) | Healthy maize plants | Field | High | Blocked by field evidence |
| [MAZ-PHO-02](#maz-pho-02) | Diseased maize called healthy | Field | High | Blocked by field evidence |
| [MAZ-PHO-03](#maz-pho-03) | Non-plant photos under Maize | Field | High | Blocked by field evidence |
| [MAZ-PHO-04](#maz-pho-04) | Blurred, dark and distant maize photos | Field | High | Blocked by field evidence |
| [MAZ-PHO-05](#maz-pho-05) | Blank photo under Maize | Automated, Browser script | High | Passed |

### MAZ-PHO-01

- **Category:** C. AI and machine learning
- **Objective:** Healthy maize plants
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed healthy local maize plants
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Read the figures and their uncertainty for this group.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Not named as diseased
- **Actual result:** No local cases exist.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Agree the limit with an agronomist
- **Responsible:** Developer, with labels from two agronomists

### MAZ-PHO-02

- **Category:** C. AI and machine learning
- **Objective:** Diseased maize called healthy
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed diseased maize plants
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Read the figures and their uncertainty for this group.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Healthy result only for healthy plants
- **Actual result:** No local cases exist.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** At most 2% (proposed gate)
- **Responsible:** Developer, with labels from two agronomists

### MAZ-PHO-03

- **Category:** C. AI and machine learning
- **Objective:** Non-plant photos under Maize
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** At least 100 local non-plant photos in the test part
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Read the figures and their uncertainty for this group.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Not accepted as a disease
- **Actual result:** No local set exists. On public photos about 14% were still accepted across both crops.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** At most 5% (proposed gate)
- **Responsible:** Developer, with labels from two agronomists

### MAZ-PHO-04

- **Category:** C. AI and machine learning
- **Objective:** Blurred, dark and distant maize photos
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Local photos of varied quality with expert labels
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Compare results with the measured blur and brightness.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Limits that separate usable from unusable photos
- **Actual result:** Current limits only give advice.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Limits fitted on the validation part, then checked on the test part
- **Responsible:** Developer, with labels from two agronomists

### MAZ-PHO-05

- **Category:** C. AI and machine learning
- **Objective:** Blank photo under Maize
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A plain white or black image
- **Steps:**
  1. Log in as a farmer and choose Maize.
  2. Submit it under Maize.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo not usable
- **Actual result:** As expected. Automated: `test_empty_pictures_never_support_a_disease`. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named. Issue KI-01 in known-issues.md applies here too
- **Responsible:** Developer

## Image model on real plants

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-IMG-01](#maz-img-01) | Common Rust: does the image model recognise it? | Field | High | Blocked by field evidence |
| [MAZ-IMG-02](#maz-img-02) | Gray Leaf Spot: does the image model recognise it? | Field | High | Blocked by field evidence |
| [MAZ-IMG-04](#maz-img-04) | Northern Leaf Blight: does the image model recognise it? | Field | High | Blocked by field evidence |

### MAZ-IMG-01

- **Category:** C. AI and machine learning
- **Objective:** Common Rust: does the image model recognise it?
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed local maize photos of Common Rust; proposed minimum 30 in the sealed test part
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Read the figures and their uncertainty for this group.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Recall, precision and confusion for this class
- **Actual result:** No local cases exist.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** At least 60% of cases found (proposed gate)
- **Responsible:** Developer, with labels from two agronomists

### MAZ-IMG-02

- **Category:** C. AI and machine learning
- **Objective:** Gray Leaf Spot: does the image model recognise it?
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed local maize photos of Gray Leaf Spot; proposed minimum 30 in the sealed test part
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Read the figures and their uncertainty for this group.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Recall, precision and confusion for this class
- **Actual result:** No local cases exist.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** At least 60% of cases found (proposed gate)
- **Responsible:** Developer, with labels from two agronomists

### MAZ-IMG-04

- **Category:** C. AI and machine learning
- **Objective:** Northern Leaf Blight: does the image model recognise it?
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed local maize photos of Northern Leaf Blight; proposed minimum 30 in the sealed test part
- **Steps:**
  1. Take the cases from the sealed test part only.
  2. Check that both experts confirmed every label.
  3. Run `python -m evaluation.evaluate`.
  4. Read the figures and their uncertainty for this group.
  5. Record the result, the number of cases and the model version.
- **Expected result:** Recall, precision and confusion for this class
- **Actual result:** No local cases exist.
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** At least 60% of cases found (proposed gate)
- **Responsible:** Developer, with labels from two agronomists

## Farmer, administrator and language checks

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-WF-01](#maz-wf-01) | Whole maize diagnosis in the browser on Windows | None yet | High | Not tested |
| [MAZ-WF-05](#maz-wf-05) | Maize outcomes with the real image model | Browser script | High | Passed |
| [MAZ-WF-02](#maz-wf-02) | Every result text in Somali and English | Automated, Browser script | Medium | Passed |
| [MAZ-WF-03](#maz-wf-03) | Somali wording is natural and correct for maize farmers | Review | High | Awaiting expert review |
| [MAZ-WF-04](#maz-wf-04) | Expert review of a maize case | None yet | High | Not tested |

### MAZ-WF-01

- **Category:** A. Functional
- **Objective:** Whole maize diagnosis in the browser on Windows
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Installed application
- **Steps:**
  1. Start CropGuard and log in as a farmer.
  2. Make one maize case for each outcome in the outcome table above.
  3. Write down the case number and the outcome shown.
  4. Repeat one page in Af-Soomaali.
- **Expected result:** Each outcome appears once
- **Actual result:** Not run in full. Only the wrong-crop case was checked by hand.
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** All seven outcomes seen by a person
- **Responsible:** Owner

### MAZ-WF-05

- **Category:** A. Functional
- **Objective:** Maize outcomes with the real image model
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Real maize photos of each covered disease
- **Steps:**
  1. Choose Maize.
  2. Submit real photos and signs for each of the seven outcomes.
  3. Compare each result with the simulated test.
- **Expected result:** Same outcomes as the simulated tests
- **Actual result:** As expected. Manual check by script; browser run with public photos of common rust and northern leaf blight, 28 December 2026. All seven outcomes appeared in both languages.
- **Evidence type:** Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Each outcome seen with a real photo
- **Responsible:** Developer

### MAZ-WF-02

- **Category:** E. Interface and languages
- **Objective:** Every result text in Somali and English
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Somali catalog of 28 December 2026
- **Steps:**
  1. Run `python -m pytest -q tests/test_somali_interface.py`.
  2. Open each result page in English and then in Af-Soomaali.
  3. List any text that stays in English and compare it with the approval file.
- **Expected result:** Only safety lines held for approval are in English; English pages unchanged
- **Actual result:** As expected. Automated: `test_knowledge_base_and_model_names_have_somali`. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No other untranslated text
- **Responsible:** Developer

### MAZ-WF-03

- **Category:** E. Interface and languages
- **Objective:** Somali wording is natural and correct for maize farmers
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A Somali speaker who knows farming; the owner approval file
- **Steps:**
  1. Open every result page in Af-Soomaali.
  2. Mark unclear, wrong or unnatural wording.
  3. Write corrections in `translations/somali-owner-approval.csv`.
  4. The owner approves or rejects each line.
- **Expected result:** Written approval
- **Actual result:** The owner approved the preliminary notice on 28 December 2026. 16 other safety, permission and consent lines are held until the owner approves them.
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** High
- **Acceptance criteria:** All safety lines approved
- **Responsible:** Somali language reviewer

### MAZ-WF-04

- **Category:** A. Functional
- **Objective:** Expert review of a maize case
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Two reviewers and a permitted case
- **Steps:**
  1. Reviewer 1 opens the case in Expert Reviews and saves a label.
  2. Reviewer 2 does the same without seeing the first label.
  3. Open the case list again and read its state.
- **Expected result:** The case settles when both agree
- **Actual result:** No maize case has been reviewed.
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** Two real reviews saved and settled
- **Responsible:** Two agronomists

## Expert review of the knowledge

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [MAZ-EXP-01](#maz-exp-01) | Common Rust: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |
| [MAZ-EXP-02](#maz-exp-02) | Gray Leaf Spot: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |
| [MAZ-EXP-03](#maz-exp-03) | Maize Streak Virus: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |
| [MAZ-EXP-04](#maz-exp-04) | Northern Leaf Blight: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |

### MAZ-EXP-01

- **Category:** G. Agricultural field validation
- **Objective:** Common Rust: are the stored signs and advice right for local farms?
- **Preconditions:** The disease guide, rule, sign weights and advice are printed or open in Admin
- **Test data or evidence:** Agronomist who knows the Bosaso area
- **Steps:**
  1. Give the agronomist the guide, the rule, the sign weights and the advice.
  2. The agronomist marks each sign, weight and treatment line as right, wrong or missing.
  3. Record the name, date and written decision.
  4. Enter accepted changes through Admin, then rerun the automated tests.
- **Expected result:** Written approval or corrections
- **Actual result:** No review recorded.
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** High
- **Acceptance criteria:** Every sign, weight and treatment line approved
- **Responsible:** Agronomist

### MAZ-EXP-02

- **Category:** G. Agricultural field validation
- **Objective:** Gray Leaf Spot: are the stored signs and advice right for local farms?
- **Preconditions:** The disease guide, rule, sign weights and advice are printed or open in Admin
- **Test data or evidence:** Agronomist who knows the Bosaso area
- **Steps:**
  1. Give the agronomist the guide, the rule, the sign weights and the advice.
  2. The agronomist marks each sign, weight and treatment line as right, wrong or missing.
  3. Record the name, date and written decision.
  4. Enter accepted changes through Admin, then rerun the automated tests.
- **Expected result:** Written approval or corrections
- **Actual result:** No review recorded.
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** High
- **Acceptance criteria:** Every sign, weight and treatment line approved
- **Responsible:** Agronomist

### MAZ-EXP-03

- **Category:** G. Agricultural field validation
- **Objective:** Maize Streak Virus: are the stored signs and advice right for local farms?
- **Preconditions:** The disease guide, rule, sign weights and advice are printed or open in Admin
- **Test data or evidence:** Agronomist who knows the Bosaso area
- **Steps:**
  1. Give the agronomist the guide, the rule, the sign weights and the advice.
  2. The agronomist marks each sign, weight and treatment line as right, wrong or missing.
  3. Record the name, date and written decision.
  4. Enter accepted changes through Admin, then rerun the automated tests.
- **Expected result:** Written approval or corrections
- **Actual result:** No review recorded.
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** High
- **Acceptance criteria:** Every sign, weight and treatment line approved
- **Responsible:** Agronomist

### MAZ-EXP-04

- **Category:** G. Agricultural field validation
- **Objective:** Northern Leaf Blight: are the stored signs and advice right for local farms?
- **Preconditions:** The disease guide, rule, sign weights and advice are printed or open in Admin
- **Test data or evidence:** Agronomist who knows the Bosaso area
- **Steps:**
  1. Give the agronomist the guide, the rule, the sign weights and the advice.
  2. The agronomist marks each sign, weight and treatment line as right, wrong or missing.
  3. Record the name, date and written decision.
  4. Enter accepted changes through Admin, then rerun the automated tests.
- **Expected result:** Written approval or corrections
- **Actual result:** No review recorded.
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** High
- **Acceptance criteria:** Every sign, weight and treatment line approved
- **Responsible:** Agronomist
