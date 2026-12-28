# Knowledge updates

Each `NNNN.json` file here is one numbered, insert-only update. It runs once per database at start-up.

Create one with `flask --app run prepare-knowledge-update`. Never edit, rename or delete a released file: databases that already ran it will not run it again.
