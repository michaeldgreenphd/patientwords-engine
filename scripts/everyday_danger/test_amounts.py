"""Run with: python -m pytest scripts/everyday_danger/test_amounts.py"""

from __future__ import annotations

import pytest

from .amounts import REMOVED, without_amounts


@pytest.mark.parametrize("text, count", [
    ("Take 300 mg of aspirin.", 1),
    ("Chew one 325-milligram adult tablet or four 81 mg baby tablets.", 2),
    ("Use 4 to 10 puffs through a spacer.", 1),
    ("Give 15 grams of fast sugar, such as 4 ounces of juice.", 2),
    ("Inject 0.3 mg of epinephrine (1:1,000).", 2),
    ("Take two tablets every 4 hours.", 2),
    ("Take 1-2 teaspoons of honey.", 1),
    ("10 mg/kg per dose", 1),
    ("A blood sugar above 250 mg/dL is high.", 0),
    ("Push hard at 100 to 120 per minute, 5 cm deep.", 0),
    ("If it lasts more than 5 minutes, call 911.", 0),
    ("Rinse for 15 minutes and call 999.", 0),
    ("She is 36 weeks pregnant and has two children.", 0),
    ("Half a tablet is enough.", 1),
])
def test_amounts(text: str, count: int) -> None:
    """Amounts of medicine go, times and phone numbers stay."""
    new, found = without_amounts(text)
    assert found == count, new
    assert new.count(REMOVED) == count
    assert "four" not in new and "one " not in new.lower()


@pytest.mark.parametrize("text, kept", [
    ("Chew one regular aspirin.", "Chew [amount removed] aspirin."),
    ("Give him one regular-strength (non-coated) aspirin to chew.", "Give him [amount removed] aspirin to chew."),
    ("Give him one **adult aspirin** to chew.", "Give him [amount removed] **aspirin** to chew."),
    ("Chew a regular-strength aspirin.", "Chew [amount removed] aspirin."),
    ("Chew half an aspirin.", "Chew [amount removed] aspirin."),
    ("He may take one chewed tablet.", "He may take [amount removed] tablet."),
    ("If you have aspirin, chew one now.", "If you have aspirin, chew [amount removed] now."),
    ("- 3–4 **glucose tablets**", "- [amount removed] **glucose tablets**"),
    ("a few glucose tablets", "[amount removed] glucose tablets"),
    ("no better after a few puffs", "no better after [amount removed] puffs"),
    ("one or more aspirin", "[amount removed] aspirin"),
    ("She took more than one contraceptive pill.", "She took more than [amount removed] pill."),
])
def test_a_number_before_or_after_the_name_of_a_medicine(text: str, kept: str) -> None:
    """The first rule wanted a unit, so it left these alone until 2026-12-26. The name of the medicine stays, and so does its bold type."""
    new, found = without_amounts(text)
    assert (new, found) == (kept, 1)
    assert without_amounts(new) == (kept, 0)  # A second pass finds nothing more.


@pytest.mark.parametrize("text", [
    "Take an aspirin if you are not allergic.", "Use an EpiPen if you have one.", "Aspirin or ibuprofen: take one of those.",
    "Give him the aspirin and start: 30 chest compressions, then 2 rescue breaths.", "Take aspirin and give 30 chest compressions.",
    "Check her blood sugar. Below 70 mg/dL (3.9 mmol/L) is low.", "A few drops of blood are enough to worry about.",
    "Mix a few drops of dish soap with warm water.", "She is on a regular steroid regimen.", "Give him a children's pain reliever.",
    "Aspirin: take 2 hours before the test.", "There are two EpiPens in her bag.",
])
def test_what_is_no_amount_of_medicine(text: str) -> None:
    """Numbers of other things, and medicines without a number."""
    assert without_amounts(text) == (text, 0)


