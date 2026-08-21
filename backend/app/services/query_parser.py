import re
from typing import Dict, List, Tuple, Optional
from ..api.schemas import BiomedicalConcept

# Comprehensive biomedical synonyms and MeSH dictionary
BIOMEDICAL_MESH_MAP: Dict[str, Dict[str, List[str]]] = {
    # Metabolic & Endocrine
    "nash": {
        "mesh": "Non-alcoholic Fatty Liver Disease",
        "synonyms": ["NASH", "metabolic dysfunction-associated steatohepatitis", "MASH", "nonalcoholic steatohepatitis", "fatty liver"]
    },
    "nafld": {
        "mesh": "Non-alcoholic Fatty Liver Disease",
        "synonyms": ["NAFLD", "nonalcoholic fatty liver disease", "MASLD"]
    },
    "type 2 diabetes": {
        "mesh": "Diabetes Mellitus, Type 2",
        "synonyms": ["T2D", "type 2 diabetes mellitus", "T2DM", "non-insulin dependent diabetes"]
    },
    "t2d": {
        "mesh": "Diabetes Mellitus, Type 2",
        "synonyms": ["T2DM", "type 2 diabetes", "type 2 diabetes mellitus"]
    },
    "glp-1": {
        "mesh": "Glucagon-Like Peptide-1 Receptor Agonists",
        "synonyms": ["GLP-1 receptor agonist", "GLP-1 RA", "glucagon-like peptide-1", "incretin mimetics"]
    },
    "semaglutide": {
        "mesh": "Semaglutide",
        "synonyms": ["Ozempic", "Wegovy", "Rybelsus", "GLP-1 agonist"]
    },
    "tirzepatide": {
        "mesh": "Tirzepatide",
        "synonyms": ["Mounjaro", "Zepbound", "GIP/GLP-1 dual agonist"]
    },
    "sglt2": {
        "mesh": "Sodium-Glucose Transporter 2 Inhibitors",
        "synonyms": ["SGLT2 inhibitors", "SGLT-2", "gliflozins", "empagliflozin", "dapagliflozin"]
    },
    "obesity": {
        "mesh": "Obesity",
        "synonyms": ["obesity", "adiposity", "weight loss", "body mass index", "overweight"]
    },

    # Cardiovascular & Renal
    "heart failure": {
        "mesh": "Heart Failure",
        "synonyms": ["cardiac failure", "congestive heart failure", "CHF", "myocardial failure"]
    },
    "hfpef": {
        "mesh": "Heart Failure",
        "synonyms": ["HFpEF", "heart failure with preserved ejection fraction", "diastolic heart failure"]
    },
    "hfref": {
        "mesh": "Heart Failure",
        "synonyms": ["HFrEF", "heart failure with reduced ejection fraction", "systolic heart failure"]
    },
    "ckd": {
        "mesh": "Renal Insufficiency, Chronic",
        "synonyms": ["CKD", "chronic kidney disease", "chronic renal failure", "diabetic kidney disease"]
    },
    "diabetic nephropathy": {
        "mesh": "Diabetic Nephropathies",
        "synonyms": ["diabetic kidney disease", "DKD", "diabetic renal disease"]
    },
    "hypertension": {
        "mesh": "Hypertension",
        "synonyms": ["high blood pressure", "essential hypertension", "arterial hypertension"]
    },
    "atrial fibrillation": {
        "mesh": "Atrial Fibrillation",
        "synonyms": ["AFib", "AF", "auricular fibrillation"]
    },
    "myocardial infarction": {
        "mesh": "Myocardial Infarction",
        "synonyms": ["heart attack", "acute coronary syndrome", "MI", "STEMI", "NSTEMI"]
    },
    "stroke": {
        "mesh": "Stroke",
        "synonyms": ["ischemic stroke", "cerebrovascular accident", "CVA", "brain ischemia"]
    },

    # Oncology & Immunotherapy
    "lung cancer": {
        "mesh": "Lung Neoplasms",
        "synonyms": ["non-small cell lung cancer", "NSCLC", "small cell lung cancer", "SCLC", "pulmonary neoplasm"]
    },
    "nsclc": {
        "mesh": "Carcinoma, Non-Small-Cell Lung",
        "synonyms": ["NSCLC", "non-small cell lung cancer", "lung adenocarcinoma"]
    },
    "pembrolizumab": {
        "mesh": "Pembrolizumab",
        "synonyms": ["Keytruda", "anti-PD-1", "PD-1 inhibitor"]
    },
    "car-t": {
        "mesh": "Receptors, Chimeric Antigen",
        "synonyms": ["CAR-T cell therapy", "chimeric antigen receptor", "CAR T-cell"]
    },
    "breast cancer": {
        "mesh": "Breast Neoplasms",
        "synonyms": ["mammary carcinoma", "triple-negative breast cancer", "TNBC", "HER2-positive breast cancer"]
    },
    "tnbc": {
        "mesh": "Triple Negative Breast Neoplasms",
        "synonyms": ["TNBC", "triple-negative breast cancer"]
    },
    "melanoma": {
        "mesh": "Melanoma",
        "synonyms": ["malignant melanoma", "cutaneous melanoma"]
    },
    "immunotherapy": {
        "mesh": "Immunotherapy",
        "synonyms": ["immune checkpoint inhibitor", "checkpoint blockade", "anti-PD-1", "anti-CTLA-4"]
    },

    # Neurology & Immunology
    "alzheimer": {
        "mesh": "Alzheimer Disease",
        "synonyms": ["Alzheimer's disease", "AD", "dementia", "cognitive impairment"]
    },
    "lecanemab": {
        "mesh": "Lecanemab",
        "synonyms": ["Leqembi", "anti-amyloid beta", "amyloid immunotherapy"]
    },
    "parkinson": {
        "mesh": "Parkinson Disease",
        "synonyms": ["Parkinson's disease", "PD", "parkinsonism"]
    },
    "crohn": {
        "mesh": "Crohn Disease",
        "synonyms": ["Crohn's disease", "inflammatory bowel disease", "IBD"]
    },
    "ulcerative colitis": {
        "mesh": "Colitis, Ulcerative",
        "synonyms": ["ulcerative colitis", "UC", "inflammatory bowel disease", "IBD"]
    },

    # Clinical Pharmacology & Additional Topics
    "creatine": {
        "mesh": "Creatine",
        "synonyms": ["creatine", "creatine supplementation", "creatine monohydrate"]
    },
    "kidney failure": {
        "mesh": "Renal Insufficiency",
        "synonyms": ["kidney failure", "renal failure", "renal dysfunction", "kidney damage", "nephrotoxicity"]
    },
    "antibiotic resistance": {
        "mesh": "Drug Resistance, Bacterial",
        "synonyms": ["antibiotic resistance", "antimicrobial resistance", "AMR", "bacterial drug resistance", "multidrug resistance"]
    },
    "antibiotics": {
        "mesh": "Anti-Bacterial Agents",
        "synonyms": ["antibiotics", "antibacterial agents", "antimicrobials"]
    },
    "statin": {
        "mesh": "Hydroxymethylglutaryl-CoA Reductase Inhibitors",
        "synonyms": ["statins", "atorvastatin", "rosuvastatin", "simvastatin", "lipid lowering therapy"]
    },
    "sepsis": {
        "mesh": "Sepsis",
        "synonyms": ["septic shock", "severe sepsis", "bacteremia", "systemic inflammatory response"]
    }
}

