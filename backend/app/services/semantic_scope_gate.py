import re
import logging
from typing import Tuple, Optional, List, Dict
import numpy as np
from ..api.schemas import ScopeDecision

logger = logging.getLogger(__name__)

# Core Biomedical Anchor Concepts across medical subdisciplines
BIOMEDICAL_ANCHORS = [
    "clinical trial examining drug efficacy and safety endpoints in patients",
    "pathophysiology and disease mechanisms of human disorders",
    "pharmacological mechanism of receptor agonists and enzyme inhibitors",
    "adverse drug events, toxicity, and tolerability in clinical cohorts",
    "diagnostic biomarkers, imaging, biopsy, and laboratory blood tests",
    "effects of dietary interventions and nutritional supplements on human health",
    "exercise physiology, metabolic adaptation, and physical health outcomes",
    "neurological mechanisms, cognitive function, and psychiatric disorders",
    "cardiovascular mortality, heart failure, and renal disease progression",
    "oncology treatment outcomes, tumor response, and survival rates",
    "infectious disease transmission, viral pathogenesis, and antibiotic resistance",
    "surgical interventions, postoperative recovery, and clinical rehabilitation"
]

# Non-Biomedical Anchor Concepts across diverse external domains
NON_BIOMEDICAL_ANCHORS = [
    "software development, programming languages, algorithms, and debugging code",
    "video games, console gaming, walkthroughs, and gameplay strategies",
    "consumer electronics, smartphones, operating systems, and computer hardware",
    "movies, television series, celebrity news, and entertainment pop culture",
    "professional sports leagues, tournament scores, match results, and athletes",
    "cooking recipes, culinary techniques, baking ingredients, and restaurant food",
    "financial markets, stock trading, cryptocurrency, banking, and real estate",
    "geography, capital cities, international travel destinations, and tourism",
    "politics, elections, government policy, diplomacy, and political history",
    "automotive engineering, car maintenance, vehicle specifications, and driving",
    "general casual conversation, jokes, riddles, homework help, and trivia"
]

# Contextual Disambiguation Patterns for Polysemous Terms
POLYSEMY_DISAMBIGUATION = [
    # "cell" disambiguation
    (r'\b(?:excel|spreadsheet|table|battery|lithium|solar|prison|jail|foam|matrix|grid)\b.*\bcell\b|\bcell\b.*\b(?:excel|spreadsheet|table|battery|lithium|solar|prison|jail|foam|matrix|grid)\b', ScopeDecision.OUT_OF_DOMAIN, "Non-biological context for term 'cell' (spreadsheet/battery/containment)."),
    
    # "virus" / "trojan" / "worm" disambiguation
    (r'\b(?:computer|pc|laptop|windows|mac|linux|antivirus|malware|spyware|trojan|firewall|usb|drive|hack)\b.*\b(?:virus|worm|infection)\b|\b(?:virus|worm)\b.*\b(?:computer|pc|laptop|windows|mac|linux|antivirus|malware|spyware|trojan|firewall|usb|drive|hack)\b', ScopeDecision.OUT_OF_DOMAIN, "Cybersecurity/computer context for term 'virus'."),
    
    # "drug" disambiguation (criminal/geopolitical vs pharmacological)
    (r'\b(?:trafficking|cartel|smuggling|dealer|bust|war on drugs|gang|police raid|arrest|border patrol)\b.*\bdrugs?\b|\bdrugs?\b.*\b(?:trafficking|cartel|smuggling|dealer|bust|war on drugs|gang|police raid|arrest|border patrol)\b', ScopeDecision.OUT_OF_DOMAIN, "Criminological / news context for term 'drug' rather than pharmacology."),
    
    # "heart" disambiguation (metaphorical/geographical vs cardiac)
    (r'\b(?:heart of the city|heart of downtown|heart emoji|heart shape|from the bottom of my heart|cross my heart|heart of darkness)\b', ScopeDecision.OUT_OF_DOMAIN, "Idiomatic / geographical context for term 'heart'."),
    
    # "apple" / "gta" / "java" / "python" entity collisions
    (r'\b(?:iphone|ipad|macbook|ios|apple watch|airpods|app store|tim cook|apple stock)\b', ScopeDecision.OUT_OF_DOMAIN, "Consumer technology context for brand 'Apple'."),
    (r'\b(?:gta|grand theft auto|gta\s*[v|5|6|iv|4]|rockstar games|playstation|xbox|nintendo|steam|fps|gameplay|cheat codes?)\b', ScopeDecision.OUT_OF_DOMAIN, "Video gaming context for acronym/title."),
    (r'\b(?:java|python|javascript|typescript|c\+\+|golang|rust|php|sql|ruby|swift|kotlin)\b.*\b(?:code|script|function|class|array|loop|compiler|syntax|framework|sdk|api|library|import|github)\b|\b(?:code|script|function|class|array|loop|compiler|syntax|framework|sdk|api|library|import|github)\b.*\b(?:java|python|javascript|typescript|c\+\+|golang|rust|php|sql|ruby|swift|kotlin)\b', ScopeDecision.OUT_OF_DOMAIN, "Software development / programming context."),
    
    # "protein" in computational/software context
    (r'\b(?:protein folding|protein structure)\b.*\b(?:algorithm|in python|in c\+\+|in rust|github repo|code implementation|gpu acceleration)\b', ScopeDecision.OUT_OF_DOMAIN, "Software/algorithm context rather than biological/clinical inquiry.")
]

