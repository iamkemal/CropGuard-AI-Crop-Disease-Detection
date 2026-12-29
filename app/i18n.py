
"""Configure language selection and translations for CropGuard."""

import re
from pathlib import Path

from flask import g, session
from flask_babel import Babel, get_translations, gettext

from app.translation_review import REVIEWED_CATALOG
from app.translations_so import SOMALI_TRANSLATIONS


SUPPORTED_LANGUAGES = {"en", "so"}

babel = Babel()

CONSENT_TEXT = (
    "You may use this photo and my symptom answers, without my name, to test and "
    "improve CropGuard. I can withdraw this permission later."
)


def select_locale() -> str:
    """Select the saved language for the logged-in user."""
    user = g.get("user")

    if user is not None:
        language = user["preferred_language"]
    else:
        language = session.get("preferred_language", "en")

    return language if language in SUPPORTED_LANGUAGES else "en"


def translate_database_text(message: str | None) -> str:
    """Translate database content without applying percent formatting."""
    if message is None:
        return ""

    text = str(message)

    if select_locale() != "so":
        return text

    translation = SOMALI_TRANSLATIONS.get(text)

    if translation is not None:
        return translation

    return get_translations().gettext(text)


def translate_embedded_terms(text: str) -> str:
    """Translate known database terms embedded in dynamic explanations."""
    if select_locale() != "so":
        return text

    for english, somali in sorted(
        SOMALI_TRANSLATIONS.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        text = text.replace(english, somali)

    return text


CANDIDATE_TEMPLATE = (
    "Matched symptoms: %(labels)s. This disease explains %(explained)s of "
    "%(selected)s selected symptoms. Weighted rule match: %(score)s%%."
)
EARLIER_CANDIDATE_TEMPLATE = (
    "Matched symptoms: %(labels)s. Weighted rule coverage: %(score)s%%."
)
UNKNOWN_SYMPTOMS_TEMPLATE = (
    "Symptoms are unknown or do not belong to %(crop)s: %(symptoms)s"
)
UNEXPLAINED_TEMPLATE = (
    "No matching disease explains at least half of the selected symptoms. Keep "
    "only the symptoms you can clearly see on this plant, then try again."
)


def _translate_generated(text: str) -> str | None:
    """Translate newer generated sentences once their Somali text is approved.

    Until then gettext returns the English template, and the whole sentence stays
    in English instead of mixing two languages.
    """
    if text == UNEXPLAINED_TEMPLATE:
        return gettext(UNEXPLAINED_TEMPLATE)

    # Diagnoses saved before Phase 0 used a shorter sentence.
    earlier = re.fullmatch(
        r"Matched symptoms: (.+)\. Weighted rule coverage: (\d+)%\.", text
    )
    if earlier is not None:
        labels, score = earlier.groups()
        return gettext(
            EARLIER_CANDIDATE_TEMPLATE,
            labels=translate_embedded_terms(labels),
            score=score,
        )

    candidate = re.fullmatch(
        r"Matched symptoms: (.+)\. This disease explains (\d+) of (\d+) selected "
        r"symptoms\. Weighted rule match: (\d+)%\.",
        text,
    )
    if candidate is None:
        return None
    labels, explained, selected, score = candidate.groups()
    if get_translations().gettext(CANDIDATE_TEMPLATE) == CANDIDATE_TEMPLATE:
        return text
    return gettext(
        CANDIDATE_TEMPLATE,
        labels=translate_embedded_terms(labels),
        explained=explained,
        selected=selected,
        score=score,
    )


def translate_explanation(  # pylint: disable=too-many-locals,too-many-return-statements
    message: str | None,
) -> str:
    """Translate dynamically generated diagnosis explanations safely."""
    if message is None:
        return ""

    text = str(message)

    if select_locale() != "so":
        return text

    simple_translations = {
        (
            "No symptoms were selected, so there is not enough evidence "
            "to evaluate the disease rules."
        ): (
            "Wax calaamado ah lama dooran, sidaas darteed ma jiraan "
            "caddeymo ku filan oo lagu qiimeeyo xeerarka cudurrada."
        ),

        (
            "No stored IF-THEN rule matched the selected symptoms. The symptoms "
            "may have another cause or need assessment by a local agricultural adviser."
        ): (
            "Ma jiro xeer IF-THEN ah oo kaydsan oo la jaanqaaday calaamadaha "
            "la doortay. Calaamaduhu waxay yeelan karaan sabab kale, ama "
            "waxay u baahan karaan qiimayn uu sameeyo la-taliye beeraha deegaanka ah."
        ),
    }

    if text in simple_translations:
        return simple_translations[text]

    generated = _translate_generated(text)

    if generated is not None:
        return generated

    # Several diseases have similarly strong evidence.
    prefix = (
        "Several diseases have similarly strong matching rule evidence: "
    )
    marker = (
        ". These are possible causes, not confirmed diagnoses; "
        "seek local agricultural advice if the problem persists."
    )

    if text.startswith(prefix) and marker in text:
        names = text[len(prefix):text.index(marker)]

        return (
            "Dhowr cudur ayaa leh caddeymo xeerar oo isku dhow oo xooggan: "
            f"{translate_embedded_terms(names)}. "
            "Kuwani waa sababo suuragal ah, mana aha baaritaanno la xaqiijiyey; "
            "la tasho la-taliye beeraha deegaanka ah haddii dhibaatadu sii socoto."
        )

    # One disease has the strongest evidence, but other diseases also matched.
    suffix = (
        " has the strongest matching rule evidence, but other diseases also matched. "
        "Treat the results as possibilities, not as a confirmed diagnosis."
    )

    if text.endswith(suffix):
        name = text[:-len(suffix)]

        return (
            f"{translate_database_text(name)} ayaa leh caddeynta xeerarka "
            "ugu xooggan, balse cudurro kale ayaa iyaguna la jaanqaaday. "
            "Natiijooyinkani waa suuragalnimo, mana aha baaritaan la xaqiijiyey."
        )

    # One leading disease candidate with a weighted rule-match score.
    matched_score = re.fullmatch(
        r"The stored rule evidence most strongly supports (.+?) "
        r"\(weighted rule-match score (\d+)%\)\. "
        r"This is a possible diagnosis, not confirmation\.",
        text,
    )

    if matched_score:
        name, score = matched_score.groups()

        return (
            "Caddeynta xeerarka kaydsan waxay sida ugu badan u "
            f"taageeraysaa {translate_database_text(name)} "
            f"(dhibcaha isku-aadka xeerarka miisaaman: {score}%). "
            "Tani waa cudur suuragal ah, mana aha xaqiijin."
        )

    # No rule met all conditions, but some evidence overlapped.
    base = (
        "Some selected symptoms overlap with stored rules, but no rule met all "
        "required conditions and evidence thresholds."
    )

    if text.startswith(base):
        remaining = text[len(base):]

        result = (
            "Qaar ka mid ah calaamadaha aad dooratay waxay la jaanqaadeen "
            "xeerarka kaydsan, balse ma jiro xeer buuxiyey dhammaan "
            "shuruudaha iyo heerarka caddeynta loo baahan yahay."
        )

        closest = re.search(
            r"The closest rule was (.+?) \((\d+)% weighted match\)\.",
            remaining,
        )

        if closest:
            rule_name, score = closest.groups()

            result += (
                f" Xeerka ugu dhow wuxuu ahaa "
                f"{translate_database_text(rule_name)} "
                f"(isku-aadka xeerarka miisaaman: {score}%)."
            )

        missing = re.search(
            r"It still requires: (.+?)\.",
            remaining,
        )

        if missing:
            labels = translate_embedded_terms(missing.group(1))
            result += f" Weli wuxuu u baahan yahay: {labels}."

        minimum = re.search(
            r"It needs at least (\d+) matched symptoms\.",
            remaining,
        )

        if minimum:
            count = minimum.group(1)
            result += (
                f" Wuxuu u baahan yahay ugu yaraan "
                f"{count} calaamadood oo iswaafaqay."
            )

        return result

    return translate_embedded_terms(text)


def translate_message(message: str) -> str:
    """Translate a one-time notice. English pages show it unchanged."""
    text = str(message)
    if select_locale() != "so":
        return text
    unknown = re.fullmatch(
        r"Symptoms are unknown or do not belong to ([\w-]+): (.+)", text
    )
    if unknown is not None:
        return gettext(
            UNKNOWN_SYMPTOMS_TEMPLATE,
            crop=translate_database_text(unknown.group(1)),
            symptoms=unknown.group(2),
        )
    return translate_database_text(text)


def consent_text() -> str | None:
    """Return the consent question, or None if the farmer could not read it.

    Permission is only meaningful in the farmer's own language, so Somali users
    are not asked until the owner approves the Somali text. It is therefore the
    only farmer text left out of the main Somali catalog.
    """
    text = gettext(CONSENT_TEXT)
    if select_locale() != "en" and text == CONSENT_TEXT:
        return None
    return text


def init_babel(app) -> None:
    """Initialize Flask-Babel for the application."""
    # Decisions made with "apply-somali-review" live in their own folder and win.
    project_root = Path(app.root_path).parent
    app.config.setdefault(
        "BABEL_TRANSLATION_DIRECTORIES",
        f"{project_root / 'translations'};{project_root / REVIEWED_CATALOG}",
    )

    babel.init_app(
        app,
        default_locale="en",
        locale_selector=select_locale,
    )

    @app.context_processor
    def inject_language():
        """Expose language and translation helpers to Jinja."""
        return {
            "current_language": select_locale(),
            "translate_database_text": translate_database_text,
            "translate_explanation": translate_explanation,
            "translate_message": translate_message,
            "consent_text": consent_text,
        }
