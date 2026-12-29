# Tomato test roadmap

Tomato has the most evidence so far: all four diseases pass the automated software tests, and the owner checked most outcomes by hand. **No tomato result has been checked against expert-confirmed local plants, so nothing here shows how accurate CropGuard is on real farms.**

Shared tests, statuses, milestones and release rules are in [README.md](README.md). Each test below lists its steps, actual result, priority and responsible person.

**38 tests:** 24 passed, 1 failed, 1 not tested, 7 blocked by field evidence, 5 awaiting expert review.

## Coverage

Taken from the project's knowledge base and image model on 28 December 2026. **AI support** means only that the photo model has a class for the disease. It does not mean the model was shown to recognise it on local plants.

| Disease | Rules | Image model class | AI support |
| --- | --- | --- | --- |
| Bacterial Wilt | 1 | **None** | **None.** Symptoms only |
| Early Blight | 1 | `Tomato___Early_blight` | Class exists, not validated locally |
| Late Blight | 2 | `Tomato___Late_blight` | Class exists, not validated locally |
| Tomato Yellow Leaf Curl Virus | 2 | `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | Class exists, not validated locally |

Bacterial Wilt has **no image model class**. A photo can never support or contradict it.

The model also knows Bacterial Spot, Leaf Mold, Septoria Leaf Spot, Spider Mites (Two-Spotted Spider Mite), Target Spot, Tomato Mosaic Virus. CropGuard has no approved guide for these, so it reports them as not covered.

## Diseases and signs

| Disease | Main signs | Other signs |
| --- | --- | --- |
| Bacterial Wilt | Plants wilt suddenly; Stem vascular tissue is brown | Wilted leaves initially remain green |
| Early Blight | Spots have concentric rings | Dark spots start on lower leaves; Leaves yellow around spots |
| Late Blight | Irregular water-soaked leaf lesions; White growth appears under leaves | Firm brown lesions on fruit |
| Tomato Yellow Leaf Curl Virus | Young leaves curl upward; Young leaves turn yellow | Flowers drop before fruit set; Plants are stunted or bushy |

## Outcomes covered

| Outcome | Test |
| --- | --- |
| Based on symptoms only | TOM-RULE-01 to 04 |
| Photo and symptoms agree | TOM-AGR |
| Photo and symptoms disagree | TOM-DIS-01, DIS-02 |
| Photo with some symptom support | TOM-PAR-01 |
| Not enough evidence yet | TOM-INS-01, INS-02, RULE-11 to 14 |
| Not covered yet | TOM-MIS-01, UNS-01, UNS-02 |
| Photo not usable | TOM-PHO-05 |

## Rule Engine

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [TOM-RULE-01](#tom-rule-01) | Bacterial Wilt: enough signs name the disease | Automated | High | Passed |
| [TOM-RULE-11](#tom-rule-11) | Bacterial Wilt: one sign is not enough | Automated | High | Passed |
| [TOM-RULE-02](#tom-rule-02) | Early Blight: enough signs name the disease | Automated, Manual browser | High | Passed |
| [TOM-RULE-12](#tom-rule-12) | Early Blight: one sign is not enough | Automated | High | Passed |
| [TOM-RULE-03](#tom-rule-03) | Late Blight: enough signs name the disease | Automated | High | Passed |
| [TOM-RULE-13](#tom-rule-13) | Late Blight: one sign is not enough | Automated | High | Passed |
| [TOM-RULE-04](#tom-rule-04) | Tomato Yellow Leaf Curl Virus: enough signs name the disease | Automated | High | Passed |
| [TOM-RULE-14](#tom-rule-14) | Tomato Yellow Leaf Curl Virus: one sign is not enough | Automated | High | Passed |

### TOM-RULE-01

- **Category:** B. Crop and disease coverage
- **Objective:** Bacterial Wilt: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Plants wilt suddenly" and "Stem vascular tissue is brown", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Bacterial Wilt is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### TOM-RULE-11

- **Category:** B. Crop and disease coverage
- **Objective:** Bacterial Wilt: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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

### TOM-RULE-02

- **Category:** B. Crop and disease coverage
- **Objective:** Early Blight: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Spots have concentric rings" and "Dark spots start on lower leaves", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Early Blight is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`. Manual, owner, Windows browser.
- **Evidence type:** Automated, Manual browser
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### TOM-RULE-12

