from dataclasses import dataclass
from typing import Literal

SourceOrg = Literal["WHO", "MedlinePlus", "NHS", "CDC"]


@dataclass(frozen=True)
class MedicalSourceSpec:
    doc_id: str
    title: str
    url: str
    source_org: SourceOrg
    language: Literal["en", "ar"]
    category: str


# All URLs below were verified HTTP 200 against official institutions during ingestion design.
MEDICAL_SOURCES_CATALOG: tuple[MedicalSourceSpec, ...] = (
    # --- WHO Arabic Fact Sheets ---
    MedicalSourceSpec("who_ar_burns", "الحروق - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/burns", "WHO", "ar", "first_aid"),
    MedicalSourceSpec("who_ar_cvd", "أمراض القلب والأوعية الدموية - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/cardiovascular-diseases-(cvds)", "WHO", "ar", "emergency"),
    MedicalSourceSpec("who_ar_hypertension", "ارتفاع ضغط الدم - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/hypertension", "WHO", "ar", "chronic"),
    MedicalSourceSpec("who_ar_diabetes", "السكري - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/diabetes", "WHO", "ar", "chronic"),
    MedicalSourceSpec("who_ar_asthma", "الربو - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/asthma", "WHO", "ar", "chronic"),
    MedicalSourceSpec("who_ar_diarrhoea", "أمراض الإسهال - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/diarrhoeal-disease", "WHO", "ar", "symptoms"),
    MedicalSourceSpec("who_ar_anaemia", "فقر الدم - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/anaemia", "WHO", "ar", "chronic"),
    MedicalSourceSpec("who_ar_animal_bites", "عضات الحيوانات - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/animal-bites", "WHO", "ar", "first_aid"),
    MedicalSourceSpec("who_ar_amr", "مقاومة مضادات الميكروبات - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/antimicrobial-resistance", "WHO", "ar", "medications"),
    MedicalSourceSpec("who_ar_flu", "الإنفلونزا الموسمية - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/influenza-(seasonal)", "WHO", "ar", "infectious"),
    MedicalSourceSpec("who_ar_epilepsy", "الصرع - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/epilepsy", "WHO", "ar", "chronic"),
    MedicalSourceSpec("who_ar_drowning", "الغرق - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/drowning", "WHO", "ar", "first_aid"),
    MedicalSourceSpec("who_ar_snakebite", "التسمم بلدغات الثعابين - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/snakebite-envenoming", "WHO", "ar", "first_aid"),
    MedicalSourceSpec("who_ar_copd", "داء الانسداد الرئوي المزمن - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/chronic-obstructive-pulmonary-disease-(copd)", "WHO", "ar", "chronic"),
    MedicalSourceSpec("who_ar_pneumonia", "الالتهاب الرئوي - منظمة الصحة العالمية", "https://www.who.int/ar/news-room/fact-sheets/detail/pneumonia", "WHO", "ar", "infectious"),

    # --- WHO English Fact Sheets ---
    MedicalSourceSpec("who_en_burns", "Burns - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/burns", "WHO", "en", "first_aid"),
    MedicalSourceSpec("who_en_cvd", "Cardiovascular Diseases - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases-(cvds)", "WHO", "en", "emergency"),
    MedicalSourceSpec("who_en_hypertension", "Hypertension - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/hypertension", "WHO", "en", "chronic"),
    MedicalSourceSpec("who_en_diabetes", "Diabetes - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/diabetes", "WHO", "en", "chronic"),
    MedicalSourceSpec("who_en_asthma", "Asthma - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/asthma", "WHO", "en", "chronic"),
    MedicalSourceSpec("who_en_diarrhoea", "Diarrhoeal Disease - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/diarrhoeal-disease", "WHO", "en", "symptoms"),
    MedicalSourceSpec("who_en_anaemia", "Anaemia - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/anaemia", "WHO", "en", "chronic"),
    MedicalSourceSpec("who_en_animal_bites", "Animal Bites - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/animal-bites", "WHO", "en", "first_aid"),
    MedicalSourceSpec("who_en_amr", "Antimicrobial Resistance - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/antimicrobial-resistance", "WHO", "en", "medications"),
    MedicalSourceSpec("who_en_flu", "Seasonal Influenza - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/influenza-(seasonal)", "WHO", "en", "infectious"),
    MedicalSourceSpec("who_en_headache", "Headache Disorders - WHO Fact Sheet", "https://www.who.int/news-room/fact-sheets/detail/headache-disorders", "WHO", "en", "symptoms"),

    # --- MedlinePlus (NIH / NLM) ---
    MedicalSourceSpec("mpl_firstaid", "First Aid - MedlinePlus", "https://medlineplus.gov/firstaid.html", "MedlinePlus", "en", "first_aid"),
    MedicalSourceSpec("mpl_burns", "Burns - MedlinePlus", "https://medlineplus.gov/burns.html", "MedlinePlus", "en", "first_aid"),
    MedicalSourceSpec("mpl_bleeding", "Bleeding - MedlinePlus", "https://medlineplus.gov/bleeding.html", "MedlinePlus", "en", "first_aid"),
    MedicalSourceSpec("mpl_choking", "Choking - MedlinePlus", "https://medlineplus.gov/choking.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_cpr", "CPR - MedlinePlus", "https://medlineplus.gov/cpr.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_fainting", "Fainting - MedlinePlus", "https://medlineplus.gov/fainting.html", "MedlinePlus", "en", "symptoms"),
    MedicalSourceSpec("mpl_fractures", "Fractures - MedlinePlus", "https://medlineplus.gov/fractures.html", "MedlinePlus", "en", "first_aid"),
    MedicalSourceSpec("mpl_poisoning", "Poisoning - MedlinePlus", "https://medlineplus.gov/poisoning.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_anaphylaxis", "Anaphylaxis - MedlinePlus", "https://medlineplus.gov/anaphylaxis.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_fever", "Fever - MedlinePlus", "https://medlineplus.gov/fever.html", "MedlinePlus", "en", "symptoms"),
    MedicalSourceSpec("mpl_headache", "Headache - MedlinePlus", "https://medlineplus.gov/headache.html", "MedlinePlus", "en", "symptoms"),
    MedicalSourceSpec("mpl_chestpain", "Chest Pain - MedlinePlus", "https://medlineplus.gov/chestpain.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_stroke", "Stroke - MedlinePlus", "https://medlineplus.gov/stroke.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_heartattack", "Heart Attack - MedlinePlus", "https://medlineplus.gov/heartattack.html", "MedlinePlus", "en", "emergency"),
    MedicalSourceSpec("mpl_dehydration", "Dehydration - MedlinePlus", "https://medlineplus.gov/dehydration.html", "MedlinePlus", "en", "symptoms"),
    MedicalSourceSpec("mpl_heatillness", "Heat Illness - MedlinePlus", "https://medlineplus.gov/heatillness.html", "MedlinePlus", "en", "first_aid"),
    MedicalSourceSpec("mpl_sprains", "Sprains and Strains - MedlinePlus", "https://medlineplus.gov/sprainsandstrains.html", "MedlinePlus", "en", "first_aid"),
    MedicalSourceSpec("mpl_commoncold", "Common Cold - MedlinePlus", "https://medlineplus.gov/commoncold.html", "MedlinePlus", "en", "infectious"),
    MedicalSourceSpec("mpl_antibiotics", "Antibiotics - MedlinePlus", "https://medlineplus.gov/antibiotics.html", "MedlinePlus", "en", "medications"),
    MedicalSourceSpec("mpl_shock", "Shock - MedlinePlus", "https://medlineplus.gov/shock.html", "MedlinePlus", "en", "emergency"),

    # --- NHS Conditions & First Aid ---
    MedicalSourceSpec("nhs_burns", "Burns and scalds - NHS", "https://www.nhs.uk/conditions/burns-and-scalds/", "NHS", "en", "first_aid"),
    MedicalSourceSpec("nhs_cuts", "Cuts and grazes - NHS", "https://www.nhs.uk/conditions/cuts-and-grazes/", "NHS", "en", "first_aid"),
    MedicalSourceSpec("nhs_firstaid", "First aid - NHS", "https://www.nhs.uk/conditions/first-aid/", "NHS", "en", "first_aid"),
    MedicalSourceSpec("nhs_anaphylaxis", "Anaphylaxis - NHS", "https://www.nhs.uk/conditions/anaphylaxis/", "NHS", "en", "emergency"),
    MedicalSourceSpec("nhs_stroke", "Stroke - NHS", "https://www.nhs.uk/conditions/stroke/", "NHS", "en", "emergency"),
    MedicalSourceSpec("nhs_heart_attack", "Heart attack - NHS", "https://www.nhs.uk/conditions/heart-attack/", "NHS", "en", "emergency"),
    MedicalSourceSpec("nhs_fever_adults", "Fever in adults - NHS", "https://www.nhs.uk/conditions/fever-in-adults/", "NHS", "en", "symptoms"),
    MedicalSourceSpec("nhs_fever_children", "Fever in children - NHS", "https://www.nhs.uk/conditions/fever-in-children/", "NHS", "en", "symptoms"),
    MedicalSourceSpec("nhs_dehydration", "Dehydration - NHS", "https://www.nhs.uk/conditions/dehydration/", "NHS", "en", "symptoms"),
    MedicalSourceSpec("nhs_heatstroke", "Heat exhaustion and heatstroke - NHS", "https://www.nhs.uk/conditions/heat-exhaustion-heatstroke/", "NHS", "en", "first_aid"),
    MedicalSourceSpec("nhs_nosebleed", "Nosebleed - NHS", "https://www.nhs.uk/conditions/nosebleed/", "NHS", "en", "first_aid"),
    MedicalSourceSpec("nhs_food_poisoning", "Food poisoning - NHS", "https://www.nhs.uk/conditions/food-poisoning/", "NHS", "en", "symptoms"),
    MedicalSourceSpec("nhs_migraine", "Migraine - NHS", "https://www.nhs.uk/conditions/migraine/", "NHS", "en", "symptoms"),
    MedicalSourceSpec("nhs_uti", "Urinary tract infections (UTIs) - NHS", "https://www.nhs.uk/conditions/urinary-tract-infections-utis/", "NHS", "en", "infectious"),
    MedicalSourceSpec("nhs_sepsis", "Sepsis - NHS", "https://www.nhs.uk/conditions/sepsis/", "NHS", "en", "emergency"),
    MedicalSourceSpec("nhs_chest_pain", "Chest pain - NHS", "https://www.nhs.uk/conditions/chest-pain/", "NHS", "en", "emergency"),

    # --- CDC ---
    MedicalSourceSpec("cdc_heart_disease", "About Heart Disease - CDC", "https://www.cdc.gov/heart-disease/about/index.html", "CDC", "en", "chronic"),
    MedicalSourceSpec("cdc_stroke_signs", "Stroke Signs and Symptoms - CDC", "https://www.cdc.gov/stroke/signs-symptoms/index.html", "CDC", "en", "emergency"),
    MedicalSourceSpec("cdc_diabetes", "About Diabetes - CDC", "https://www.cdc.gov/diabetes/about/index.html", "CDC", "en", "chronic"),
    MedicalSourceSpec("cdc_hbp", "About High Blood Pressure - CDC", "https://www.cdc.gov/high-blood-pressure/about/index.html", "CDC", "en", "chronic"),
    MedicalSourceSpec("cdc_asthma", "About Asthma - CDC", "https://www.cdc.gov/asthma/about/index.html", "CDC", "en", "chronic"),
    MedicalSourceSpec("cdc_heat_health", "About Heat and Your Health - CDC", "https://www.cdc.gov/heat-health/about/index.html", "CDC", "en", "first_aid"),
    MedicalSourceSpec("cdc_flu", "Signs and Symptoms of Flu - CDC", "https://www.cdc.gov/flu/signs-symptoms/index.html", "CDC", "en", "infectious"),
    MedicalSourceSpec("cdc_antibiotics", "Antibiotic Use - CDC", "https://www.cdc.gov/antibiotic-use/about/index.html", "CDC", "en", "medications"),
)
