# Known issues

Four tests have failed and are still open. This update did not try to fix them, because they were not part of its scope. KI-04 was found while this update was tested.

| Issue | Problem | Failed test | Severity | Status | Fix before |
| --- | --- | --- | --- | --- | --- |
| KI-01 | A blank photo shows "Healthy" and a high score in the AI section | TOM-PHO-06 | High | Open | Any pilot with farmers |
| KI-02 | Login attempts have no limit | SHR-SEC-04 | High | Open | Any use on the internet |
| KI-04 | A copied login cookie still works after logout | SHR-SEC-08 | High | Open | Any use on the internet |
| KI-03 | Administrator editing messages are still English | SHR-LAN-07 | Low | Open | Somali-speaking administrators start work |

Severity: **High** could harm a farmer or expose an account. **Medium** misleads or blocks a task without that risk. **Low** is an inconvenience with a workaround.

## KI-01: Blank photo shown as healthy

- **Seen:** a plain white image gave the correct main result, Photo not usable. The separate AI section still showed "Healthy", "Unsupported crop" and 93.5%. The owner saw this on Windows, and it was repeated on Linux.
- **Why it matters:** a farmer could read "Healthy, 93.5%" as good news about a plant. The image contained no plant.
- **Cause:** the model must always choose one of its 38 classes. The section shows that choice even when the photo was refused.
- **Recommended action:** when the decision is Photo not usable, replace the class name and score with "The photo could not be used". Keep the raw result on the administrator page. This changes the display only, not diagnosis or scoring.
- **Closed when:** black, white and very small images show no plant name, "Healthy" or score to the farmer, in both languages, and a test proves it.

## KI-02: No limit on login attempts

- **Seen:** 200 wrong passwords in a row were all allowed, and the right password then worked.
- **Why it matters:** someone could guess the password of a farmer or administrator. The risk is small while CropGuard runs only on the owner's computer, and high on a public server.
- **Recommended action:** slow down or block repeated failures for each account and each network address, for example after five in 15 minutes. Keep the message the same for unknown accounts, and record blocked attempts.
- **Closed when:** tests show that repeated failures are blocked, that access returns after the waiting time, and that other users are not locked out.

## KI-03: English administrator messages

- **Seen:** about 50 messages for editing crops, diseases, symptoms, rules, advice and accounts appear in English on Somali pages. Some page names and filters do too.
- **Why it matters:** farmers never see them. An administrator who reads only Somali could misunderstand why a change was refused.
- **Workaround:** use the English interface for editing.
- **Recommended action:** translate them in a later update, with the same coverage test that farmer messages already have.
- **Closed when:** no administrator message is left in English on a Somali page.

## KI-04: Copied login cookie works after logout

- **Seen:** a session cookie copied before logout still opened the farmer dashboard after logout, on Linux on 28 December 2026.
- **Why it matters:** someone who copied the cookie, for example on a shared computer, could stay logged in for up to 12 hours. Normal logout works: the browser itself loses the cookie. Deactivating the account does end the access.
- **Cause:** the login is stored only in the signed cookie. The server keeps no list of ended logins.
- **Recommended action:** store a session number for each account, put it in the cookie and change it at logout and at a password change. Refuse cookies with an old number.
- **Closed when:** a test shows that a copied cookie is refused after logout and after a password change.

## Known limits that are not faults

- **Bacterial Wilt and Maize Streak Virus have no image model class.** A photo can never support them.
- **56 more diseases** wait for expert review and are not shown to farmers.
- **A strongly blurred leaf can be reported as not covered** instead of not usable (SHR-AI-04). No covered disease was named in the test.
- **The tables have no column sorting.** They never had it.
- **The stored rule names and database texts that administrators write** appear in the language in which they were written.

## Rule for this file

An issue becomes Fixed only when its test has been run again and passed. `test_every_failed_test_is_an_open_known_issue` fails if a failed test is missing here.