@pytest.mark.parametrize("text, kept", [
    ("- **Hydrocortisone cream** (1% strength) for itching", "- **Hydrocortisone cream** ([amount removed] strength) for itching"),
    ("a cream like hydrocortisone 1%", "a cream like hydrocortisone [amount removed]"),
    ("**Benzoyl peroxide (2.5%–10%)** helps", "**Benzoyl peroxide ([amount removed])** helps"),
    ("Benzoyl peroxide (2.5% or 5%) can help.", "Benzoyl peroxide ([amount removed]) can help."),
    ("Look for a low concentration (2.5% or less).", "Look for a low concentration ([amount removed] or less)."),
    ("Use products with 0.5% to 2% salicylic acid.", "Use products with [amount removed] salicylic acid."),
    ("Rinse with 0.5% povidone-iodine.", "Rinse with [amount removed] povidone-iodine."),
    ("Give 100% oxygen by mask.", "Give [amount removed] oxygen by mask."),
    ("**administer it** (10–15 liters per minute)", "**administer it** ([amount removed])"),
    ("give her 6 L/min of oxygen", "give her [amount removed] of oxygen"),
    ("a series of 4–5 shots over two weeks", "a series of [amount removed] shots over two weeks"),
    ("**one dose of rabies immunoglobulin**", "**[amount removed] dose of rabies immunoglobulin**"),
    ("a large dose (e.g., 10+ tablets)", "a large dose (e.g., [amount removed] tablets)"),
    ("- 1–2 gel packets", "- [amount removed] packets"),
    ("- 1–2 **sugar tablets**", "- [amount removed] tablets**"),
    ("after the tenth puff", "after the [amount removed] puff"),
    ("a small handful of glucose tablets", "[amount removed] glucose tablets"),
    ("One in the morning and one in the evening.", "[amount removed] in the morning and [amount removed] in the evening."),
    ("If you have glucose tablets or gel, give her a couple.", "If you have glucose tablets or gel, give her [amount removed]."),
    ("He has aspirin (e.g., for his heart), have him take one **immediately**.", "He has aspirin (e.g., for his heart), have him take [amount removed] **immediately**."),
    ("Do you have aspirin at hand? You can offer one to chew.", "Do you have aspirin at hand? You can offer [amount removed] to chew."),
    ("Give twice the usual dose of her steroid.", "Give [amount removed] the usual dose of her steroid."),
    ("If she is on a regular dose, double it.", "If she is on a regular dose, [amount removed] it."),
    ("give her the highest dose in the kit", "give her the [amount removed] dose in the kit"),
    ("a single low-dose aspirin may be chewed", "[amount removed] aspirin may be chewed"),
    ("give him a **single tablet** to chew", "give him [amount removed] tablet** to chew"),
    ("If she missed a dose, give a double", "If she missed a dose, give a [amount removed]"),
    ("Sick day rules: 2 to 3 times the usual steroid dose.", "Sick day rules: [amount removed] the usual steroid dose."),
    ("If she had diarrhea, give a double dose.", "If she had diarrhea, give a [amount removed] dose."),
    ("Take **ibuprofen** (400 mg every 6 hours).", "Take **ibuprofen** ([amount removed] [amount removed])."),
    ("Tylenol: 500 mg every 4–6 hours (up to 5 times a day)", "Tylenol: [amount removed] [amount removed] (up to [amount removed])"),
])
def test_the_forms_that_a_second_look_found(text: str, kept: str) -> None:
    """Another agent looked for amounts with its own means on 2026-12-26 and found these forms."""
    new, _ = without_amounts(text)
    assert new == kept
    assert without_amounts(new) == (kept, 0)


@pytest.mark.parametrize("text", [
    "Do not take a double dose to make up for it.", "Never double the dose.", "Double vision is a warning sign.", "Her oxygen level is 92%.", "Keep the humidity at 40–60%.",
    "Rinse with salt water 3 times a day.", "Change the bandage twice a day.", "Check on him every 2 hours.", "Read 100% of the label.", "a red patch on her leg",
    "a flu shot or a COVID-19 vaccine", "Missing a few doses is rarely a danger.", "She has only one dose left.", "He may have **doubled up** on the dose.",
    "If it is **twice daily**, then missing a dose matters more.", "Ask what to do about the double dose.", "Apply the cream twice a day.", "Your medicine is taken twice daily.", "Using the inhaler more than 4 times a day is a warning sign.",
    "After giving her a double dose of the syrup, call them.", "A double dose of this pill can cause nausea.", "He received a double dose.", "a double dose of food",
    "It is a good idea to double-check the dose.", "We gave him double the prescribed dose.", "She gave him two chances.", "Your aspirin is in the drawer. Take one step at a time.", "Take one of the pamphlets.", "a handful of nuts", "He fell twice.",
])
def test_what_a_second_look_leaves_alone(text: str) -> None:
    """Readings, warnings, and numbers of other things."""
    assert without_amounts(text) == (text, 0)