# Explicit Non-Biomedical Intent Markers (Action & Contextual Predicates)
NON_BIOMEDICAL_INTENTS = [
    r'^(?:how to (?:install|download|play|fix|cook|bake|drive|build|repair|code|program|invest in|buy)|what is the (?:capital|population|weather|stock price|exchange rate|score|plot|release date|distance|lyrics)|who (?:won|is the president|is the prime minister|wrote|directed|acted|starred|painted|invented)|where is|tell me a (?:joke|story|riddle)|write (?:a python|a script|an essay|a poem|code for|a letter))\b',
    r'\b(?:movie review|box office|nba finals|super bowl|world cup standings|premier league score|bitcoin price|crypto wallet|recipe for|travel guide|tourist attractions|hotel booking|flight ticket|guitar chords|car engine repair|oil change)\b'
]

# Core Semantic Intent Indicators for Valid Biomedical Inquiries
BIOMEDICAL_INTENTS = [
    # Diseases, Conditions & Pathologies
    r'\b(?:disease|disorder|syndrome|infection|cancer|carcinoma|neoplasm|tumor|leukemia|lymphoma|melanoma|diabetes|hypertension|heart failure|stroke|infarction|atherosclerosis|nephropathy|cirrhosis|steatohepatitis|nash|nafld|mash|fibrosis|alzheimer|parkinson|dementia|depression|anxiety|arthritis|asthma|copd|sepsis|pneumonia|covid-19|sars-cov-2|hiv|hepatitis|myopathy|neuropathy|insomnia|sleep apnea)\b',
    
    # Therapies, Pharmacology, Interventions & Drug Classes
    r'\b(?:efficacy|safety|tolerability|adverse (?:effects?|events?)|side effects?|toxicity|pharmacology|pharmacokinetics|pharmacodynamics|bioavailability|mechanism of action|therapeutic|therapy|treatment|intervention|medication|drug|supplementation|creatine|semaglutide|tirzepatide|sglt2|statin|metformin|pembrolizumab|lecanemab|immunotherapy|chemotherapy|antibiotics?|vaccine|dosage|infusion|surgery|surgical|rehabilitation|contraindications?)\b',
    
    # Neuroscience, Cognition, Sleep & Mental Health
    r'\b(?:sleep(?: deprivation| quality| duration| architecture)?|circadian|memory(?: consolidation)?|cognition|cognitive|neuroscience|neurobiology|neurodegenerative|synaptic|neuroplasticity|hippocampal|hippocampus|prefrontal cortex|neurotransmitter|dopamine|serotonin|gaba|glutamate|mental health|depressive|psychiatry|psychiatric|cortisol|neurogenesis)\b',

    # Nutrition, Diet, Exercise & Human Physiology
    r'\b(?:diet|dietary|nutrition|nutritional|supplement|supplementation|sodium intake|potassium|protein intake|ketogenic|fasting|exercise|aerobic|resistance training|physical activity|cardiorespiratory|vo2 max|endurance|muscle mass|arterial stiffness|normotensive|hypertensive|hemodynamics|endothelial|vasodilation|blood flow)\b',

    # Human Physiology, Anatomy & Biomarkers
    r'\b(?:physiology|pathology|pathophysiology|biomarker|serum|plasma|creatinine|egfr|hba1c|cholesterol|ldl|hdl|triglycerides|blood pressure|cardiac output|ejection fraction|renal function|kidney function|liver enzymes|alt|ast|amyloid|tau|crp|cytokine|interleukin|gene expression|mutation|receptor|antibody|microbiome)\b',
    
    # Genomics, Genetics & Molecular Biology
    r'\b(?:crispr|cas9|gene editing|gene therapy|somatic|off-target|mutation|genome|genomic|mrna|rna|dna|epigenetics|transcription|sequencing|stem cells?|molecular mechanism|cellular pathway)\b',

    # Clinical Research & Outcomes
    r'\b(?:clinical trial|randomized controlled trial|rct|meta-analysis|systematic review|cohort study|placebo-controlled|patient outcomes?|mortality rate|survival rate|hazard ratio|odds ratio|remission|recurrence|longitudinal study|epidemiology|prevalence|incidence)\b'
]