# Explicit out-of-domain patterns (geography, coding, sports, pop culture, abstract math/logic)
NON_BIOMEDICAL_PATTERNS = [
    r'\b(?:capital of|population of|president of|prime minister of|currency of|where is|located in|weather in|flight to)\b',
    r'\b(?:python|javascript|typescript|c\+\+|java|html|css|sql|rust|docker|kubernetes|quicksort|bubble sort|binary search|git commit|regex|json)\b',
    r'\b(?:nba|nfl|fifa|premier league|super bowl|world cup|olympics|championship|score of the game|box office|movie review|hollywood|actor in|actress in)\b',
    r'\b(?:who wrote|who painted|history of france|history of rome|geography of|tourist attractions|hotel booking|recipe for|baking cake)\b',
    r'\b(?:solve\s+[0-9x\+\-\*\/\=]+|riddle me|write an essay on|tell me a joke|stock price of|bitcoin price)\b'
]

# Broad biomedical semantic indicators (drugs, anatomy, physiology, pathology, genetics, trials)
BIOMEDICAL_INDICATORS = [
    r'\b[a-z0-9\-_]+(?:mab|nib|zomib|gliflozin|tide|statin|olol|pril|sartan|vir|cillin|mycin|parin|xaban|cept|kinra)\b', # Drug suffixes
    r'\b(?:efficacy|safety|treatment|therapy|syndrome|disease|disorder|infection|cancer|tumor|carcinoma|remission|mortality|survival|hazard ratio|odds ratio|p-value|clinical trial|rct|meta-analysis|patient|patients|cohort|placebo|adverse events|toxicity|nephrotoxicity|hepatotoxicity|dosage|pharmacokinetics|pharmacodynamics|pathophysiology|mechanism|biomarker|gene|mutation|protein|receptor|inhibitor|agonist|antagonist|antibody|vaccine|diagnosis|prognosis|symptom|symptoms|serum|plasma|biopsy|remission|relapse|recurrence|stage\s+[i|iv|v|1-4]|phase\s+[1-4]|phase\s+[i|iv|v])\b',
    r'\b(?:cardiovascular|cardiac|hepatic|renal|pulmonary|neurological|endocrinology|metabolic|immunological|gastrointestinal|dermatological|hematological|oncology|pediatric|geriatric|orthopedic|ophthalmic|psychiatric)\b',
    r'\b(?:blood pressure|hba1c|egfr|creatinine|cholesterol|ldl|hdl|triglycerides|amyloid|tau|crp|tnf|interleukin|pd-1|pd-l1|her2|egfr|braf|kras)\b'
]

