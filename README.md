# CropGuard – AI-Powered Maize and Tomato Disease Guidance

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Flask 3](https://img.shields.io/badge/Flask-3.x-000000.svg?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![TensorFlow 2.22](https://img.shields.io/badge/TensorFlow-2.22-FF6F00.svg?logo=tensorflow&logoColor=white)](https://www.tensorflow.org/)
[![Tests: pytest](https://img.shields.io/badge/Tests-pytest-0A9EDC.svg?logo=pytest&logoColor=white)](#testing)

**CropGuard** is a Flask-based, AI-assisted decision-support application for maize and tomato farmers. Its intended first use is in Bosaso, Puntland, Somalia. The interface is available in English and Somali.

It combines three parts:

1. **Symptom-based inference** that explains which rules and signs led to each possible disease.
2. **Image classification** with a pre-trained MobileNetV2 model.
3. **A decision engine** that compares the two and says openly when they disagree or when the evidence is too weak.

None of the three gives a confirmed diagnosis. The aim is to make crop disease guidance easier to understand and to reach.

> **Important:** CropGuard is a decision-support tool, not a replacement for professional agricultural diagnosis. AI image predictions are preliminary and have not yet been validated using a representative dataset of Somali field images and expert-confirmed diagnoses. CropGuard is still in development and is not ready for unsupervised use by farmers. See [Project status](#project-status-and-known-issues).

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [How CropGuard Works](#how-cropguard-works)
- [AI Image Classification](#ai-image-classification)
- [Symptom-Based Diagnosis](#symptom-based-diagnosis)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Installation and Setup](#installation-and-setup)
- [Configuration](#configuration)
- [Database](#database)
- [Security and Privacy](#security-and-privacy)
- [Testing](#testing)
- [Evaluation and Field Evidence](#evaluation-and-field-evidence)
- [Project Status and Known Issues](#project-status-and-known-issues)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [License](#license)
- [Project Information](#project-information)

---

## Overview

CropGuard addresses the difficulty farmers may experience when recognizing crop diseases and finding relevant agricultural guidance.

The application currently supports:

- **Maize**
- **Tomato**

Farmers can select symptoms observed on their crops and receive ranked disease possibilities based on a rule-based inference engine. They can also upload or capture a crop image to receive a separate AI-generated prediction.

The system is designed around two complementary diagnostic approaches:

1. **Rule-Based Diagnosis:** Evaluates farmer-selected symptoms using a structured agricultural knowledge base.
2. **AI Image Prediction:** Uses a pre-trained MobileNetV2 model to analyze uploaded crop images and generate a preliminary prediction.

The two approaches run independently. CropGuard then compares them and states one of [seven outcomes](#combined-decision), including open disagreement. It never averages the two scores, and an image prediction never overrides the symptom-based result.

## Key Features

### For Farmers

- Registration and login.
- English and Somali interface. The chosen language is remembered.
- Separate diagnosis workflows for maize and tomato.
- Interactive symptom selection, with a review step before submitting.
- Ranked disease possibilities with the rules and signs behind them.
- Preliminary photo prediction using MobileNetV2.
- Live camera capture, photo upload, drag and drop, and a preview.
- One of seven clear outcomes that compares the photo with the symptoms.
- Diagnosis history, disease guides, and treatment and prevention guidance.
- Optional permission to use a case for testing, which can be withdrawn. The question stays hidden in Somali until the project owner approves its wording.
- Responsive layout for phones, tablets and desktops.

### For Administrators

- Role-protected dashboard and reports.
- User account management.
- Crop, disease, symptom and rule management.
- Treatment and prevention guidance management.
- Diagnosis records with private photos and the stored AI prediction.
- Expert reviews: reviewers label permitted cases independently, without seeing the CropGuard result or each other's label. A case is settled only when two labels match.

### Data and Evaluation

- SQLite database with relational constraints.
- Versioned knowledge updates that only add records and never overwrite edited ones.
- Consent records for cases that may be used in evaluation.
- Private image storage outside the public folder.
- Export of permitted, settled cases without names.
- Evaluation, calibration and release-gate tools. They have not yet been used on real field data.

---

## How CropGuard Works

CropGuard collects two separate kinds of evidence and then compares them.

### 1. Symptom-Based Diagnosis

The farmer selects a crop and identifies the symptoms observed.

The rule engine evaluates the selected symptoms against the application's agricultural knowledge base and returns:

- Ranked possible diseases.
- Matching rules.
- Relevant symptom evidence.
- Match scores.
- Treatment and prevention guidance.
- Insufficient-evidence or no-match outcomes when appropriate.

### 2. AI Image Prediction

The farmer uploads or captures a crop image.

The image classifier processes the image using the pre-trained MobileNetV2 model and generates a prediction based on the model's learned image classes.

The image prediction is stored separately from the symptom-based result.

### Diagnostic Architecture

```text
             CropGuard Application
                      |
             Farmer chooses a crop
                      |
               Maize or Tomato
                      |
          +-----------+-----------+
          |                       |
    Select Symptoms          Upload Photo
          |                  (optional)
          v                       v
    Rule-Based Engine        MobileNetV2
          |                       |
          v                       v
    Symptom Evidence        Photo Evidence
          |                       |
          +-----------+-----------+
                      |
               Decision Engine
                      |
           One of seven outcomes
                      |
            Evidence and Guidance
```

### Combined Decision

The decision engine uses a fixed table, not a combined score. It always returns one of these outcomes:

| Outcome | Meaning |
|---|---|
| Photo and symptoms agree | Both name the same disease. Still a possibility, not proof |
| Photo with some symptom support | The symptoms only partly support the photo |
| Based on symptoms only | The photo was missing, unclear, or cannot recognize this disease |
| Photo and symptoms disagree | Both answers are shown, none is chosen, and treatment advice is held back behind a warning |
| Not enough evidence yet | Neither side names one disease |
| Not covered yet | The photo appears to show something CropGuard does not support |
| Photo not usable | The photo is blank or too small |

Each photo is read in eight fixed views. If the answer changes, the photo result is treated as uncertain. Blur and lighting checks only give advice, because their limits are not validated on local photos.

Set `HYBRID_DECISION_ENABLED=0` to return to separate results. Stored decisions are kept.

**Important:** The two scores are never averaged. Agreement between the photo and the symptoms is not proof of a disease.

---

## AI Image Classification

CropGuard integrates a pre-trained **MobileNetV2** image classification model using TensorFlow and Keras.

### Model Information

| Property | Description |
|---|---|
| Model architecture | MobileNetV2 |
| Model type | Pre-trained CNN image classifier |
| Framework | TensorFlow / Keras |
| Input dimensions | 224 × 224 pixels |
| Input channels | 3 (RGB) |
| Output classes | 38 |
| Model file | `models/cropguard_mobilenetv2.keras` |
| Inference | Local model inference |
| Training | No model training performed by CropGuard |

The model checkpoint is sourced from:

[Plant-Disease-Detector – Muhammad-Hassan12](https://github.com/Muhammad-Hassan12/Plant-Disease-Detector)

The model is used for inference rather than being trained as part of the CropGuard application.

### Image Prediction Workflow

1. The farmer captures or uploads an image.
2. The application validates the uploaded image.
3. The image is prepared for the model's expected input dimensions.
4. MobileNetV2 generates class predictions.
5. CropGuard checks photo quality, whether the eight views agree, and whether the class matches the chosen crop and a disease in its knowledge base.
6. The application records and displays the preliminary prediction.

### Disease Mapping

The model contains 38 output classes covering multiple plant categories.

CropGuard currently maps selected maize and tomato disease classes to its existing disease records.

Bacterial Wilt and Maize Streak Virus have no class in the image model, so a photo can never support them. They rely on symptoms only.

Only supported mappings are associated with the application's disease knowledge base. Predictions for unsupported classes are not automatically converted into confirmed CropGuard disease records.

### Prediction Confidence

The model's prediction score represents its output for a particular class.

It must not be interpreted as:

- Verified diagnostic accuracy.
- A probability that the crop definitely has the disease.
- Evidence of successful validation on Somali farms.

The model has not yet undergone comprehensive field validation using locally collected, expert-labelled maize and tomato images.

**AI predictions should therefore be treated as preliminary guidance requiring further inspection.**

---

## Symptom-Based Diagnosis

CropGuard maintains a separate rule-based inference engine.

The engine uses transparent IF-THEN production rules stored in the SQLite database.

### Current Knowledge Base

| Crop | Supported Diseases |
|---|---|
| Maize | Northern Leaf Blight |
| Maize | Gray Leaf Spot |
| Maize | Common Rust |
| Maize | Maize Streak Virus |
| Tomato | Early Blight |
| Tomato | Late Blight |
| Tomato | Bacterial Wilt |
| Tomato | Tomato Yellow Leaf Curl Virus |

The knowledge base includes disease descriptions, symptoms, rule conditions, treatments, prevention methods, and agricultural reference links.

### Inference Process

The inference engine:

1. Receives the selected crop and symptom identifiers.
2. Retrieves applicable active rules.
3. Evaluates required and supporting symptom conditions.
4. Calculates rule-based match scores.
5. Ranks possible disease candidates.
6. Returns explanations and recommendations.

The engine also supports cautious outcomes when evidence is insufficient or no suitable rule matches the selected symptoms.

**Rule-based match scores represent rule coverage, not disease probabilities or verified model accuracy.**

Administrators can maintain the knowledge base through the administration interface. Historical rules are deactivated rather than unnecessarily removed so previous diagnosis explanations can remain interpretable.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.12 |
| Web framework | Flask, Flask-WTF, Flask-Babel |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5.3 |
| Database | SQLite |
| Image classification | TensorFlow 2.22.0, Keras 3.16.0 (verified environment), MobileNetV2 |
| Image and number handling | Pillow, NumPy |
| Symptom inference | Rule-based IF-THEN engine written for CropGuard |
| Python tests and checks | pytest, Pylint, Flake8 |
| Camera and upload tests | Node.js built-in test runner (development only) |
| Version control and CI | Git, GitHub Actions |

---

## Project Structure

```text
CropGuard-AI-Crop-Disease-Detection/
│
├── .github/workflows/          Automated checks and tests
│
├── app/
│   ├── blueprints/
│   │   ├── admin/              Administrator pages and expert reviews
│   │   ├── auth/               Registration, login, language
│   │   └── farmer/             Diagnosis, history, disease guides
│   │
│   ├── database/
│   │   ├── data/               Reviewed-knowledge files (CSV)
│   │   ├── updates/            Guide to numbered knowledge updates
│   │   ├── schema.sql
│   │   ├── seed.py
│   │   ├── knowledge_files.py
│   │   └── knowledge_updates.py
│   │
│   ├── services/
│   │   ├── calibration.py
│   │   ├── decision_engine.py
│   │   ├── decision_service.py
│   │   ├── diagnosis_service.py
│   │   ├── field_export.py
│   │   ├── image_classifier.py
│   │   ├── image_quality.py
│   │   ├── inference_engine.py
│   │   ├── review_service.py
│   │   └── upload_service.py
│   │
│   ├── static/                 CSS, JavaScript, fonts, images, Bootstrap
│   ├── templates/
│   ├── commands.py             Command-line tools
│   ├── i18n.py                 Language selection
│   ├── translation_review.py   Owner approval of Somali text
│   └── translations_so.py
│
├── docs/testing/               Test strategy, roadmaps, known issues
├── evaluation/                 Field evaluation and release tools
├── models/
│   ├── cropguard_mobilenetv2.keras
│   └── MODEL_LICENSE_MIT.txt
│
├── tests/
├── translations/               Somali catalog and approval file
├── translations_reviewed/      Somali text approved by the owner
│
├── babel.cfg
├── config.py
├── run.py
├── requirements.txt            Application
├── requirements-ml.txt         Application and TensorFlow
├── requirements-dev.txt        Application and test tools
├── LICENSE
└── README.md
```

CropGuard creates an `instance/` folder when it runs. It holds the local database and private uploads. Git ignores it, and it must never be committed.

The default database location is:

```text
instance/maize_tomato.sqlite3
```

Private uploaded images are stored under:

```text
instance/uploads/
```

---

## Requirements

- Windows 10/11 or a compatible operating system.
- Python 3.12.
- pip.
- Internet access for dependency installation.
- Approximately 24 MB for the MobileNetV2 model checkpoint.
- Sufficient memory and disk space for TensorFlow and image processing.

### Python Environment

The TensorFlow image-classification functionality requires TensorFlow.

The verified development environment used:

| Component | Version |
|---|---|
| Python | 3.12.8 |
| TensorFlow | 2.22.0 |
| Keras | 3.16.0 |

TensorFlow is pinned in `requirements-ml.txt`. Without it, symptom-based results still work, but photos are not analyzed.

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/iamkemal/CropGuard-AI-Crop-Disease-Detection.git

cd CropGuard-AI-Crop-Disease-Detection
```

### 2. Create a Virtual Environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Install Project Dependencies

```bash
python -m pip install --upgrade pip

python -m pip install -r requirements.txt
```

### 4. Install TensorFlow

Install the verified TensorFlow version:

```bash
python -m pip install -r requirements-ml.txt
```

Keras is installed as a TensorFlow dependency. The verified environment used Keras 3.16.0.

### 5. Configure the Application

Generate a secret key for the current terminal session. Never commit it.

Windows PowerShell:

```powershell
$env:SECRET_KEY = (& python -c "import secrets; print(secrets.token_hex(32))")
```

Linux or macOS:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

Without a key, development mode uses a random one, and everyone is logged out when the server restarts.

### 6. Initialize the Database

```bash
flask --app run init-db
```

### 7. Create an Administrator Account

```bash
flask --app run create-admin
```

Follow the interactive prompts to create the first administrator.

### 8. Start CropGuard for Development

```bash
python run.py
```

Open the local application in your browser:

```text
http://127.0.0.1:5000
```

Register a farmer account to access the farmer workflow.

**Note:** `python run.py` starts the Flask development server. Use it only on your own computer, never on the public internet. For a server, see the production points under [Configuration](#configuration). CropGuard is not ready for public deployment yet.

---

## Configuration

CropGuard uses environment variables for application configuration.

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Session and CSRF signing key | Random development key |
| `APP_ENV` | Application environment | `development` |
| `DATABASE_PATH` | SQLite database location | `instance/maize_tomato.sqlite3` |
| `UPLOAD_FOLDER` | Private image storage | `instance/uploads` |
| `HYBRID_DECISION_ENABLED` | `0` hides and stops the combined decision | `1` |
| `CALIBRATION_PATH` | Released photo limits; ignored unless every gate passed | `models/calibration.json` (not supplied) |

For production deployment:

- Set `APP_ENV=production`.
- Configure a persistent, securely generated `SECRET_KEY`.
- Use HTTPS.
- Run Flask through a production WSGI server.
- Secure and back up the database and private upload directory.
- Configure appropriate file and application permissions.

---

## Database

CropGuard uses SQLite with relational constraints and foreign keys.

The database includes the following main tables:

| Table | Purpose |
|---|---|
| `users` | Farmer and administrator accounts |
| `crops` | Supported crop records |
| `diseases` | Disease information |
| `symptoms` | Crop symptoms |
| `disease_symptoms` | Disease and symptom relationships |
| `rules` | Inference rules |
| `rule_conditions` | Conditions associated with rules |
| `treatments` | Treatment recommendations |
| `diagnoses` | Farmer diagnosis records |
| `diagnosis_symptoms` | Symptoms selected during assessments |
| `diagnosis_candidates` | Ranked rule-based disease candidates |
| `sources` | Agricultural reference sources |
| `disease_sources` | Disease reference relationships |
| `diagnosis_image_predictions` | AI image prediction records |
| `diagnosis_decisions` | Combined outcome, reasons and policy version |
| `diagnosis_image_scores` | Five highest model scores |
| `diagnosis_image_quality` | Photo size, brightness, contrast, sharpness and view agreement |
| `diagnosis_consents` | Farmer permission to use a case for testing |
| `diagnosis_reviews` | Independent expert labels |
| `diagnosis_field_details` | Farm code and phone model of a reviewed case |
| `knowledge_updates` | Numbered knowledge updates already applied |

The database preserves diagnosis information and associated image evidence for authorized review.

---

## Security and Privacy

CropGuard includes several security measures:

- Password hashing for user credentials.
- Role-based access control.
- CSRF protection for applicable forms.
- Parameterized database queries.
- Secure session-cookie configuration.
- Image format and content validation.
- File size and image dimension limits.
- Generated filenames to avoid trusting user-supplied filenames.
- Private image storage outside the public static directory.
- Owner and administrator access controls for stored images.

Image uploads are subject to a 5 MiB request limit and a 20-megapixel image limit.

**Known gaps:** login attempts are not limited (KI-02), and a copied session cookie can keep working after logout (KI-04). Both must be fixed before CropGuard is used on the internet. No independent security review has been done. See [Project status](#project-status-and-known-issues).

---

## Testing

Automated tests cover the database, the rule engine, the decision table, login and roles, farmer and administrator workflows, uploads, the image model, translations, exports and the evaluation tools.

**These tests check that the software behaves as designed. They do not show that a diagnosis is correct.**

Install the test tools and TensorFlow:

```bash
python -m pip install -r requirements-dev.txt -r requirements-ml.txt
```

Run all Python tests:

```bash
python -m pytest -q
```

Run the camera and upload tests, which need Node.js:

```bash
node --test tests/test_camera_upload.cjs
```

Run the code checks:

```bash
python -m pylint run.py config.py app evaluation tests
python -m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
```

The tests use temporary databases and upload folders, so they do not touch your own data. Without TensorFlow, the tests that need the real model are skipped.

### Latest Verified Results

Recorded on 29 December 2026 by the project owner, for commit `e8551f1`:

| Check | Result |
|---|---|
| Full Python suite on Windows | 186 passed, 438 subtests passed in 310.49 s |
| Image classifier test file on Windows | 11 passed in 112.79 s |
| Earlier Keras input warning | No longer appears |
| GitHub Actions for pull request #5 | All checks passed |

### GitHub Actions

Two workflows use Python 3.12. They run on pushes and pull requests to `main`, and can be started by hand.

| Workflow | What it runs |
|---|---|
| Python tests | Flake8, pytest and the camera tests on Linux; pytest on Windows |
| Pylint | Pylint on every tracked Python file |

### Test Documentation

- [Testing strategy](docs/testing/README.md): shared tests, order of work and release rules
- [Tomato roadmap](docs/testing/tomato-test-roadmap.md) and [maize roadmap](docs/testing/maize-test-roadmap.md): tests for each disease
- [Known issues](docs/testing/known-issues.md): failed tests that are still open

The 163 documented test cases in these files also cover manual, expert and field work. They are separate from the 186 automated tests.

---

## Evaluation and Field Evidence

CropGuard includes tools to measure its results on real farms. **This evaluation has not been done**, because no expert-confirmed local cases have been collected. No local accuracy figure exists.

The planned process is:

1. **Consent:** farmers may allow a case to be used, and can withdraw later.
2. **Independent review:** two experts label each case without seeing the CropGuard result.
3. **Separate farms:** photos from one farm stay in one part of the data, so the test stays fair.
4. **Calibration:** photo limits are fitted only when there is enough evidence.
5. **Release gates:** a change is activated only when every gate passes on data that was kept sealed.

The full steps are in [evaluation/README.md](evaluation/README.md).

### Maintenance Commands

| Task | Command or page |
|---|---|
| Label permitted photos | Admin > Expert reviews |
| Export settled cases without names | `flask --app run export-field-data FOLDER` |
| Check which reviewed diseases are ready | `flask --app run prepare-knowledge-update` |
| Apply the owner's decisions in `translations/somali-owner-approval.csv` | `flask --app run apply-somali-review` |

Somali safety and permission lines stay in English, and the consent question stays hidden, until the owner approves them.

---

## Project Status and Known Issues

CropGuard is in development and evaluation. **It is not ready for an unsupervised farmer pilot or for public deployment.**

| Issue | Current problem | Severity |
|---|---|---|
| KI-01 | A blank photo can show a misleading "Healthy" label and score in the separate AI section | High |
| KI-02 | Login attempts have no limit | High |
| KI-04 | A copied session cookie can keep working after logout | High |
| KI-03 | Some administrator messages are still in English on Somali pages | Low |

All four are open. Causes and recommended fixes are in [known issues](docs/testing/known-issues.md). The conditions for a pilot and for public use are in the [testing strategy](docs/testing/README.md#release-milestones).

Before any pilot, the project also needs:

- Representative local photos labelled by independent experts.
- An agronomist's review of the disease guides, rules and treatment guidance.
- Tests on real phones and on a secure server.

A passing test suite does not prove that a diagnosis is correct.

---

## Limitations and Future Improvements

CropGuard is an evolving project. The current implementation has several areas that require further development and validation.

### Current Limitations

- The MobileNetV2 model has not been comprehensively validated on Somali agricultural field images.
- Agricultural expert confirmation is still needed for real-world disease predictions.
- The image classifier supports 38 output classes, but not all classes are mapped to CropGuard's existing disease knowledge base.
- The rule-based knowledge base currently covers a limited set of maize and tomato diseases.
- Model prediction scores are not equivalent to verified diagnostic accuracy.
- Local agricultural conditions may affect the appearance and interpretation of crop symptoms.

### Planned Improvements

- Collect representative maize and tomato images from local farms.
- Obtain expert-labelled images for evaluation.
- Evaluate model performance on independent field datasets.
- Improve disease-class mapping and knowledge-base coverage.
- Review agricultural recommendations with qualified local experts.
- Improve model evaluation, reliability, and deployment readiness.
- Expand supported crops and diseases as validated information becomes available.

The priority is to improve real-world reliability rather than publish unsupported accuracy claims.

---

## License

| Part | License |
|---|---|
| Original CropGuard source code | MIT License, in [LICENSE](LICENSE) |
| Pre-trained MobileNetV2 model | Its own MIT license and attribution, in [models/MODEL_LICENSE_MIT.txt](models/MODEL_LICENSE_MIT.txt) |
| Bootstrap | MIT License, in [app/static/vendor/bootstrap/LICENSE](app/static/vendor/bootstrap/LICENSE) |
| Open Sans font | SIL Open Font License, in [app/static/fonts/OFL.txt](app/static/fonts/OFL.txt) |
| Installed Python packages | Their own licenses |

The CropGuard license covers only the original CropGuard source code. It does not replace or change the terms of the model or of any other third-party material.

---

## Project Information

**Project:** CropGuard – AI-Powered Maize and Tomato Disease Guidance

**Repository:** [CropGuard on GitHub](https://github.com/iamkemal/CropGuard-AI-Crop-Disease-Detection)

**License:** [MIT](LICENSE) for the original source code

**Primary Location of Intended Use:** Bosaso, Puntland, Somalia

**Development Focus:** AI-assisted agricultural decision support, crop disease guidance, and accessible digital tools for farmers.

CropGuard aims to make agricultural disease guidance more accessible by combining explainable symptom-based reasoning with AI-assisted image classification.