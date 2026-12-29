# CropGuard evaluation

These tools measure CropGuard on expert-confirmed field cases. **No accuracy figure exists yet**, because no such cases have been collected.

## Collecting cases

1. A farmer ticks the permission box while adding a photo. It is optional and can be withdrawn.
2. Two reviewers label the photo in Admin > Expert reviews. They do not see the CropGuard result. A third review or a laboratory test settles a difference.
3. Reviewers enter one farm code per farm, never a name.

Collect non-plant photos and other crops too. They are needed to test whether CropGuard refuses them.

## Running

Run every command from the project folder with TensorFlow installed.

```powershell
flask --app run export-field-data C:\CropGuardField
python -m evaluation.split C:\CropGuardField
python -m evaluation.evaluate C:\CropGuardField --split validation
python -m evaluation.calibrate C:\CropGuardField
python -m evaluation.release C:\CropGuardField
python -m evaluation.fusion C:\CropGuardField --open-test "phase 5 decision"
```

Add `--database instance\maize_tomato.sqlite3` to use your own rules. It is opened read-only.

When you export again later, use a new folder. After the export, copy `splits.csv` and `test_log.csv` from the old folder into it, then run `evaluation.split`. This keeps the test split sealed. If a farmer withdraws permission, the case is missing from the next export; delete older export folders that still contain it.

## Rules built into the tools

| Rule | Reason |
| --- | --- |
| Photos from one farm, farmer or near-identical picture stay in one split | Prevents leakage |
| Existing assignments never change | Keeps the test split sealed |
| Every opening of the test split is logged | Repeated looks make the result less trustworthy |
| No interval with fewer than 10 independent groups | Many photos from one farm are not strong evidence |
| Calibration needs 200 plant cases, 20 per label, 100 non-plants and 20 groups in the validation split | Proposed minimum |
| Release needs 30 test cases per disease and 100 non-plants, and every gate must pass | Proposed minimum |
| Fusion needs 100 paired cases per disease and a gain above zero | Otherwise the decision table stays |

The minimums and gates are proposals. Agree them with an agronomist **before** the first test. They are constants at the top of `calibrate.py`, `release.py` and `fusion.py`.

The model file, the decision policy and the calibration belong together. If one changes, the calibration is ignored and must be made again.