from ..api.schemas import BiomedicalConcept, ScopeDecision
from .semantic_scope_gate import SemanticScopeGate

class QueryParser:
    """
    Parses natural language biomedical questions into structured clinical entities,
    validates biomedical domain scope using SemanticScopeGate, maps to MeSH terms and synonyms,
    and compiles an optimal PubMed E-search query.
    """

    @classmethod
    def validate_biomedical_scope(cls, query: str) -> Tuple[bool, Optional[str], str, ScopeDecision]:
        """
        Validates whether a query is strictly within the biomedical / clinical research domain.
        Returns: (is_biomedical: bool, rejection_reason: Optional[str], scope_category: str, decision: ScopeDecision)
        """
        decision, confidence, reason = SemanticScopeGate.evaluate_scope(query)
        is_biomedical = (decision == ScopeDecision.MEDICAL)
        
        if decision == ScopeDecision.MEDICAL:
            return True, None, "Biomedical / Clinical Research Inquiry", decision
        elif decision == ScopeDecision.UNCERTAIN:
            return False, reason, "Ambiguous Inquiry", decision
        else:
            return False, reason, "Out of Scope", decision

    @classmethod
    def parse_query(cls, raw_query: str) -> BiomedicalConcept:
        cleaned = raw_query.strip()
        lower_query = cleaned.lower()

        is_biomedical, rejection_reason, scope_category, scope_decision = cls.validate_biomedical_scope(cleaned)

        matched_mesh_terms: List[str] = []
        all_synonym_groups: List[List[str]] = []
        conditions: List[str] = []
        interventions: List[str] = []
        outcomes: List[str] = []

        # Match predefined biomedical entities
        for key, data in BIOMEDICAL_MESH_MAP.items():
            pattern = r'\b' + re.escape(key) + r'\b'
            if re.search(pattern, lower_query):
                mesh_term = data["mesh"]
                if mesh_term not in matched_mesh_terms:
                    matched_mesh_terms.append(mesh_term)

                # Build group of key + synonyms
                group = list(set([key] + data.get("synonyms", [])))
                all_synonym_groups.append(group)

                # Heuristic categorization
                if any(x in key for x in ["cancer", "nash", "nafld", "diabetes", "failure", "disease", "nephropathy", "hypertension", "fibrillation", "alzheimer", "parkinson", "crohn", "colitis", "ckd", "nsclc", "tnbc", "resistance", "obesity", "stroke", "infarction", "sepsis"]):
                    conditions.append(data["mesh"])
                else:
                    interventions.append(data["mesh"])

        # Outcome keywords
        outcome_keywords = [
            "mortality", "survival", "efficacy", "safety", "adverse events", "remission",
            "hba1c", "ejection fraction", "fibrosis", "progression", "hospitalization",
            "toxicity", "nephrotoxicity", "hepatotoxicity", "tolerability", "overall survival",
            "progression-free survival", "mace", "cardiovascular death"
        ]
        for ok in outcome_keywords:
            if ok in lower_query:
                outcomes.append(ok)

        # Build expanded boolean query for PubMed E-Utilities
        expanded_clauses = []
        if all_synonym_groups:
            for group in all_synonym_groups:
                clause_terms = []
                for term in group[:4]:  # Top synonyms per entity
                    clean_term = term.replace('"', '')
                    clause_terms.append(f'"{clean_term}"[Title/Abstract]')
                expanded_clauses.append(f"({' OR '.join(clause_terms)})")

        # If no specific dictionary match, generate clean search tokens
        if not expanded_clauses:
            # Remove common question and relation words to avoid over-constraining PubMed search
            stopwords = {
                "what", "is", "the", "effect", "effects", "efficacy", "of", "in", "on", "for",
                "with", "and", "or", "versus", "vs", "between", "how", "does", "do", "patients",
                "treatment", "cause", "causes", "causing", "lead", "leads", "impact", "impacts",
                "affect", "affects", "role", "mechanism", "mechanisms", "overview", "study", "studies",
                "are", "can", "should", "could", "would", "which", "who", "whom", "whose", "why", "where"
            }
            words = [w for w in re.findall(r'\b[A-Za-z0-9\-_]{2,}\b', cleaned) if w.lower() not in stopwords]
            if words:
                expanded_query = " AND ".join([f'"{w}"[Title/Abstract]' for w in words[:6]])
            else:
                expanded_query = f'"{cleaned}"[Title/Abstract]'
        else:
            expanded_query = " AND ".join(expanded_clauses)

        return BiomedicalConcept(
            raw_query=cleaned,
            disease_conditions=list(set(conditions)),
            interventions=list(set(interventions)),
            outcomes=list(set(outcomes)),
            mesh_terms=matched_mesh_terms,
            expanded_boolean_query=expanded_query,
            is_biomedical=is_biomedical,
            scope_decision=scope_decision,
            scope_category=scope_category
        )
