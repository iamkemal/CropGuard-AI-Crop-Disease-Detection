# CropGuard – AI-Powered Maize and Tomato Disease Guidance

**CropGuard** is a Flask-based web application designed to help farmers identify potential maize and tomato diseases through symptom-based diagnosis and AI-assisted image analysis.

The system combines a transparent, database-driven rule engine with a pre-trained TensorFlow MobileNetV2 image classifier. It provides disease guidance, possible explanations, and recommendations while keeping both diagnostic approaches separate.

> **Important:** CropGuard is a decision-support tool, not a replacement for professional agricultural diagnosis. AI image predictions are preliminary and have not yet been validated using a representative dataset of Somali field images and expert-confirmed diagnoses.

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
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [License](#license)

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

These approaches operate independently. CropGuard then compares them and states one of seven outcomes, including open disagreement. It never averages the two scores, and an image prediction never overrides the symptom-based diagnosis.

## Key Features

### Farmer Features

- Farmer registration and secure authentication.
- Crop-specific workflows for maize and tomato.
- Interactive symptom selection and assessment.
- Ranked disease possibilities with explainable rule evidence.
- AI-assisted image prediction using MobileNetV2.
- Camera capture and image upload options.
- Diagnosis history and result review.
- Disease descriptions and agricultural recommendations.
- Image preview before submission.

### Administrator Features

- Role-protected administration dashboard.
- User and farmer account management.
- Crop, disease, and symptom management.
- Rule and knowledge-base management.
- Treatment and prevention recommendation management.
- Diagnosis record review.
- Access to stored diagnosis images and AI prediction records.
- Administrative reports and record management.

### Application Features

- Flask application factory architecture.
- SQLite database with relational constraints.
- Private image storage.
- Responsive interface.
- CSRF protection and secure session handling.
- Automated tests for application workflows and core functionality.

---

## How CropGuard Works

CropGuard uses two separate processes to provide diagnostic assistance.

### 1. Symptom-Based Diagnosis

<details>
</details>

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

The application records the image prediction separately from the symptom-based diagnosis.

### Diagnostic Architecture

```text
                  CROPGuard APPLICATION
                           |
                Farmer selects a crop
                           |
                 Maize or Tomato
                           |
              +------------+------------+
              |                         |
        Select Symptoms            Upload Image
              |                         |
              v                         v
       Rule-Based Engine          TensorFlow Model
              |                    MobileNetV2
              v                         |
       Evaluate Rules                   v
              |                  Image Prediction
              v                         |
       Ranked Diseases                   |
              |                         |
              v                         v
       Symptom Diagnosis       Separate AI Prediction
              |                         |
              +------------+------------+
                           |
                    Result Interface
                           |
               Guidance and Explanations
```

### Combined Decision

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

**Important distinction:** The rule-based engine and image classifier are independent. Agreement between them is not a confirmed diagnosis.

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
5. CropGuard evaluates whether the predicted class is supported by its disease knowledge base.
6. The application records and displays the preliminary prediction.

### Disease Mapping

The model contains 38 output classes covering multiple plant categories.

CropGuard currently maps selected maize and tomato disease classes to its existing disease records.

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
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript, Bootstrap |
| Database | SQLite |
| AI / Machine Learning | TensorFlow, Keras |
| Image Classification | MobileNetV2 |
| Inference | Rule-Based IF-THEN Engine |
| Authentication | Flask sessions, password hashing |
| Security | CSRF protection, parameterized SQL queries |
| Testing | Python unittest |
| Version Control | Git, GitHub |

---

## Project Structure

```text
CropGuard-AI-Crop-Disease-Detection/
│
├── app/
│   ├── __init__.py
│   │
│   ├── blueprints/
│   │   ├── admin/
│   │   ├── auth/
│   │   └── farmer/
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── schema.sql
│   │   └── seed.py
│   │
│   ├── services/
│   │   ├── inference_engine.py
│   │   ├── image_classifier.py
│   │   └── upload_service.py
│   │
│   ├── static/
│   │   ├── css/
│   │   ├── images/
│   │   └── js/
│   │
│   └── templates/
│       ├── admin/
│       ├── auth/
│       ├── farmer/
│       └── shared templates
│
├── instance/
│   └── Generated database and private uploads
│
├── models/
│   ├── cropguard_mobilenetv2.keras
│   └── MODEL_LICENSE_MIT.txt
│
├── tests/
│
├── config.py
├── requirements.txt
├── requirements-dev.txt
├── run.py
└── README.md
```

The `instance/` directory contains application-generated data and is excluded from version control.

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

```bash
py -3.12 -m venv .venv
```

Activate it in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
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

Generate a secret key for the current PowerShell session:

```powershell
$env:SECRET_KEY = (& python -c "import secrets; print(secrets.token_hex(32))")
```

### 6. Initialize the Database

```bash
flask --app run init-db
```

### 7. Create an Administrator Account

```bash
flask --app run create-admin
```

Follow the interactive prompts to create the first administrator.

### 8. Start CropGuard

```bash
python run.py
```

Open the local application in your browser:

```text
http://127.0.0.1:5000
```

Register a farmer account to access the farmer workflow.

**Note:** The Flask development server is intended for local development and should not be exposed directly to the public internet.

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

---

## Testing

CropGuard includes automated tests covering important application components.

The test suite includes:

- Database functionality.
- Rule-based inference.
- Authentication and authorization.
- Farmer diagnosis workflows.
- Image upload validation.
- AI image prediction integration.
- Administrator functionality.
- Diagnosis and image review.

Run the full test suite from the project root:

```bash
python -m unittest discover -s tests -v
```

The tests use temporary databases and upload directories to avoid overwriting the default application data.

### Development Checks

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run Pylint:

```bash
python -m pylint app tests config.py run.py
```

Run Flake8:

```bash
python -m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
```

Run pytest:

```bash
python -m pytest -q
```

### GitHub Actions

The project includes GitHub Actions workflows for automated code checks and testing.

The workflows use Python 3.12 and run on pushes and pull requests targeting `main`. They can also be triggered manually from the GitHub Actions interface.

---

## Field Evidence and Maintenance

| Task | Command or page |
|---|---|
| Label permitted photos, without seeing the CropGuard result | Admin > Expert reviews |
| Export settled cases without names | `flask --app run export-field-data FOLDER` |
| Measure, calibrate and test a release | See `evaluation/README.md` |
| Check which reviewed diseases are ready | `flask --app run prepare-knowledge-update` |
| Apply the owner's decisions in `translations/somali-owner-approval.csv`. Safety and permission lines stay in English, and the consent question stays hidden, until approved | `flask --app run apply-somali-review` |
| Test status for each crop | [Testing roadmap](docs/testing/README.md) |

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

The MobileNetV2 model checkpoint includes a separate MIT license file:

```text
models/MODEL_LICENSE_MIT.txt
```

Refer to the license and original model repository for the applicable model licensing terms.

Other project components should be used in accordance with their respective licenses and third-party dependencies.

---

## Project Information

**Project:** CropGuard – AI-Powered Maize and Tomato Disease Guidance

**Repository:** [CropGuard on GitHub](https://github.com/iamkemal/CropGuard-AI-Crop-Disease-Detection)

**Primary Location of Intended Use:** Bosaso, Puntland, Somalia

**Development Focus:** AI-assisted agricultural decision support, crop disease guidance, and accessible digital tools for farmers.

CropGuard aims to make agricultural disease guidance more accessible by combining explainable symptom-based reasoning with AI-assisted image classification.