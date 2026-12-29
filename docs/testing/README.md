# CropGuard testing strategy

This is the master plan for the development team. **The software works as designed in its automated tests, but four tests of known weaknesses fail. Its disease detection is not scientifically validated.** Passing software tests does not show that a diagnosis is right.

| Question | State |
| --- | --- |
| Is the software finished? | Nearly. This update must still pass on Windows and in GitHub Actions |
| Is it ready for a supervised pilot? | **No.** See [Release milestones](#release-milestones) |
| Is it ready for the public? | **No** |
| How accurate is it on local farms? | **Unknown.** No expert-confirmed local cases exist |

| Document | Contents |
| --- | --- |
| This file | Strategy, shared tests, order of work and release rules |
| [Tomato roadmap](tomato-test-roadmap.md) | Every tomato disease, healthy plants and uncovered cases |
| [Maize roadmap](maize-test-roadmap.md) | Every maize disease, healthy plants and uncovered cases |
| [Known issues](known-issues.md) | Failed tests, severity and recommended action |

## Results so far

| Document | Tests | Passed | Failed | Not tested | Blocked | Awaiting review |
| --- | --- | --- | --- | --- | --- | --- |
| Shared | 88 | 54 | 3 | 16 | 12 | 3 |
| Tomato | 38 | 24 | 1 | 1 | 7 | 5 |
| Maize | 37 | 22 | 0 | 2 | 8 | 5 |
| **Total** | 163 | 100 | 4 | 19 | 27 | 13 |

Percentages are left out on purpose. A share of passed tests says nothing about disease accuracy.

## How to read a test

| Status | Meaning |
| --- | --- |
| Passed | The test was run and met its acceptance criteria |
| Failed | The test was run and did not meet them. It is listed in known-issues.md |
| Not tested | It can be run now or once its preconditions are met, but nobody has run it |
| Blocked by field evidence | It needs expert-confirmed local cases |
| Awaiting expert review | It needs a decision by an agronomist, a language reviewer or the owner |

| Evidence type | Meaning | What it cannot show |
| --- | --- | --- |
| Automated | A test program checked the software | How it looks or feels to a person |
| Simulated photo result | The photo answer was invented to test the logic | Whether the model recognises a disease |
| Browser script | A script used the real application and model in Chrome | Real phones, other browsers, local plants |
| Developer probe | A one-time check by the developer | It does not repeat by itself |
| Manual browser, or Manual, Windows | The owner did it on Windows | Anything measured against confirmed plants |
| Field, Review | People, plants or experts are needed | |

| Priority | Meaning |
| --- | --- |
| Critical | Must pass before the next milestone that uses it |
| High | Must pass before a pilot |
| Medium | Must pass before public use |
| Low | Planned improvement |

## Completed automated runs

| Run | Result |
| --- | --- |
| **Windows**, Python 3.12.8, by the owner: previous version (Somali and testing update) | 178 Python tests, 365 subtests and 15 camera tests passed |
| **Linux**, Python 3.12, TensorFlow 2.22.0: this update | 186 Python tests and 438 subtests passed with the real model; 15 camera tests passed |
| **Linux**, without TensorFlow: this update | 176 passed; the 10 model tests were skipped |

This update has **not** been run on Windows or in GitHub Actions. One known Keras warning about the input structure appears in `test_scaling_inside_the_model_still_runs`; the test passes.

## Completed manual checks

The owner did these on Windows with an earlier version. They were not measured against expert-confirmed plants.

| Check | Observed |
| --- | --- |
| Tomato, symptoms only | Based on symptoms only, Early Blight |
| Tomato, photo Late Blight, symptoms Early Blight | Photo and symptoms disagree |
| Tomato, matching photo and symptoms | Photo and symptoms agree, Late Blight |
| Tomato, photo without symptoms | Not enough evidence yet |
| Tomato photo submitted under Maize | Not covered yet |
| Blank white image | Photo not usable. The AI section showed Healthy, Unsupported crop and 93.5% ([KI-01](known-issues.md)) |
| Tomato, Late Blight photo with one symptom | Photo with some symptom support |
| Same photo again | Repeated; the scores were not written down |
| Earlier diagnosis records | Still open |
| Expert Reviews and case CG-64 | Opened; **no review submitted** |
| Admin Reports | Displayed correctly |

## Before you test

- **Never test on the live database.** Set `DATABASE_PATH` and `UPLOAD_FOLDER` to a temporary folder, or use a copy of the project.
- **Software:** Python 3.12, the packages in `requirements.txt`, `requirements-ml.txt` and `requirements-dev.txt`, and Node.js for the camera tests.
- **Model:** `models/cropguard_mobilenetv2.keras`, unchanged.
- **Accounts:** one farmer, a second farmer for privacy tests, and two administrators for Expert Reviews.
- **People:** two agronomists, one Somali language reviewer, one tester with phones and one security reviewer.

## What depends on what

| Work | Needs first |
| --- | --- |
| GitHub Actions (SHR-APP-04) | The commit and push of this update |
| Real phone camera (SHR-DEV-01, SHR-DEV-02, SHR-INT-07) | An HTTPS address |
| Field photos (SHR-FLD-01) | Approved Somali consent wording (SHR-LAN-06, SHR-PRI-04) |
| Expert labels (SHR-FLD-02) | Field photos and two experts |
| Per-disease results (SHR-FLD-05, TOM-IMG, MAZ-IMG) | Expert labels and separate farms (SHR-FLD-04) |
| Calibration and release gates | Per-disease results and agreed gates (SHR-FLD-11) |
| Security review (SHR-SEC-06) | KI-02 and KI-04 fixed, and a test server |

## Order of work

1. Install this update on Windows and run all tests (SHR-APP-03).
2. Commit, push and wait for GitHub Actions (SHR-APP-04).
3. Fix KI-01, KI-02 and KI-04, with a test for each.
4. Decide the remaining Somali safety and consent lines (SHR-LAN-06).
5. Do the maize manual checks (MAZ-WF-01).
6. Set up an HTTPS test server, then test real phones and browsers.
7. An agronomist reviews the guides, rules and starting values (TOM-EXP, MAZ-EXP, SHR-FLD-11).
8. Collect and label field cases, then evaluate and calibrate.
9. Run the security review and the supervised pilot.
10. Decide about public use from the evidence.

## Release milestones

### Milestone 1: development complete

- [ ] SHR-APP-03 and SHR-APP-04 pass
- [x] All seven outcomes pass for both crops in both languages (SHR-FUN-05)
- [x] Administrator tables, messages and language selector pass at five widths (SHR-UI-01 to SHR-UI-05)
- [ ] KI-01, KI-02 and KI-04 are fixed and tested
- [ ] MAZ-WF-01 passes

### Milestone 2: ready for a supervised pilot

- [ ] Milestone 1 is complete
- [ ] SHR-LAN-06 and SHR-PRI-04: all Somali safety and consent text is approved and understood
- [ ] TOM-EXP and MAZ-EXP: an agronomist approved every guide, rule and care recommendation used in the pilot
- [ ] SHR-DEV-01 and SHR-DEV-03 pass on phones that the farmers use
- [ ] SHR-SEC-05, SHR-INT-07 and SHR-INT-08 pass on the pilot server
- [ ] An adviser confirms every case before any treatment

The pilot can start before accuracy is known **only** because the adviser decides, not CropGuard. It is also the way to collect field cases.

### Milestone 3: ready for public use

- [ ] Milestone 2 is complete and SHR-FLD-10 ended without a harmful error
- [ ] SHR-FLD-01 to SHR-FLD-09 and SHR-FLD-12 pass
- [ ] Every disease shown to farmers passes its own test, or is clearly marked as symptoms only
- [ ] SHR-SEC-06 has no serious open finding
- [ ] No High issue is open in known-issues.md
- [ ] The owner and an agronomist sign the release

If one disease fails, remove it from photo support. Do not lower the gate after the test part has been opened.

## A. Functional

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [SHR-FUN-01](#shr-fun-01) | A new farmer can register, and bad details are refused | Automated, Browser script | High | Passed |
| [SHR-FUN-02](#shr-fun-02) | Login and logout work and refuse inactive accounts | Automated, Browser script | High | Passed |
| [SHR-FUN-03](#shr-fun-03) | Farmers can choose a crop and select its signs | Automated, Browser script | High | Passed |
| [SHR-FUN-04](#shr-fun-04) | A diagnosis is saved and appears in the farmer's history | Automated, Manual browser | High | Passed |
| [SHR-FUN-05](#shr-fun-05) | All seven outcomes appear with the right heading, reason and advice | Automated, Browser script | Critical | Passed |
| [SHR-FUN-06](#shr-fun-06) | Disease guides and care advice open and stay behind a warning when evidence conflicts | Automated | High | Passed |
| [SHR-FUN-07](#shr-fun-07) | Administrators can manage crops, diseases, symptoms, rules and care advice | Automated, Browser script | High | Passed |
| [SHR-FUN-08](#shr-fun-08) | Administrators can deactivate and delete farmers | Automated, Developer probe | High | Passed |
| [SHR-FUN-09](#shr-fun-09) | Expert Reviews record two independent opinions | Automated, Manual browser, Browser script | High | Passed |
| [SHR-FUN-10](#shr-fun-10) | Permission can be given, left out and withdrawn | Automated, Browser script | Critical | Passed |
| [SHR-FUN-11](#shr-fun-11) | The language can be changed on every page and is remembered | Automated, Browser script | Medium | Passed |
| [SHR-APP-02](#shr-app-02) | Camera, upload and drag-and-drop logic works | Automated, Simulated photo result, Manual, Windows | High | Passed |
| [SHR-APP-06](#shr-app-06) | Only valid photos are accepted | Automated | High | Passed |
| [SHR-APP-07](#shr-app-07) | Old diagnosis records survive an update | Automated, Manual browser | High | Passed |
| [SHR-APP-08](#shr-app-08) | Reports and all administrator pages open | Automated, Manual browser | Medium | Passed |

### SHR-FUN-01

- **Category:** A. Functional
- **Objective:** A new farmer can register, and bad details are refused
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** New name, email and password; an email already in use
- **Steps:**
  1. Open Create account.
  2. Enter the details and submit.
  3. Repeat with the same email in capital letters.
- **Expected result:** The first account is a farmer with a hashed password; the second is refused
- **Actual result:** As expected. Automated: `test_registration_creates_farmer_with_hashed_password`, `test_registration_rejects_duplicate_email_case_insensitively`. Browser script, Linux Chrome, 28 December 2026
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No duplicate account and no readable password in the database
- **Responsible:** Developer

### SHR-FUN-02

- **Category:** A. Functional
- **Objective:** Login and logout work and refuse inactive accounts
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One active and one deactivated account
- **Steps:**
  1. Log in with the active account.
  2. Log out.
  3. Try the deactivated account.
- **Expected result:** Login opens the right workspace; logout returns to the home page; the inactive account is refused
- **Actual result:** As expected. Automated: `test_login_and_logout_use_post_for_session_changes`, `test_login_rejects_inactive_accounts`. Browser script, Linux Chrome, 28 December 2026
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No protected page opens after logout in the same browser
- **Responsible:** Developer

### SHR-FUN-03

- **Category:** A. Functional
- **Objective:** Farmers can choose a crop and select its signs
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Tomato and maize
- **Steps:**
  1. Open New diagnosis.
  2. Choose a crop.
  3. Select and clear signs.
  4. Open the review step.
- **Expected result:** Only signs of that crop are offered, and the review step lists the choices
- **Actual result:** As expected. Automated: `test_crop_selection_and_diagnosis_form_show_crop_logo`, `test_rejects_symptoms_from_another_crop`. Browser script, Linux Chrome, 28 December 2026
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** A sign from another crop is never accepted
- **Responsible:** Developer

### SHR-FUN-04

- **Category:** A. Functional
- **Objective:** A diagnosis is saved and appears in the farmer's history
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Two farmers
- **Steps:**
  1. Submit a diagnosis as farmer 1.
  2. Open History.
  3. Log in as farmer 2 and open History.
- **Expected result:** Farmer 1 sees the record; farmer 2 does not
- **Actual result:** As expected. Automated: `test_diagnosis_saves_symptoms_candidate_and_private_image`, `test_recent_records_belong_to_current_farmer`. Manual, owner, Windows browser
- **Evidence type:** Automated, Manual browser
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Every record belongs to one farmer only
- **Responsible:** Developer

### SHR-FUN-05

- **Category:** A. Functional
- **Objective:** All seven outcomes appear with the right heading, reason and advice
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One case for each outcome in both crops, with real public photos and a white image
- **Steps:**
  1. Submit the seven tomato cases.
  2. Submit the seven maize cases.
  3. Read each result in English and Af-Soomaali.
- **Expected result:** Agreement, disagreement, partial support, not enough evidence, not covered, photo not usable and symptoms only each appear once per crop
- **Actual result:** As expected. Automated: `test_every_state_pair_has_exactly_one_known_outcome`, `test_all_seven_outcomes_are_complete_in_both_languages`. Browser script, Linux Chrome, 28 December 2026: 14 of 14 cases gave the expected outcome in both languages
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** 14 of 14 correct; the preliminary notice appears exactly once on each page
- **Responsible:** Developer

### SHR-FUN-06

- **Category:** A. Functional
- **Objective:** Disease guides and care advice open and stay behind a warning when evidence conflicts
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One agreement case and one conflict case
- **Steps:**
  1. Open the guide from each result.
  2. Read the care advice.
  3. Compare the warning in the conflict case.
- **Expected result:** The guide opens; in a conflict the advice is held behind a warning
- **Actual result:** As expected. Automated: `test_original_disagreement_is_shown_as_a_conflict`, `test_insufficient_evidence_shows_no_treatment`, `test_about_and_disease_guide_follow_the_same_rule`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No treatment is shown without enough evidence
- **Responsible:** Developer

### SHR-FUN-07

- **Category:** A. Functional
- **Objective:** Administrators can manage crops, diseases, symptoms, rules and care advice
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Administrator account
- **Steps:**
  1. Add one record in each section.
  2. Edit it.
  3. Delete it.
  4. Try to delete a crop in use.
- **Expected result:** Changes are saved; a record in use is protected
- **Actual result:** As expected. Automated: `test_crop_can_be_created_and_deleted_but_used_crop_is_protected`, `test_disease_symptom_rule_and_treatment_management`, `test_rule_with_history_is_deactivated_instead_of_deleted`. Browser script, Linux Chrome, 28 December 2026: a care recommendation was deleted on a 375-pixel screen
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No history is lost, and weights change only when edited
- **Responsible:** Developer

### SHR-FUN-08

- **Category:** A. Functional
- **Objective:** Administrators can deactivate and delete farmers
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One farmer with an open session
- **Steps:**
  1. Deactivate the farmer.
  2. Load a page in the farmer's browser.
  3. Delete the farmer.
- **Expected result:** The farmer is logged out at the next page and later removed
- **Actual result:** As expected. Automated: `test_user_management_deactivates_and_deletes_farmer`. Developer probe, Linux, 28 December 2026: the open session was refused at the next request
- **Evidence type:** Automated, Developer probe
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No access after deactivation
- **Responsible:** Developer

### SHR-FUN-09

- **Category:** A. Functional
- **Objective:** Expert Reviews record two independent opinions
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** A permitted case; two administrator accounts
- **Steps:**
  1. Open the case with account 1 and save a label.
  2. Check that account 2 cannot see it.
  3. Save the same label with account 2.
  4. Repeat with different labels.
- **Expected result:** A case settles only when both agree
- **Actual result:** As expected. Automated: `test_reviews_are_blind_limited_and_settle_with_two_votes`, `test_labels_settle_only_with_real_agreement`. Browser script, Linux Chrome, 28 December 2026 with test accounts. Manual, owner, Windows browser: the page and case CG-64 were opened, but no review was submitted
- **Evidence type:** Automated, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No reviewer sees another opinion first
- **Responsible:** Developer

### SHR-FUN-10

- **Category:** A. Functional
- **Objective:** Permission can be given, left out and withdrawn
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Farmer account and one photo
- **Steps:**
  1. Submit without a tick.
  2. Submit with a tick.
  3. Open the result and withdraw.
- **Expected result:** Permission is stored only with a tick and removed on withdrawal
- **Actual result:** As expected. Automated: `test_consent_needs_an_explicit_tick_in_both_languages`, `test_consent_is_voluntary_and_can_be_withdrawn_by_the_owner`. Browser script, Linux Chrome, 28 December 2026: stored 1, then 0. The box is not shown in Somali until the owner approves its wording
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** Never ticked in advance
- **Responsible:** Developer

### SHR-FUN-11

- **Category:** A. Functional
- **Objective:** The language can be changed on every page and is remembered
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Farmer and administrator accounts
- **Steps:**
  1. Choose Af-Soomaali in the header.
  2. Open three pages.
  3. Log out.
  4. Log in again.
- **Expected result:** Pages use the chosen language; stored data does not change
- **Actual result:** As expected. Automated: `test_stored_values_do_not_depend_on_the_language`, `test_logout_message_is_kept_and_uses_the_chosen_language`. Browser script, Linux Chrome, 28 December 2026
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** The choice survives a new page, logout and login
- **Responsible:** Developer

### SHR-APP-02

- **Category:** A. Functional
- **Objective:** Camera, upload and drag-and-drop logic works
- **Preconditions:** Node.js installed
- **Test data or evidence:** Simulated camera and files
- **Steps:**
  1. Open the project folder.
  2. Run `node --test tests/test_camera_upload.cjs`.
- **Expected result:** 15 tests pass
- **Actual result:** As expected. Automated with a simulated camera: 15 passed on Windows (run by the owner on the previous version) and on Linux (this version)
- **Evidence type:** Automated, Simulated photo result, Manual, Windows
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No failure
- **Responsible:** Developer

### SHR-APP-06

- **Category:** A. Functional
- **Objective:** Only valid photos are accepted
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** JPG, PNG and WEBP files; a renamed file; a damaged file; a file over 5 MB
- **Steps:**
  1. Upload each valid type.
  2. Upload each bad file.
  3. Look in the upload folder.
- **Expected result:** Valid files are saved again under a new name; the others are refused with a message
- **Actual result:** As expected. Automated: `test_accepts_each_supported_raster_format`, `test_renamed_files_never_reach_other_decoders`, `test_rejects_corrupt_image_data`, `test_request_rejects_images_larger_than_configured_limit`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No refused file is stored
- **Responsible:** Developer

### SHR-APP-07

- **Category:** A. Functional
- **Objective:** Old diagnosis records survive an update
- **Preconditions:** Database from an earlier version
- **Test data or evidence:** Diagnoses made before this update
- **Steps:**
  1. Install the update.
  2. Open History.
  3. Open several old records.
- **Expected result:** They open unchanged
- **Actual result:** As expected. Automated: `test_diagnosis_from_before_the_feature_still_opens`. Manual, owner, Windows browser (previous version)
- **Evidence type:** Automated, Manual browser
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No record lost
- **Responsible:** Developer

### SHR-APP-08

- **Category:** A. Functional
- **Objective:** Reports and all administrator pages open
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Administrator account
- **Steps:**
  1. Log in as administrator.
  2. Open every item in the menu.
  3. Compare the report counts with the lists.
- **Expected result:** All pages open with correct counts
- **Actual result:** As expected. Automated: `test_all_admin_pages_render`, `test_reports_render_database_counts`. Manual, owner, Windows browser
- **Evidence type:** Automated, Manual browser
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No error page
- **Responsible:** Developer

## C. AI and machine learning

Tests for each disease are in the crop roadmaps.

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [SHR-AI-01](#shr-ai-01) | The application loads the reviewed model, or says that it is missing | Automated | High | Passed |
| [SHR-APP-05](#shr-app-05) | The same photo always gives the same scores | Automated | High | Passed |
| [SHR-AI-02](#shr-ai-02) | Photos are prepared exactly as the model expects | Automated | High | Passed |
| [SHR-AI-03](#shr-ai-03) | Unusable photos never support a disease | Automated, Developer probe | Critical | Passed |
| [SHR-AI-04](#shr-ai-04) | A very blurred leaf is recognised as unclear | Automated, Developer probe | Medium | Passed |
| [SHR-AI-05](#shr-ai-05) | A photo of the wrong crop or an unknown crop is not used | Automated, Manual browser, Browser script | High | Passed |
| [SHR-AI-06](#shr-ai-06) | Scores are explained as model scores, not as certainty | Automated | High | Passed |
| [SHR-AI-07](#shr-ai-07) | Eight turned views must agree before a photo supports a disease | Automated | Medium | Passed |
| [SHR-AI-08](#shr-ai-08) | Evaluation tools calculate precision, recall, F1, confusion and calibration correctly | Automated | High | Passed |
| [SHR-AI-09](#shr-ai-09) | A new model version cannot replace the current one unnoticed | None yet | High | Not tested |
| [SHR-AI-10](#shr-ai-10) | False positives and false negatives are measured per disease | Field | Critical | Blocked by field evidence |

### SHR-AI-01

- **Category:** C. AI and machine learning
- **Objective:** The application loads the reviewed model, or says that it is missing
- **Preconditions:** TensorFlow installed
- **Test data or evidence:** `models/cropguard_mobilenetv2.keras`
- **Steps:**
  1. Start the application.
  2. Submit a photo.
  3. Rename the model file in a test copy and repeat.
- **Expected result:** The first run predicts; the second explains that photos cannot be analysed
- **Actual result:** As expected. Automated: `test_model_file_is_the_reviewed_file`, `test_both_tensorflow_and_the_model_are_required`, `test_photo_wording_changes_when_the_model_file_is_missing`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** The checksum equals the reviewed file
- **Responsible:** Developer

### SHR-APP-05

- **Category:** C. AI and machine learning
- **Objective:** The same photo always gives the same scores
- **Preconditions:** Real model
- **Test data or evidence:** One photo
- **Steps:**
  1. Predict the photo several times.
  2. Compare all scores.
- **Expected result:** Identical scores
- **Actual result:** As expected. Automated: `test_all_scores_are_identical_between_runs`, `test_same_photo_gives_the_same_result`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Bit-identical scores
- **Responsible:** Developer

### SHR-AI-02

- **Category:** C. AI and machine learning
- **Objective:** Photos are prepared exactly as the model expects
- **Preconditions:** Real model
- **Test data or evidence:** Photo with known pixels
- **Steps:**
  1. Prepare a photo.
  2. Compare size, colour order and scaling with the model's input.
  3. Remove the scaling step in a test.
- **Expected result:** 224 by 224 RGB; scaling happens once; a lost step is refused
- **Actual result:** As expected. Automated: `test_photo_is_prepared_as_the_model_expects`, `test_scaling_inside_the_model_still_runs`, `test_lost_scaling_step_is_refused`. The known Keras input warning appears here and does not affect the application
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No double or missing scaling
- **Responsible:** Developer

### SHR-AI-03

- **Category:** C. AI and machine learning
- **Objective:** Unusable photos never support a disease
- **Preconditions:** Real model
- **Test data or evidence:** White, black, grey, very dark, overexposed, plain-colour and tiny versions of images
- **Steps:**
  1. Submit each image without signs.
  2. Repeat with two late blight signs.
- **Expected result:** Photo not usable; with signs, the result rests on symptoms only
- **Actual result:** As expected. Automated: `test_empty_pictures_never_support_a_disease`, `test_blank_photo_is_unsuitable_despite_a_high_score`. Developer probe, Linux, 28 December 2026: all seven images behaved this way
- **Evidence type:** Automated, Developer probe
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No disease named from an unusable image
- **Responsible:** Developer

### SHR-AI-04

- **Category:** C. AI and machine learning
- **Objective:** A very blurred leaf is recognised as unclear
- **Preconditions:** Real model
- **Test data or evidence:** A tomato leaf photo with strong blur
- **Steps:**
  1. Submit the blurred photo without signs.
  2. Read the result.
- **Expected result:** Photo not usable, or a clear warning about sharpness
- **Actual result:** As expected. Automated: `test_blurred_and_dark_pictures_get_warnings`. Developer probe, Linux, 28 December 2026: the photo was called Apple Scab at 95.3%, so CropGuard reported it as not covered. No tomato disease was named. The blur limit only warns, because no local photos exist to set it
- **Evidence type:** Automated, Developer probe
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** A warning is stored and no covered disease is named. Fitting a refusal limit is SHR-FLD-07
- **Responsible:** Developer

### SHR-AI-05

- **Category:** C. AI and machine learning
- **Objective:** A photo of the wrong crop or an unknown crop is not used
- **Preconditions:** Real model
- **Test data or evidence:** Tomato photo under Maize; maize photo under Tomato; other model classes
- **Steps:**
  1. Submit each photo under the wrong crop.
  2. Simulate every other class.
- **Expected result:** Not covered yet
- **Actual result:** As expected. Automated: `test_every_uncovered_class_is_refused`. Browser script, Linux Chrome, 28 December 2026. Manual, owner, Windows browser (tomato under Maize)
- **Evidence type:** Automated, Manual browser, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No disease named
- **Responsible:** Developer

### SHR-AI-06

- **Category:** C. AI and machine learning
- **Objective:** Scores are explained as model scores, not as certainty
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One case with a high score
- **Steps:**
  1. Open the result.
  2. Read the text beside each percentage in both languages.
- **Expected result:** The text says the score is not a measure of correctness
- **Actual result:** As expected. Automated: `test_agreement_stays_preliminary`, `test_photo_wording_matches_what_the_app_can_do`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No text calls a score accuracy or probability of disease
- **Responsible:** Developer

### SHR-AI-07

- **Category:** C. AI and machine learning
- **Objective:** Eight turned views must agree before a photo supports a disease
- **Preconditions:** Real model
- **Test data or evidence:** One photo; a simulated changed answer
- **Steps:**
  1. Predict the eight views.
  2. Simulate a different answer in some views.
- **Expected result:** Unstable answers are treated as uncertain
- **Actual result:** As expected. Automated: `test_turned_views_and_top_scores_are_recorded`, `test_changed_answer_between_views_is_uncertain`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** An unstable photo never supports a disease
- **Responsible:** Developer

### SHR-AI-08

- **Category:** C. AI and machine learning
- **Objective:** Evaluation tools calculate precision, recall, F1, confusion and calibration correctly
- **Preconditions:** None
- **Test data or evidence:** Invented data with known answers
- **Steps:**
  1. Run `python -m pytest -q tests/test_evaluation.py`.
  2. Compare the figures with the known answers.
- **Expected result:** Correct figures
- **Actual result:** As expected. Automated: `test_class_measures`, `test_calibration_and_intervals`, `test_report_separates_conflicts_from_answers`. This tests the calculator, not the disease model
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** All known answers reproduced
- **Responsible:** Developer

### SHR-AI-09

- **Category:** C. AI and machine learning
- **Objective:** A new model version cannot replace the current one unnoticed
- **Preconditions:** A candidate model exists
- **Test data or evidence:** Candidate file, its training record and the sealed test part
- **Steps:**
  1. Record the new checksum and version.
  2. Run the full test suite.
  3. Evaluate both models on the same sealed cases.
  4. Compare each disease.
  5. Release only through the release gates.
- **Expected result:** No disease gets worse beyond the agreed limit
- **Actual result:** Not run. No candidate model exists. The checksum test `test_model_file_is_the_reviewed_file` already detects a changed file
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** Written comparison approved by the owner and an agronomist
- **Responsible:** Developer

### SHR-AI-10

- **Category:** C. AI and machine learning
- **Objective:** False positives and false negatives are measured per disease
- **Preconditions:** SHR-FLD-05 can run
- **Test data or evidence:** Sealed local test part
- **Steps:**
  1. Run the evaluation.
  2. List healthy plants called diseased.
  3. List diseased plants called healthy.
  4. Review each error photo with an agronomist.
- **Expected result:** A count and an explanation for each error group
- **Actual result:** No local cases exist
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Critical
- **Acceptance criteria:** Diseased plants called healthy: at most 2% (proposed gate)
- **Responsible:** Developer and agronomist

## D. Security and privacy

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [SHR-SEC-01](#shr-sec-01) | Roles protect every page | Automated | Critical | Passed |
| [SHR-SEC-02](#shr-sec-02) | Photos and records are private | Automated, Developer probe | Critical | Passed |
| [SHR-SEC-03](#shr-sec-03) | Forms from other websites are refused | Automated | Critical | Passed |
| [SHR-SEC-04](#shr-sec-04) | Repeated wrong passwords are slowed or blocked | Developer probe | Critical | Failed |
| [SHR-SEC-08](#shr-sec-08) | A copied login cookie stops working after logout | Developer probe | High | Failed |
| [SHR-SEC-09](#shr-sec-09) | Session cookies are protected and expire | Developer probe | High | Passed |
| [SHR-SEC-10](#shr-sec-10) | Hostile text in forms is harmless | Developer probe | High | Passed |
| [SHR-SEC-11](#shr-sec-11) | Security headers are sent | Automated | Medium | Passed |
| [SHR-SEC-12](#shr-sec-12) | Secrets stay out of the code and are required in production | Automated | Critical | Passed |
| [SHR-SEC-13](#shr-sec-13) | Database and photos can be recovered from a backup | Developer probe | Critical | Passed |
| [SHR-SEC-05](#shr-sec-05) | Server settings are safe before public use | None yet | Critical | Not tested |
| [SHR-SEC-06](#shr-sec-06) | An independent person reviews security | None yet | Critical | Not tested |
| [SHR-SEC-07](#shr-sec-07) | Installed packages have no serious known problem | Developer probe | High | Passed |
| [SHR-PRI-02](#shr-pri-02) | Deleting an account ends its permission | Automated | Critical | Passed |
| [SHR-PRI-03](#shr-pri-03) | Exports contain no names or exact times | Automated | Critical | Passed |
| [SHR-PRI-04](#shr-pri-04) | Farmers understand the permission question | Review | Critical | Awaiting expert review |
| [SHR-PRI-05](#shr-pri-05) | No person can be recognised in shared photos | Field | High | Blocked by field evidence |

### SHR-SEC-01

- **Category:** D. Security and privacy
- **Objective:** Roles protect every page
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Anonymous visitor, farmer and administrator
- **Steps:**
  1. Open administrator pages as a farmer.
  2. Open farmer pages without login.
  3. Open farmer pages as administrator.
- **Expected result:** Refused or sent to login
- **Actual result:** As expected. Automated: `test_admin_routes_reject_anonymous_and_farmer_accounts`, `test_roles_protect_dashboards`, `test_admin_can_access_admin_dashboard_but_not_farmer_dashboard`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No page opens for the wrong role
- **Responsible:** Developer

### SHR-SEC-02

- **Category:** D. Security and privacy
- **Objective:** Photos and records are private
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Two farmers and an anonymous visitor
- **Steps:**
  1. Copy the photo address of farmer 1.
  2. Open it as farmer 2.
  3. Open it without login.
- **Expected result:** Refused
- **Actual result:** As expected. Automated: `test_farmer_cannot_view_another_users_diagnosis_image`. Developer probe, Linux, 28 December 2026: farmer 2 got 404 and the visitor was sent to login
- **Evidence type:** Automated, Developer probe
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** Never visible to another farmer
- **Responsible:** Developer

### SHR-SEC-03

- **Category:** D. Security and privacy
- **Objective:** Forms from other websites are refused
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Requests without the security token
- **Steps:**
  1. Send each form without its token.
  2. Repeat with a valid token.
- **Expected result:** Refused without the token
- **Actual result:** As expected. Automated: `test_csrf_protects_post_routes`, `test_new_forms_require_a_csrf_token`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** All forms refused without a token
- **Responsible:** Developer

### SHR-SEC-04

- **Category:** D. Security and privacy
- **Objective:** Repeated wrong passwords are slowed or blocked
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One account and 200 wrong passwords
- **Steps:**
  1. Send wrong passwords repeatedly.
  2. Send the right password.
- **Expected result:** A limit starts after a few attempts
- **Actual result:** **Failed.** Developer probe, Linux, 28 December 2026: 200 wrong passwords were all allowed, and the right one then worked. Known issue KI-02
- **Evidence type:** Developer probe
- **Status:** Failed
- **Priority:** Critical
- **Acceptance criteria:** A limit exists, ends after a waiting time and has a test
- **Responsible:** Developer

### SHR-SEC-08

- **Category:** D. Security and privacy
- **Objective:** A copied login cookie stops working after logout
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** One farmer account
- **Steps:**
  1. Log in and copy the session cookie.
  2. Log out.
  3. Put the copied cookie back and open the dashboard.
- **Expected result:** Login is required
- **Actual result:** **Failed.** Developer probe, Linux, 28 December 2026: the dashboard opened with the old cookie. Known issue KI-04
- **Evidence type:** Developer probe
- **Status:** Failed
- **Priority:** High
- **Acceptance criteria:** The old cookie is refused after logout and after a password change
- **Responsible:** Developer

### SHR-SEC-09

- **Category:** D. Security and privacy
- **Objective:** Session cookies are protected and expire
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Browser developer tools
- **Steps:**
  1. Log in.
  2. Read the cookie settings.
  3. Repeat with production settings over HTTPS.
- **Expected result:** HttpOnly and SameSite=Lax; expiry after 12 hours; Secure in production
- **Actual result:** As expected on a development server. Developer probe, Linux, 28 December 2026: HttpOnly, SameSite=Lax and a 12-hour expiry were present. Secure is set by the production configuration and was not seen on a real server
- **Evidence type:** Developer probe
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** All four properties present on the public server, checked again in SHR-SEC-05
- **Responsible:** Developer

### SHR-SEC-10

- **Category:** D. Security and privacy
- **Objective:** Hostile text in forms is harmless
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** A script as a user name; a database command as an email
- **Steps:**
  1. Register with a script as the name.
  2. Open the administrator farmer list.
  3. Try to log in with a database command.
- **Expected result:** The text is shown as plain text; login is refused
- **Actual result:** As expected. Developer probe, Linux, 28 December 2026: the script was displayed as text and the login was refused
- **Evidence type:** Developer probe
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No script runs and no data leaks
- **Responsible:** Developer

### SHR-SEC-11

- **Category:** D. Security and privacy
- **Objective:** Security headers are sent
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** None
- **Steps:**
  1. Open a page.
  2. Read the response headers.
- **Expected result:** Framing, content-type and referrer protection are present
- **Actual result:** As expected. Automated: `test_security_headers_are_present`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** All expected headers on every page
- **Responsible:** Developer

### SHR-SEC-12

- **Category:** D. Security and privacy
- **Objective:** Secrets stay out of the code and are required in production
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Project files and production setting
- **Steps:**
  1. Search the project for keys and passwords.
  2. Start in production without `SECRET_KEY`.
- **Expected result:** No secret in tracked files; the start is refused
- **Actual result:** As expected. Automated: `test_production_requires_configured_secret_key`. `.gitignore` excludes `.env` files, the database and uploads
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No secret in Git
- **Responsible:** Developer

### SHR-SEC-13

- **Category:** D. Security and privacy
- **Objective:** Database and photos can be recovered from a backup
- **Preconditions:** CropGuard stopped, or the database copied with the SQLite backup function
- **Test data or evidence:** One diagnosis with a photo
- **Steps:**
  1. Copy the database and the upload folder.
  2. Start a second copy of CropGuard with them.
  3. Open the diagnosis and its photo.
  4. Run the SQLite integrity check.
- **Expected result:** Record and photo open; the check says ok
- **Actual result:** As expected. Developer probe, Linux, 28 December 2026: record and photo opened, and the integrity check said ok. Not repeated on a server
- **Evidence type:** Developer probe
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** A rehearsal succeeds before each release
- **Responsible:** Developer

### SHR-SEC-05

- **Category:** D. Security and privacy
- **Objective:** Server settings are safe before public use
- **Preconditions:** Public server with HTTPS
- **Test data or evidence:** Server settings
- **Steps:**
  1. Check HTTPS and the redirect from HTTP.
  2. Check debug mode, secret key and cookie settings.
  3. Check file permissions of the database and uploads.
  4. Check that backups run.
- **Expected result:** All safe
- **Actual result:** No public server exists
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Critical
- **Acceptance criteria:** Checklist signed off
- **Responsible:** Developer and security reviewer

### SHR-SEC-06

- **Category:** D. Security and privacy
- **Objective:** An independent person reviews security
- **Preconditions:** SHR-SEC-04, SHR-SEC-05 and SHR-SEC-08 fixed or passed
- **Test data or evidence:** Running test site and source code
- **Steps:**
  1. Agree the scope.
  2. Review the code and test the site.
  3. Fix findings.
  4. Retest.
- **Expected result:** No serious open finding
- **Actual result:** No review done
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Critical
- **Acceptance criteria:** All serious findings fixed
- **Responsible:** Security reviewer

### SHR-SEC-07

- **Category:** D. Security and privacy
- **Objective:** Installed packages have no serious known problem
- **Preconditions:** Internet access
- **Test data or evidence:** `requirements*.txt`
- **Steps:**
  1. Run a package audit.
  2. Read each notice.
  3. Update or record the reason.
- **Expected result:** No unresolved serious problem
- **Actual result:** As expected. Manual run by the developer, 27 December 2026: one Pillow notice left, in a function CropGuard does not use
- **Evidence type:** Developer probe
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Repeated before each release
- **Responsible:** Developer

### SHR-PRI-02

- **Category:** D. Security and privacy
- **Objective:** Deleting an account ends its permission
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Farmer with a permitted case
- **Steps:**
  1. Delete the account.
  2. Export the settled cases.
- **Expected result:** Nothing from that farmer is exported
- **Actual result:** As expected. Automated: `test_deleting_an_account_ends_its_consent`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No permitted case remains
- **Responsible:** Developer

### SHR-PRI-03

- **Category:** D. Security and privacy
- **Objective:** Exports contain no names or exact times
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Permitted and settled cases
- **Steps:**
  1. Run the export.
  2. Search for names, emails and exact times.
- **Expected result:** None found
- **Actual result:** As expected. Automated: `test_export_contains_only_permitted_settled_cases_without_names`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No personal detail in any export
- **Responsible:** Developer

### SHR-PRI-04

- **Category:** D. Security and privacy
- **Objective:** Farmers understand the permission question
- **Preconditions:** Somali wording approved by the owner
- **Test data or evidence:** At least five farmers
- **Steps:**
  1. Read the question to each farmer.
  2. Ask them to explain it in their own words.
  3. Ask how they can stop.
- **Expected result:** They know what they allow and that they can stop
- **Actual result:** The Somali question is hidden until the owner approves it
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** Critical
- **Acceptance criteria:** All asked farmers understand it
- **Responsible:** Owner and somali language reviewer

### SHR-PRI-05

- **Category:** D. Security and privacy
- **Objective:** No person can be recognised in shared photos
- **Preconditions:** Exported local photos
- **Test data or evidence:** Every photo that will be shared
- **Steps:**
  1. Look at each photo.
  2. Remove or crop faces, documents and signs.
  3. Record who checked.
- **Expected result:** No person can be recognised
- **Actual result:** No export exists. The software does not detect faces
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Every shared photo checked
- **Responsible:** Owner

## E. Interface and languages

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [SHR-UI-01](#shr-ui-01) | Every administrator table fits and stays usable at all widths | Automated, Browser script | High | Passed |
| [SHR-UI-02](#shr-ui-02) | Search, filter, rows per page, paging, edit and delete work in tables | Browser script | High | Passed |
| [SHR-UI-03](#shr-ui-03) | The logged-out message is visible and never covers anything | Automated, Browser script | High | Passed |
| [SHR-UI-04](#shr-ui-04) | Other messages follow the same rules | Browser script | Medium | Passed |
| [SHR-UI-05](#shr-ui-05) | The language selector shows the CropGuard mark and a globe | Automated, Browser script | High | Passed |
| [SHR-UI-06](#shr-ui-06) | Farmer pages fit all widths | Browser script | High | Passed |
| [SHR-UI-07](#shr-ui-07) | The preliminary notice is correct in both languages | Automated, Browser script | Critical | Passed |
| [SHR-UI-08](#shr-ui-08) | CropGuard works with a screen reader | None yet | Medium | Not tested |
| [SHR-UI-09](#shr-ui-09) | CropGuard works in the common browsers | None yet | Medium | Not tested |
| [SHR-UI-10](#shr-ui-10) | Forms explain mistakes without losing the farmer's input | Automated | Medium | Passed |
| [SHR-DEV-05](#shr-dev-05) | The interface can be used on a phone in both languages | Browser script | High | Passed |
| [SHR-DEV-01](#shr-dev-01) | The live camera works on Android | Simulated photo result | High | Not tested |
| [SHR-DEV-02](#shr-dev-02) | The live camera works on iPhone | Simulated photo result | Medium | Not tested |
| [SHR-DEV-03](#shr-dev-03) | Photos from a phone gallery are handled | None yet | High | Not tested |
| [SHR-DEV-04](#shr-dev-04) | A weak connection does not lose or double a diagnosis | None yet | Medium | Not tested |
| [SHR-LAN-01](#shr-lan-01) | Every interface text has Somali | Automated | High | Passed |
| [SHR-LAN-02](#shr-lan-02) | Only approved safety text is shown in Somali | Automated | Critical | Passed |
| [SHR-LAN-03](#shr-lan-03) | Rare reasons and photo states are translated | Automated | Medium | Passed |
| [SHR-LAN-04](#shr-lan-04) | Expert Reviews are complete in both languages | Automated, Browser script | Medium | Passed |
| [SHR-LAN-05](#shr-lan-05) | English text has not changed | Browser script | High | Passed |
| [SHR-LAN-06](#shr-lan-06) | The owner decides the remaining Somali safety and consent lines | Review | Critical | Awaiting expert review |
| [SHR-LAN-07](#shr-lan-07) | Administrator editing messages are in Somali | Developer probe | Low | Failed |

### SHR-UI-01

- **Category:** E. Interface and languages
- **Objective:** Every administrator table fits and stays usable at all widths
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** All ten administrator pages, long names and long Somali text; 375, 430, 768, 1024 and 1440 pixels
- **Steps:**
  1. Open each page at each width.
  2. Look for sideways scrolling, cut text and hidden buttons.
  3. Repeat in Af-Soomaali.
- **Expected result:** No page is wider than the screen; every action button is visible
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026: 10 pages, 5 widths, 2 languages, 100 of 100 without a problem. Automated: `test_action_cells_are_marked_in_both_languages`
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No overflow and no hidden information or button
- **Responsible:** Developer

### SHR-UI-02

- **Category:** E. Interface and languages
- **Objective:** Search, filter, rows per page, paging, edit and delete work in tables
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** 16 care recommendations; 375 and 1440 pixels
- **Steps:**
  1. Search for a word.
  2. Search for a word that does not exist.
  3. Filter by crop.
  4. Show 25 rows.
  5. Go to page 2.
  6. Edit and delete one record.
- **Expected result:** 8, 0, 8, 16 and 6 rows; edit and delete work
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026 in both languages. One record was deleted at 375 pixels. The tables have never had column sorting
- **Evidence type:** Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** The same results on phone and desktop
- **Responsible:** Developer

### SHR-UI-03

- **Category:** E. Interface and languages
- **Objective:** The logged-out message is visible and never covers anything
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Both languages; 375, 430, 768, 1024 and 1440 pixels
- **Steps:**
  1. Log out.
  2. Measure the gap to the header.
  3. Check overlap.
  4. Close the message.
- **Expected result:** The message sits below the header, wraps and closes
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026: 10 of 10. The gap is 24 pixels; it was 0 before this update. Automated: `test_logout_message_is_kept_and_uses_the_chosen_language`
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No overlap at any width in either language
- **Responsible:** Developer

### SHR-UI-04

- **Category:** E. Interface and languages
- **Objective:** Other messages follow the same rules
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Login required, wrong password, registration error and saved change; 375, 430, 768, 1024 and 1440 pixels
- **Steps:**
  1. Trigger each message.
  2. Measure overlap and width.
  3. Repeat in Af-Soomaali.
- **Expected result:** No overlap and no overflow
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026: 40 of 40
- **Evidence type:** Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No overlap at any width
- **Responsible:** Developer

### SHR-UI-05

- **Category:** E. Interface and languages
- **Objective:** The language selector shows the CropGuard mark and a globe
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Public, farmer and administrator headers; 375, 430, 768, 1024 and 1440 pixels
- **Steps:**
  1. Look at the header.
  2. Change the language.
  3. Repeat with the keyboard only.
- **Expected result:** Icons are aligned, nothing overlaps, and switching works
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026: 20 of 20 positions correct; Tab reaches the selector, focus is visible and the arrow key changes the language. Automated: `test_language_selector_has_logo_globe_and_label`
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Works with mouse and keyboard in both languages
- **Responsible:** Developer

### SHR-UI-06

- **Category:** E. Interface and languages
- **Objective:** Farmer pages fit all widths
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Result, history and dashboard; 375, 430, 768, 1024 and 1440 pixels
- **Steps:**
  1. Open each page at each width.
  2. Repeat in Af-Soomaali.
- **Expected result:** No sideways scrolling and no text outside its card
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026: 30 of 30
- **Evidence type:** Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Page width equals screen width
- **Responsible:** Developer

### SHR-UI-07

- **Category:** E. Interface and languages
- **Objective:** The preliminary notice is correct in both languages
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** The wording approved by the owner on 28 December 2026
- **Steps:**
  1. Open one result for each of the seven outcomes.
  2. Count the notice in each language.
- **Expected result:** Exactly once on each page, in the chosen language
- **Actual result:** As expected. Automated: `test_notice_is_shown_once_in_every_outcome`, `test_no_other_held_line_is_released_with_it`, `test_owner_decision_is_recorded_in_the_approval_file`. Browser script, Linux Chrome, 28 December 2026: 28 of 28 pages, both crops
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** Never missing, doubled or mixed
- **Responsible:** Developer

### SHR-UI-08

- **Category:** E. Interface and languages
- **Objective:** CropGuard works with a screen reader
- **Preconditions:** NVDA on Windows, or TalkBack on Android
- **Test data or evidence:** One full diagnosis
- **Steps:**
  1. Turn on the screen reader.
  2. Log in, make a diagnosis and read the result.
  3. Use one administrator table.
- **Expected result:** Every control has a name, and messages are read out
- **Actual result:** Not run. Labels and message roles exist in the code
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Medium
- **Acceptance criteria:** A diagnosis can be completed without looking at the screen
- **Responsible:** Tester

### SHR-UI-09

- **Category:** E. Interface and languages
- **Objective:** CropGuard works in the common browsers
- **Preconditions:** Chrome, Edge, Firefox and Safari
- **Test data or evidence:** One full diagnosis in each
- **Steps:**
  1. Make a diagnosis with a photo.
  2. Open the administrator tables.
  3. Change the language.
- **Expected result:** The same behaviour in each
- **Actual result:** Only Chrome was tested. The new message spacing needs a browser from 2023 or later (`:has()`); older browsers show the message without the extra gap
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Medium
- **Acceptance criteria:** No blocking problem in current versions
- **Responsible:** Tester

### SHR-UI-10

- **Category:** E. Interface and languages
- **Objective:** Forms explain mistakes without losing the farmer's input
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Empty form, wrong file and short password
- **Steps:**
  1. Submit each mistake.
  2. Read the message.
  3. Correct it and submit.
- **Expected result:** A clear message in the chosen language
- **Actual result:** As expected. Automated: `test_notices_after_submitting_are_translated`, `test_invalid_upload_does_not_create_diagnosis`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No record is created from an invalid form
- **Responsible:** Developer

### SHR-DEV-05

- **Category:** E. Interface and languages
- **Objective:** The interface can be used on a phone in both languages
- **Preconditions:** A phone or a phone-size window
- **Test data or evidence:** Result, history and form pages
- **Steps:**
  1. Open each page.
  2. Use every button with a thumb.
- **Expected result:** No sideways scrolling; buttons are large enough
- **Actual result:** As expected in a phone-size window. Browser script, Linux Chrome, 28 December 2026 at 375 pixels. Real phones are SHR-DEV-01 and SHR-DEV-02
- **Evidence type:** Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** Action buttons are at least 44 pixels high
- **Responsible:** Developer

### SHR-DEV-01

- **Category:** E. Interface and languages
- **Objective:** The live camera works on Android
- **Preconditions:** A real Android phone and an HTTPS address
- **Test data or evidence:** A leaf
- **Steps:**
  1. Allow the camera.
  2. Take, retake and use a photo.
  3. Submit.
- **Expected result:** The photo is attached and analysed
- **Actual result:** Not run. Only simulated camera tests exist
- **Evidence type:** Simulated photo result
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** Works in Chrome on two phone models
- **Responsible:** Tester

### SHR-DEV-02

- **Category:** E. Interface and languages
- **Objective:** The live camera works on iPhone
- **Preconditions:** A real iPhone and an HTTPS address
- **Test data or evidence:** A leaf
- **Steps:**
  1. Allow the camera in Safari.
  2. Take, retake and use a photo.
  3. Submit.
- **Expected result:** The photo is attached and analysed
- **Actual result:** Not run. Only simulated camera tests exist
- **Evidence type:** Simulated photo result
- **Status:** Not tested
- **Priority:** Medium
- **Acceptance criteria:** Works in Safari
- **Responsible:** Tester

### SHR-DEV-03

- **Category:** E. Interface and languages
- **Objective:** Photos from a phone gallery are handled
- **Preconditions:** Real phones
- **Test data or evidence:** Large, turned and HEIC photos
- **Steps:**
  1. Choose each photo.
  2. Submit.
  3. Read the message if it is refused.
- **Expected result:** Accepted, or a clear message
- **Actual result:** Not run on phones. Photos over 5 MB or 20 megapixels are refused
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** No confusing failure
- **Responsible:** Tester

### SHR-DEV-04

- **Category:** E. Interface and languages
- **Objective:** A weak connection does not lose or double a diagnosis
- **Preconditions:** Mobile network, or a slowed browser
- **Test data or evidence:** One diagnosis with a photo
- **Steps:**
  1. Submit during a weak signal.
  2. Reload the page.
  3. Open History.
- **Expected result:** One record, or a clear message
- **Actual result:** Not run
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Medium
- **Acceptance criteria:** No lost or doubled diagnosis
- **Responsible:** Tester

### SHR-LAN-01

- **Category:** E. Interface and languages
- **Objective:** Every interface text has Somali
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Somali catalog
- **Steps:**
  1. Run `python -m pytest -q tests/test_somali_interface.py`.
  2. Read any missing text it lists.
- **Expected result:** Only lines held for the owner are missing from the main catalog
- **Actual result:** As expected. Automated: `test_every_interface_text_has_somali`, `test_knowledge_base_and_model_names_have_somali`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No other missing text
- **Responsible:** Developer

### SHR-LAN-02

- **Category:** E. Interface and languages
- **Objective:** Only approved safety text is shown in Somali
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** The approval file with approved, pending and needs-correction lines
- **Steps:**
  1. Set a line to each status.
  2. Run `flask --app run apply-somali-review`.
  3. Restart and open a result.
- **Expected result:** Approved lines are in Somali; the others stay in English; the consent question stays hidden until approved
- **Actual result:** As expected. Automated: `test_each_status_has_its_own_effect`, `test_main_catalog_holds_back_exactly_the_unapproved_groups`, `test_only_approval_shows_the_consent_question`, `test_conflict_warning_stays_in_english_until_approved`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No unapproved safety text in Somali
- **Responsible:** Developer

### SHR-LAN-03

- **Category:** E. Interface and languages
- **Objective:** Rare reasons and photo states are translated
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** All 22 reason codes and every photo state
- **Steps:**
  1. Show each code in Af-Soomaali.
  2. Compare with English.
- **Expected result:** In Somali, or in English when held for approval
- **Actual result:** As expected. Automated: `test_every_reason_and_advice_code_is_translated`, `test_every_photo_status_is_translated`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No other untranslated code
- **Responsible:** Developer

### SHR-LAN-04

- **Category:** E. Interface and languages
- **Objective:** Expert Reviews are complete in both languages
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Two administrator accounts
- **Steps:**
  1. Open the list, form, error, confirmation and settled case.
  2. Repeat in Af-Soomaali.
- **Expected result:** All in the chosen language
- **Actual result:** As expected. Automated: `test_review_workflow_is_complete_in_both_languages`. Browser script, Linux Chrome, 28 December 2026: 4 of 4 page types
- **Evidence type:** Automated, Browser script
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No untranslated text
- **Responsible:** Developer

### SHR-LAN-05

- **Category:** E. Interface and languages
- **Objective:** English text has not changed
- **Preconditions:** Previous version and this update
- **Test data or evidence:** 15 pages with the same data
- **Steps:**
  1. Save the text of each page in both versions.
  2. Compare.
- **Expected result:** Identical
- **Actual result:** As expected. Browser script, Linux Chrome, 28 December 2026: 15 of 15 pages identical
- **Evidence type:** Browser script
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No difference
- **Responsible:** Developer

### SHR-LAN-06

- **Category:** E. Interface and languages
- **Objective:** The owner decides the remaining Somali safety and consent lines
- **Preconditions:** `translations/somali-owner-approval.csv`
- **Test data or evidence:** 15 safety or permission lines and the consent question
- **Steps:**
  1. Read each line.
  2. Set approved or needs-correction.
  3. Run `flask --app run apply-somali-review`.
  4. Restart.
- **Expected result:** Every line decided
- **Actual result:** The preliminary notice was approved on 28 December 2026. In the delivered file the other 16 lines are pending. The owner's own file may hold more decisions, and the installer keeps them
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** Critical
- **Acceptance criteria:** All lines decided
- **Responsible:** Owner and somali language reviewer

### SHR-LAN-07

- **Category:** E. Interface and languages
- **Objective:** Administrator editing messages are in Somali
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** None
- **Steps:**
  1. Trigger each message in Af-Soomaali.
  2. List the English ones.
- **Expected result:** Shown in Somali
- **Actual result:** **Failed.** Developer probe: about 50 messages are still English. Known issue KI-03
- **Evidence type:** Developer probe
- **Status:** Failed
- **Priority:** Low
- **Acceptance criteria:** No English message on a Somali page
- **Responsible:** Developer

## F. Integration and deployment

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [SHR-APP-01](#shr-app-01) | The previous version passes on the owner's Windows computer | Manual, Windows | High | Passed |
| [SHR-APP-03](#shr-app-03) | This update passes on the owner's Windows computer | None yet | Critical | Not tested |
| [SHR-APP-04](#shr-app-04) | GitHub Actions pass on Linux and Windows | None yet | Critical | Not tested |
| [SHR-INT-01](#shr-int-01) | Flask and SQLite start, upgrade and protect data | Automated | Critical | Passed |
| [SHR-INT-02](#shr-int-02) | TensorFlow and MobileNetV2 work together, and CropGuard runs without them | Automated | High | Passed |
| [SHR-INT-03](#shr-int-03) | A clean installation on Windows works from the README | None yet | Medium | Not tested |
| [SHR-INT-04](#shr-int-04) | The update can be installed and undone exactly | Automated | Critical | Passed |
| [SHR-INT-05](#shr-int-05) | Code checks pass | Automated | Medium | Passed |
| [SHR-INT-06](#shr-int-06) | The production setup is safe and stable | None yet | High | Not tested |
| [SHR-INT-07](#shr-int-07) | Camera permission works over HTTPS | Simulated photo result | High | Not tested |
| [SHR-INT-08](#shr-int-08) | Backup and rollback work on the server | None yet | Critical | Not tested |

### SHR-APP-01

- **Category:** F. Integration and deployment
- **Objective:** The previous version passes on the owner's Windows computer
- **Preconditions:** Windows, Python 3.12.8, virtual environment
- **Test data or evidence:** Somali and testing update of 28 December 2026
- **Steps:**
  1. Run `python -m pytest -q`.
  2. Run `node --test tests/test_camera_upload.cjs`.
- **Expected result:** All pass
- **Actual result:** As expected. Manual, owner: 178 Python tests, 365 subtests and 15 camera tests passed
- **Evidence type:** Manual, Windows
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No failure
- **Responsible:** Owner

### SHR-APP-03

- **Category:** F. Integration and deployment
- **Objective:** This update passes on the owner's Windows computer
- **Preconditions:** This update installed on Windows
- **Test data or evidence:** None
- **Steps:**
  1. Run `python install.py check`, then `install`.
  2. Run `python -m pytest -q`.
  3. Run `node --test tests/test_camera_upload.cjs`.
  4. Open the pages in the report.
- **Expected result:** 186 Python tests and 15 camera tests pass
- **Actual result:** Not run on Windows yet. On Linux all passed
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Critical
- **Acceptance criteria:** No failure on the owner's computer
- **Responsible:** Owner

### SHR-APP-04

- **Category:** F. Integration and deployment
- **Objective:** GitHub Actions pass on Linux and Windows
- **Preconditions:** The branch is pushed and a pull request to `main` is open
- **Test data or evidence:** None
- **Steps:**
  1. Open the pull request.
  2. Open the Actions page.
  3. Read each job.
- **Expected result:** Every job is green
- **Actual result:** Not run. This update was not committed or pushed. The same commands passed on Linux
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Critical
- **Acceptance criteria:** Every job green before merging
- **Responsible:** Owner or repository maintainer

### SHR-INT-01

- **Category:** F. Integration and deployment
- **Objective:** Flask and SQLite start, upgrade and protect data
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Empty database; database of an earlier version
- **Steps:**
  1. Start with no database.
  2. Start with an old database.
  3. Compare all old rows.
- **Expected result:** New databases are seeded; old rows stay unchanged
- **Actual result:** As expected. Automated: `test_initialization_creates_seeded_knowledge_base`, `test_existing_database_is_adopted_without_any_change`, `test_failed_update_leaves_the_database_unchanged`
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** No existing row changed
- **Responsible:** Developer

### SHR-INT-02

- **Category:** F. Integration and deployment
- **Objective:** TensorFlow and MobileNetV2 work together, and CropGuard runs without them
- **Preconditions:** Two Python environments
- **Test data or evidence:** TensorFlow 2.22.0 with Keras 3.16.0; and no TensorFlow
- **Steps:**
  1. Run all tests with TensorFlow.
  2. Run all tests without it.
- **Expected result:** All pass; without TensorFlow the model tests are skipped
- **Actual result:** As expected. Automated: 186 passed with the model; 176 passed and 10 were skipped without it
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** High
- **Acceptance criteria:** No failure in either environment
- **Responsible:** Developer

### SHR-INT-03

- **Category:** F. Integration and deployment
- **Objective:** A clean installation on Windows works from the README
- **Preconditions:** A Windows computer without CropGuard
- **Test data or evidence:** README.md
- **Steps:**
  1. Follow the README step by step.
  2. Create an administrator.
  3. Make a diagnosis with a photo.
- **Expected result:** It works without extra help
- **Actual result:** Not run on a clean computer
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Medium
- **Acceptance criteria:** A second person succeeds without help
- **Responsible:** Tester

### SHR-INT-04

- **Category:** F. Integration and deployment
- **Objective:** The update can be installed and undone exactly
- **Preconditions:** A copy of the previous version, also one with more Somali approvals
- **Test data or evidence:** The update package
- **Steps:**
  1. Run check, install and the tests.
  2. Run undo.
  3. Compare all files.
- **Expected result:** Installed files match; undo restores every file; other approvals are kept
- **Actual result:** As expected. Automated rehearsal on Linux: see `TEST_RESULTS.txt` in the package. Not run on Windows
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Critical
- **Acceptance criteria:** Every file identical after undo
- **Responsible:** Developer

### SHR-INT-05

- **Category:** F. Integration and deployment
- **Objective:** Code checks pass
- **Preconditions:** This update installed in a test copy
- **Test data or evidence:** Pylint and Flake8
- **Steps:**
  1. Run `python -m pylint run.py config.py app evaluation tests`.
  2. Run `python -m flake8 . --count --select=E9,F63,F7,F82`.
- **Expected result:** 10.00 and 0
- **Actual result:** As expected. Automated: Pylint 10.00 of 10 and Flake8 0. One-off scripts that must not be committed are not included
- **Evidence type:** Automated
- **Status:** Passed
- **Priority:** Medium
- **Acceptance criteria:** No message
- **Responsible:** Developer

### SHR-INT-06

- **Category:** F. Integration and deployment
- **Objective:** The production setup is safe and stable
- **Preconditions:** A server for testing
- **Test data or evidence:** `APP_ENV=production`, a WSGI server and a reverse proxy
- **Steps:**
  1. Start with a WSGI server, not the Flask development server.
  2. Run ten diagnoses at the same time.
  3. Restart the server.
- **Expected result:** No error; data is kept
- **Actual result:** Not run. No server exists
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** Ten simultaneous users without an error
- **Responsible:** Developer

### SHR-INT-07

- **Category:** F. Integration and deployment
- **Objective:** Camera permission works over HTTPS
- **Preconditions:** A public HTTPS address
- **Test data or evidence:** A phone
- **Steps:**
  1. Open the site over HTTPS.
  2. Allow the camera.
  3. Refuse it once and recover.
- **Expected result:** The camera opens; after a refusal the farmer can still choose a photo
- **Actual result:** Not run over HTTPS. The rule that the camera needs HTTPS has a simulated camera test
- **Evidence type:** Simulated photo result
- **Status:** Not tested
- **Priority:** High
- **Acceptance criteria:** Works on Android and iPhone
- **Responsible:** Tester

### SHR-INT-08

- **Category:** F. Integration and deployment
- **Objective:** Backup and rollback work on the server
- **Preconditions:** SHR-INT-06 passed
- **Test data or evidence:** Server data
- **Steps:**
  1. Run the scheduled backup.
  2. Restore it on a second machine.
  3. Go back one version.
- **Expected result:** Data and the earlier version are restored
- **Actual result:** Not run. SHR-SEC-13 covers a local rehearsal only
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Critical
- **Acceptance criteria:** Restored within the time the owner accepts
- **Responsible:** Developer

## G. Agricultural field validation

Tests for each disease are in the crop roadmaps.

| Test | Objective | Evidence type | Priority | Status |
| --- | --- | --- | --- | --- |
| [SHR-FLD-01](#shr-fld-01) | Collect local farm photos | Field | Critical | Blocked by field evidence |
| [SHR-FLD-02](#shr-fld-02) | Two experts label every case independently | Field | Critical | Blocked by field evidence |
| [SHR-FLD-03](#shr-fld-03) | Measure how well the two experts agree | Field | High | Blocked by field evidence |
| [SHR-FLD-12](#shr-fld-12) | Confirm difficult cases in the field or laboratory | Field | High | Blocked by field evidence |
| [SHR-FLD-04](#shr-fld-04) | Keep farms separate between training, validation and testing | Field | Critical | Blocked by field evidence |
| [SHR-FLD-05](#shr-fld-05) | Measure precision, recall, F1 and confusion for each disease | Field | Critical | Blocked by field evidence |
| [SHR-FLD-06](#shr-fld-06) | Measure how often non-plant photos are accepted | Field | High | Blocked by field evidence |
| [SHR-FLD-07](#shr-fld-07) | Set photo-quality limits from local photos | Field | Medium | Blocked by field evidence |
| [SHR-FLD-08](#shr-fld-08) | Calibrate the scores | Field | High | Blocked by field evidence |
| [SHR-FLD-09](#shr-fld-09) | Pass the release gates once, on sealed data | Field | Critical | Blocked by field evidence |
| [SHR-FLD-10](#shr-fld-10) | Run a supervised pilot | None yet | Critical | Not tested |
| [SHR-FLD-11](#shr-fld-11) | Approve the starting values and gates | Review | High | Awaiting expert review |

### SHR-FLD-01

- **Category:** G. Agricultural field validation
- **Objective:** Collect local farm photos
- **Preconditions:** Consent wording approved; field team trained
- **Test data or evidence:** Both crops, all diseases, healthy plants; farms around Bosaso
- **Steps:**
  1. Plan farms, months, phones and light.
  2. Ask permission in Somali.
  3. Photograph the whole plant and close-ups.
  4. Record a farm code, never a name.
  5. Record soil, stage and visible signs.
- **Expected result:** Enough varied cases
- **Actual result:** No cases yet
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Critical
- **Acceptance criteria:** Plan about 150 confirmed cases per disease from at least 20 farms
- **Responsible:** Owner and field team

### SHR-FLD-02

- **Category:** G. Agricultural field validation
- **Objective:** Two experts label every case independently
- **Preconditions:** Two people qualified to identify crop diseases
- **Test data or evidence:** Permitted cases in Expert Reviews
- **Steps:**
  1. Give each expert an own account.
  2. Each labels every case without seeing CropGuard's answer.
  3. Record the method: photo, field visit or laboratory.
- **Expected result:** Two labels per case
- **Actual result:** No review has been submitted
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Critical
- **Acceptance criteria:** Every used case has two labels
- **Responsible:** Two agronomists

### SHR-FLD-03

- **Category:** G. Agricultural field validation
- **Objective:** Measure how well the two experts agree
- **Preconditions:** SHR-FLD-02 complete
- **Test data or evidence:** Both labels before any discussion
- **Steps:**
  1. Compare the labels.
  2. Calculate agreement for each disease.
  3. Send differences to a third expert or a laboratory.
- **Expected result:** Agreement for each disease
- **Actual result:** No labels exist. The tool does not calculate this figure yet
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Agree the needed level with an agronomist first
- **Responsible:** Agronomist and developer

### SHR-FLD-12

- **Category:** G. Agricultural field validation
- **Objective:** Confirm difficult cases in the field or laboratory
- **Preconditions:** A laboratory or plant clinic is available
- **Test data or evidence:** Cases where the experts disagree, and a sample of the others
- **Steps:**
  1. Visit the farm again or take a sample.
  2. Send it to the laboratory.
  3. Record the report number.
- **Expected result:** A confirmed cause
- **Actual result:** No visit or sample yet
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Every disputed case is confirmed or left out
- **Responsible:** Agronomist

### SHR-FLD-04

- **Category:** G. Agricultural field validation
- **Objective:** Keep farms separate between training, validation and testing
- **Preconditions:** Exported cases
- **Test data or evidence:** Farm codes and photo fingerprints
- **Steps:**
  1. Run `python -m evaluation.split`.
  2. Check that no farm is in two parts.
  3. Seal the test part.
- **Expected result:** No farm, farmer or near-identical photo in two parts
- **Actual result:** No local cases exist. The tool passed with invented data: `test_farms_and_near_duplicates_never_cross_splits`
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Critical
- **Acceptance criteria:** No overlap
- **Responsible:** Developer

### SHR-FLD-05

- **Category:** G. Agricultural field validation
- **Objective:** Measure precision, recall, F1 and confusion for each disease
- **Preconditions:** SHR-FLD-02 and SHR-FLD-04 complete
- **Test data or evidence:** Sealed test part
- **Steps:**
  1. Run `python -m evaluation.evaluate`.
  2. Read each disease with its uncertainty.
  3. Compare photo only, symptoms only and the combined decision.
- **Expected result:** A table for each disease
- **Actual result:** No local cases exist. The calculations passed with invented data: `test_class_measures`
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Critical
- **Acceptance criteria:** At least 30 test cases per disease; at least 60% found (proposed gate)
- **Responsible:** Developer and agronomist

### SHR-FLD-06

- **Category:** G. Agricultural field validation
- **Objective:** Measure how often non-plant photos are accepted
- **Preconditions:** Local photos collected
- **Test data or evidence:** At least 100 non-plant photos in the test part
- **Steps:**
  1. Add them to the evaluation.
  2. Count the accepted ones.
- **Expected result:** Refused
- **Actual result:** No local set exists. On public photos about 14% were accepted
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** At most 5% accepted (proposed gate)
- **Responsible:** Developer

### SHR-FLD-07

- **Category:** G. Agricultural field validation
- **Objective:** Set photo-quality limits from local photos
- **Preconditions:** Validation part ready
- **Test data or evidence:** Sharp, blurred, dark and distant photos
- **Steps:**
  1. Run `python -m evaluation.calibrate`.
  2. Check the limits on the test part.
- **Expected result:** Limits that separate usable from unusable photos
- **Actual result:** No local set exists. Current limits only advise
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Medium
- **Acceptance criteria:** Chosen on validation cases and checked on test cases
- **Responsible:** Developer

### SHR-FLD-08

- **Category:** G. Agricultural field validation
- **Objective:** Calibrate the scores
- **Preconditions:** Validation part: 200 plants, 20 per label, 100 non-plants, 20 farms
- **Test data or evidence:** Validation part only
- **Steps:**
  1. Run `python -m evaluation.calibrate`.
  2. Read the calibration error before and after.
- **Expected result:** A candidate, or a clear refusal
- **Actual result:** No local cases exist. Refusal of small data passed: `test_small_dataset_cannot_be_calibrated`
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** High
- **Acceptance criteria:** Minimum evidence reached and a lower error
- **Responsible:** Developer

### SHR-FLD-09

- **Category:** G. Agricultural field validation
- **Objective:** Pass the release gates once, on sealed data
- **Preconditions:** SHR-FLD-05 to SHR-FLD-08 complete
- **Test data or evidence:** Candidate and sealed test part
- **Steps:**
  1. Agree the gates in writing.
  2. Run `python -m evaluation.release` once.
  3. Record the opening of the test part.
  4. The owner and an agronomist sign.
- **Expected result:** All gates pass, or nothing is activated
- **Actual result:** No candidate exists. The gate logic passed: `test_candidate_is_ignored_until_every_gate_passed`
- **Evidence type:** Field
- **Status:** Blocked by field evidence
- **Priority:** Critical
- **Acceptance criteria:** Every gate passes at the first opening
- **Responsible:** Owner, developer and agronomist

### SHR-FLD-10

- **Category:** G. Agricultural field validation
- **Objective:** Run a supervised pilot
- **Preconditions:** All pilot conditions below are met
- **Test data or evidence:** A few farmers and one adviser
- **Steps:**
  1. Farmers use CropGuard beside the adviser.
  2. The adviser confirms every case before any treatment.
  3. Record wrong and unclear results.
  4. Meet weekly.
- **Expected result:** No harmful advice is followed
- **Actual result:** No pilot yet
- **Evidence type:** None yet
- **Status:** Not tested
- **Priority:** Critical
- **Acceptance criteria:** The adviser confirms each case, and every harmful error stops the pilot
- **Responsible:** Owner and agronomist

### SHR-FLD-11

- **Category:** G. Agricultural field validation
- **Objective:** Approve the starting values and gates
- **Preconditions:** An agronomist is available
- **Test data or evidence:** Half-explained rule, 10-point tie margin, case minimums and gates
- **Steps:**
  1. Explain each value.
  2. The agronomist accepts or changes it.
  3. Record the decision.
- **Expected result:** Written decision
- **Actual result:** All values are proposals
- **Evidence type:** Review
- **Status:** Awaiting expert review
- **Priority:** High
- **Acceptance criteria:** Agreed before the test part is opened
- **Responsible:** Agronomist

## Keeping these documents honest

1. Change a status only after running the test. Write the date, the version and what happened in **Actual result**.
2. Never mark a field or expert test as passed without the confirmed cases or the signed decision.
3. Add every failed test to known-issues.md.
4. Run `python -m pytest -q tests/test_crop_coverage.py`. It checks that every test has all fields, that failed tests are listed, and that the named automated tests exist.