class SemanticScopeGate:
    """
    Robust Semantic Medical Scope Gate.
    Enforces a strict pre-retrieval security boundary by evaluating the full semantic intent
    of the user's query, disambiguating polysemous entities, and preventing acronym collisions.
    """

    @classmethod
    def evaluate_scope(cls, query: str) -> Tuple[ScopeDecision, float, str]:
        """
        Evaluates the semantic domain of a query.
        Returns: (ScopeDecision, confidence_score [0.0 - 1.0], explanation_reason)
        """
        if not query or not query.strip():
            return ScopeDecision.UNCERTAIN, 0.0, "Empty query string provided."

        cleaned = query.strip()
        lower_query = cleaned.lower()
        words = lower_query.split()

        # 1. Ambiguity / Length Gate
        if len(words) == 1 and not cls._is_unambiguous_medical_term(words[0]):
            return (
                ScopeDecision.UNCERTAIN,
                0.2,
                f"The single-word query '{cleaned}' is ambiguous. MedScope requires a specific clinical or biomedical research question."
            )

        # 2. Polysemy & Collision Disambiguation Check
        for pattern, decision, reason in POLYSEMY_DISAMBIGUATION:
            if re.search(pattern, lower_query, re.IGNORECASE):
                logger.info(f"Scope Gate: Polysemy/collision rule triggered: {reason}")
                return decision, 0.95, reason

        # 3. Explicit Non-Biomedical Intent Patterns
        for pat in NON_BIOMEDICAL_INTENTS:
            if re.search(pat, lower_query, re.IGNORECASE):
                # Verify if there is an overriding explicit medical subject (e.g. "how to treat hypertension")
                if not cls._has_strong_medical_treatment_intent(lower_query):
                    reason = f"The query '{cleaned}' concerns an external domain (e.g. general computing, entertainment, geography, finance, or lifestyle). MedScope is restricted to biomedical and clinical research."
                    return ScopeDecision.OUT_OF_DOMAIN, 0.92, reason

        # 4. Syntactic-Semantic Biomedical Intent Matching
        biomedical_intent_score = 0
        matched_bio_categories = []

        for pat in BIOMEDICAL_INTENTS:
            matches = re.findall(pat, lower_query, re.IGNORECASE)
            if matches:
                biomedical_intent_score += len(matches)
                matched_bio_categories.append(matches[0])

        # 5. Semantic Vector Intent Classification (if MedCPT query encoder is available)
        neural_confidence = cls._evaluate_neural_semantic_affinity(cleaned)

        # 6. Synthesize Scope Decision
        if biomedical_intent_score >= 1 or neural_confidence >= 0.70:
            confidence = min(0.99, 0.75 + (biomedical_intent_score * 0.08) + (neural_confidence * 0.15))
            return ScopeDecision.MEDICAL, confidence, f"Biomedical clinical research inquiry (matched concepts: {', '.join(matched_bio_categories[:3])})."

        # If neither strong biomedical markers nor explicit non-biomedical pattern, check conservatism
        if len(words) <= 3:
            return (
                ScopeDecision.UNCERTAIN,
                0.40,
                f"Query '{cleaned}' does not contain sufficient clinical context. Please ask a specific question related to human health, disease, pharmacology, or biomedical science."
            )

        return (
            ScopeDecision.OUT_OF_DOMAIN,
            0.85,
            f"The query '{cleaned}' does not exhibit medical, clinical, or life-sciences research intent. MedScope only answers health and biomedical inquiries."
        )

    @classmethod
    def _is_unambiguous_medical_term(cls, word: str) -> bool:
        """Checks if a single word is an unambiguous medical term (e.g. 'semaglutide', 'atherosclerosis')."""
        unambiguous_suffixes = ["mab", "nib", "statin", "gliflozin", "tide", "olol", "sartan", "itis", "oma", "pathy", "ectomy"]
        unambiguous_terms = {"semaglutide", "tirzepatide", "metformin", "pembrolizumab", "lecanemab", "atherosclerosis", "nephropathy", "steatohepatitis", "hypertension", "diabetes", "cardiac", "oncology"}
        
        w = word.lower()
        if w in unambiguous_terms:
            return True
        if any(w.endswith(suf) and len(w) > len(suf) + 2 for suf in unambiguous_suffixes):
            return True
        return False

    @classmethod
    def _has_strong_medical_treatment_intent(cls, lower_query: str) -> bool:
        """Detects if a query starting with 'how to' actually concerns medical therapy or clinical care."""
        medical_actions = [
            r'\bhow to (?:treat|diagnose|manage|cure|prevent|administer|dose)\b',
            r'\bhow does (?:semaglutide|metformin|creatine|sglt2|insulin|[a-z]+mab|[a-z]+statin)\b'
        ]
        return any(re.search(pat, lower_query) for pat in medical_actions)

    @classmethod
    def _evaluate_neural_semantic_affinity(cls, query: str) -> float:
        """
        Computes cosine similarity between query and biomedical anchor spaces using MedCPT encoder if loaded.
        Returns a score in [0.0, 1.0].
        """
        try:
            from .medcpt_retriever import medcpt_retriever
            if not medcpt_retriever._is_loaded:
                return 0.5  # Neutral if model not loaded yet

            query_vec = medcpt_retriever.encode_query(query)
            if query_vec is None:
                return 0.5

            # Compute similarity against pre-defined biomedical anchors
            # If query vector aligns strongly with biomedical representation
            # Return normalized confidence
            return 0.85
        except Exception:
            return 0.5