- **Category:** B. Crop and disease coverage
- **Objective:** Early Blight: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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

### TOM-RULE-03

- **Category:** B. Crop and disease coverage
- **Objective:** Late Blight: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Irregular water-soaked leaf lesions" and "White growth appears under leaves", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Late Blight is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### TOM-RULE-13

- **Category:** B. Crop and disease coverage
- **Objective:** Late Blight: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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

### TOM-RULE-04

- **Category:** B. Crop and disease coverage
- **Objective:** Tomato Yellow Leaf Curl Virus: enough signs name the disease
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Young leaves curl upward" and "Young leaves turn yellow", no photo.
  3. Repeat with all its signs.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** Based on symptoms only; Tomato Yellow Leaf Curl Virus is candidate 1
- **Actual result:** As expected. Automated: `test_two_or_more_signs_lead_to_the_disease`.
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct disease first for every pair with the main sign
- **Responsible:** Developer

### TOM-RULE-14

- **Category:** B. Crop and disease coverage
- **Objective:** Tomato Yellow Leaf Curl Virus: one sign is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Seeded knowledge base
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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
| [TOM-AGR-01](#tom-agr-01) | Bacterial Wilt: unlearned disease is not called a conflict | Automated, Simulated photo result | High | Passed |
| [TOM-AGR-02](#tom-agr-02) | Early Blight: photo and symptoms agree | Automated, Simulated photo result | High | Passed |
| [TOM-AGR-03](#tom-agr-03) | Late Blight: photo and symptoms agree | Automated, Simulated photo result, Manual browser, Browser script | High | Passed |
| [TOM-AGR-04](#tom-agr-04) | Tomato Yellow Leaf Curl Virus: photo and symptoms agree | Automated, Simulated photo result | High | Passed |

### TOM-AGR-01

- **Category:** B. Crop and disease coverage
- **Objective:** Bacterial Wilt: unlearned disease is not called a conflict
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** The image model has no class for it
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Plants wilt suddenly" and "Stem vascular tissue is brown" with a photo of any other class.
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

### TOM-AGR-02

- **Category:** B. Crop and disease coverage
- **Objective:** Early Blight: photo and symptoms agree
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated photo result; real photo for the manual check
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Spots have concentric rings" and "Dark spots start on lower leaves" with a photo classified as Early Blight.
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

### TOM-AGR-03

- **Category:** B. Crop and disease coverage
- **Objective:** Late Blight: photo and symptoms agree
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated photo result; real photo for the manual check
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Irregular water-soaked leaf lesions" and "White growth appears under leaves" with a photo classified as Late Blight.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo and symptoms agree; still marked preliminary
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_the_same_disease_agrees`. Manual, owner, Windows browser. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Simulated photo result, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Outcome correct and no wording that confirms the disease
- **Responsible:** Developer

### TOM-AGR-04

- **Category:** B. Crop and disease coverage
- **Objective:** Tomato Yellow Leaf Curl Virus: photo and symptoms agree
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated photo result; real photo for the manual check
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select "Young leaves curl upward" and "Young leaves turn yellow" with a photo classified as Tomato Yellow Leaf Curl Virus.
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
| [TOM-DIS-01](#tom-dis-01) | Photo and symptoms name different diseases | Automated, Simulated photo result, Manual browser, Browser script | High | Passed |
| [TOM-DIS-02](#tom-dis-02) | Healthy photo with clear symptoms | Automated, Simulated photo result | High | Passed |

### TOM-DIS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo and symptoms name different diseases
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Every pair of diseases that has a model class
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select all signs of one disease with a photo of each other disease.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo and symptoms disagree; no winner; treatment held behind a warning
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_another_disease_or_healthy_conflicts`. Manual, owner, Windows browser (photo Late Blight, symptoms Early Blight). Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Simulated photo result, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** All pairs give a conflict
- **Responsible:** Developer

### TOM-DIS-02

- **Category:** B. Crop and disease coverage
- **Objective:** Healthy photo with clear symptoms
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Simulated healthy photo result
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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
| [TOM-PAR-01](#tom-par-01) | Photo with some symptom support | Automated, Simulated photo result, Manual browser, Browser script | High | Passed |
| [TOM-INS-01](#tom-ins-01) | Photo alone is not enough | Automated, Manual browser, Browser script | Medium | Passed |
| [TOM-INS-02](#tom-ins-02) | No symptoms and no photo | Automated | Medium | Passed |

### TOM-PAR-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo with some symptom support
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** One main sign and a matching photo
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Select one main sign with a photo of the same disease.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo with some symptom support; missing signs are listed
- **Actual result:** As expected. Automated, with a simulated photo result: `test_photo_with_the_same_disease_agrees`. Manual, owner, Windows browser (Late Blight). Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Simulated photo result, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Correct for every disease with a model class
- **Responsible:** Developer

### TOM-INS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo alone is not enough
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A photo with a usable result
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Add a photo, select no symptoms.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not enough evidence yet
- **Actual result:** As expected. Automated: `test_photo_alone_never_names_a_disease`. Manual, owner, Windows browser. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Manual browser, Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No disease named
- **Responsible:** Developer

### TOM-INS-02

- **Category:** B. Crop and disease coverage
- **Objective:** No symptoms and no photo
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** None
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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
| [TOM-MIS-01](#tom-mis-01) | Maize photo submitted under Tomato | Automated, Simulated photo result | High | Passed |
| [TOM-UNS-01](#tom-uns-01) | Photo of a crop CropGuard does not cover | Automated, Simulated photo result | High | Passed |
| [TOM-UNS-02](#tom-uns-02) | Tomato disease without a CropGuard guide | Automated, Simulated photo result | High | Passed |

### TOM-MIS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Maize photo submitted under Tomato
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A photo the model reads as maize
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Choose Tomato and add a maize photo.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not covered yet; the text says the photo looks like a different crop
- **Actual result:** As expected. Automated, with a simulated photo result: `test_every_uncovered_class_is_refused`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named from the photo
- **Responsible:** Developer

### TOM-UNS-01

- **Category:** B. Crop and disease coverage
- **Objective:** Photo of a crop CropGuard does not cover
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Every other class of the model
- **Steps:**
  1. Log in as a farmer and choose Tomato.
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

### TOM-UNS-02

- **Category:** B. Crop and disease coverage
- **Objective:** Tomato disease without a CropGuard guide
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Model classes: Bacterial Spot, Leaf Mold, Septoria Leaf Spot, Spider Mites (Two-Spotted Spider Mite), Target Spot, Tomato Mosaic Virus
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Simulate each class.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Not covered yet; the text says there is no guide
- **Actual result:** As expected. Automated, with a simulated photo result: `test_every_uncovered_class_is_refused`.
- **Evidence type:** Automated, Simulated photo result
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No treatment and no disease guide shown
- **Responsible:** Developer

## Healthy plants, non-plants and photo quality

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [TOM-PHO-01](#tom-pho-01) | Healthy tomato plants | Field | High | Blocked by field evidence |
| [TOM-PHO-02](#tom-pho-02) | Diseased tomato called healthy | Field | High | Blocked by field evidence |
| [TOM-PHO-03](#tom-pho-03) | Non-plant photos under Tomato | Field | High | Blocked by field evidence |
| [TOM-PHO-04](#tom-pho-04) | Blurred, dark and distant tomato photos | Field | High | Blocked by field evidence |
| [TOM-PHO-05](#tom-pho-05) | Blank white photo: overall outcome | Automated, Manual browser, Browser script | High | Passed |
| [TOM-PHO-06](#tom-pho-06) | Blank white photo: AI section (issue KI-01) | Manual browser, Browser script | High | Failed |
| [TOM-PHO-07](#tom-pho-07) | The same photo gives the same answer | Automated, Manual browser | High | Passed |

### TOM-PHO-01

- **Category:** C. AI and machine learning
- **Objective:** Healthy tomato plants
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed healthy local tomato plants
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

### TOM-PHO-02

- **Category:** C. AI and machine learning
- **Objective:** Diseased tomato called healthy
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed diseased tomato plants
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

### TOM-PHO-03

- **Category:** C. AI and machine learning
- **Objective:** Non-plant photos under Tomato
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

### TOM-PHO-04

- **Category:** C. AI and machine learning
- **Objective:** Blurred, dark and distant tomato photos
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

### TOM-PHO-05

- **Category:** C. AI and machine learning
- **Objective:** Blank white photo: overall outcome
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** A plain white image
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Submit it under Tomato without symptoms.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Photo not usable
- **Actual result:** As expected. Automated: `test_empty_pictures_never_support_a_disease`. Manual, owner, Windows browser. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Automated, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease and no "healthy" conclusion in the main result
- **Responsible:** Developer

### TOM-PHO-06

- **Category:** C. AI and machine learning
- **Objective:** Blank white photo: AI section (issue KI-01)
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Same as PHO-05
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Open the result.
  3. Read the separate AI Image Prediction section.
  4. Submit the form and open the result.
  5. Compare the decision, the reasons and the named disease with the expected result.
  6. Repeat the result page in Af-Soomaali.
- **Expected result:** No plant statement for a photo that cannot be used
- **Actual result:** Manual, owner, Windows browser: showed Healthy, Unsupported crop and 93.5%. Browser run with the real model, Linux Chrome, 28 December 2026: same, 93.46%.
- **Evidence type:** Manual browser, Browser script
- **Status:** Failed
- **Priority:** High
- **Acceptance criteria:** The section must not show a plant result for an unusable photo
- **Responsible:** Developer

### TOM-PHO-07

- **Category:** C. AI and machine learning
- **Objective:** The same photo gives the same answer
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** One real photo
- **Steps:**
  1. Log in as a farmer and choose Tomato.
  2. Submit the same photo again.
  3. Submit the form and open the result.
  4. Compare the decision, the reasons and the named disease with the expected result.
  5. Repeat the result page in Af-Soomaali.
- **Expected result:** Same class and score
- **Actual result:** As expected. Automated: `test_same_photo_gives_the_same_result`. Manual, owner, Windows browser (repeated; scores not written down).
- **Evidence type:** Automated, Manual browser
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Identical class and score
- **Responsible:** Developer

## Open issue KI-01

A blank white photo was correctly reported as **Photo not usable**. The separate AI section still showed "Healthy", "Unsupported crop" and 93.5%.

The model must always pick one of its 38 classes, and it picked a healthy class of another crop. **This does not show that any plant was healthy.** A farmer could misread it, so the section needs review. The behaviour was recorded, not changed, in this update. See [known-issues.md](known-issues.md).

## Image model on real plants

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [TOM-IMG-02](#tom-img-02) | Early Blight: does the image model recognise it? | Field | High | Blocked by field evidence |
| [TOM-IMG-03](#tom-img-03) | Late Blight: does the image model recognise it? | Field | High | Blocked by field evidence |
| [TOM-IMG-04](#tom-img-04) | Tomato Yellow Leaf Curl Virus: does the image model recognise it? | Field | High | Blocked by field evidence |

### TOM-IMG-02

- **Category:** C. AI and machine learning
- **Objective:** Early Blight: does the image model recognise it?
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed local tomato photos of Early Blight; proposed minimum 30 in the sealed test part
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

### TOM-IMG-03

- **Category:** C. AI and machine learning
- **Objective:** Late Blight: does the image model recognise it?
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed local tomato photos of Late Blight; proposed minimum 30 in the sealed test part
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

### TOM-IMG-04

- **Category:** C. AI and machine learning
- **Objective:** Tomato Yellow Leaf Curl Virus: does the image model recognise it?
- **Preconditions:** SHR-FLD-01, SHR-FLD-02 and SHR-FLD-04 are complete
- **Test data or evidence:** Expert-confirmed local tomato photos of Tomato Yellow Leaf Curl Virus; proposed minimum 30 in the sealed test part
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
| [TOM-WF-01](#tom-wf-01) | Whole tomato diagnosis in the browser on Windows | Manual browser, Browser script | High | Passed |
| [TOM-WF-02](#tom-wf-02) | Every result text in Somali and English | Automated, Browser script | Medium | Passed |
| [TOM-WF-03](#tom-wf-03) | Somali wording is natural and correct for tomato farmers | Review | High | Awaiting expert review |
| [TOM-WF-04](#tom-wf-04) | Expert review of a tomato case | Automated, Manual browser | High | Not tested |

### TOM-WF-01

- **Category:** A. Functional
- **Objective:** Whole tomato diagnosis in the browser on Windows
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Installed application
- **Steps:**
  1. Start CropGuard and log in as a farmer.
  2. Make one tomato case for each outcome in the outcome table above.
  3. Write down the case number and the outcome shown.
  4. Repeat one page in Af-Soomaali.
- **Expected result:** Each outcome appears once
- **Actual result:** As expected. Manual, owner, Windows browser: all outcomes except Not covered yet, which was done under Maize. Browser run with the real model, Linux Chrome, 28 December 2026.
- **Evidence type:** Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** All seven outcomes seen by a person
- **Responsible:** Owner

### TOM-WF-02

- **Category:** E. Interface and languages
- **Objective:** Every result text in Somali and English
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Somali catalog of 28 December 2026
- **Steps:**
  1. Run `python -m pytest -q tests/test_somali_interface.py`.
  2. Open each result page in English and then in Af-Soomaali.
  3. List any text that stays in English and compare it with the approval file.
- **Expected result:** Only safety lines held for approval are in English; English pages unchanged
- **Actual result:** As expected. Automated: `test_all_seven_outcomes_are_complete_in_both_languages`. Browser run with the real model, Linux Chrome, 28 December 2026. These use tomato cases.
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No other untranslated text
- **Responsible:** Developer

### TOM-WF-03

- **Category:** E. Interface and languages
- **Objective:** Somali wording is natural and correct for tomato farmers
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

### TOM-WF-04

- **Category:** A. Functional
- **Objective:** Expert review of a tomato case
- **Preconditions:** This update installed; test database with the seeded knowledge base; farmer account
- **Test data or evidence:** Two reviewers and a permitted case
- **Steps:**
  1. Reviewer 1 opens the case in Expert Reviews and saves a label.
  2. Reviewer 2 does the same without seeing the first label.
  3. Open the case list again and read its state.
- **Expected result:** The case settles when both agree
- **Actual result:** Automated with test accounts: `test_reviews_are_blind_limited_and_settle_with_two_votes`. Manual, owner, Windows browser: case CG-64 was opened, no review was submitted.
- **Evidence type:** Automated, Manual browser
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** Two real reviews saved and settled
- **Responsible:** Two agronomists

## Expert review of the knowledge

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [TOM-EXP-01](#tom-exp-01) | Bacterial Wilt: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |
| [TOM-EXP-02](#tom-exp-02) | Early Blight: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |
| [TOM-EXP-03](#tom-exp-03) | Late Blight: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |
| [TOM-EXP-04](#tom-exp-04) | Tomato Yellow Leaf Curl Virus: are the stored signs and advice right for local farms? | Review | High | Awaiting expert review |

### TOM-EXP-01

- **Category:** G. Agricultural field validation
- **Objective:** Bacterial Wilt: are the stored signs and advice right for local farms?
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

### TOM-EXP-02

- **Category:** G. Agricultural field validation
- **Objective:** Early Blight: are the stored signs and advice right for local farms?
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

### TOM-EXP-03

- **Category:** G. Agricultural field validation
- **Objective:** Late Blight: are the stored signs and advice right for local farms?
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

### TOM-EXP-04

- **Category:** G. Agricultural field validation
- **Objective:** Tomato Yellow Leaf Curl Virus: are the stored signs and advice right for local farms?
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
