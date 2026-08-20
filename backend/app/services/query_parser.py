import re
from typing import Dict, List, Tuple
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
    # Additional Clinical & Pharmacology Topics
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
    }
}

class QueryParser:
    """
    Parses natural language biomedical questions into structured clinical entities,
    maps them to MeSH terms and synonyms, and compiles an optimal PubMed E-search query.
    """

    @classmethod
    def parse_query(cls, raw_query: str) -> BiomedicalConcept:
        cleaned = raw_query.strip()
        lower_query = cleaned.lower()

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

                # Simple heuristic categorization
                if any(x in key for x in ["cancer", "nash", "nafld", "diabetes", "failure", "disease", "nephropathy", "hypertension", "fibrillation", "alzheimer", "parkinson", "crohn", "colitis", "ckd", "nsclc", "tnbc", "resistance"]):
                    conditions.append(data["mesh"])
                else:
                    interventions.append(data["mesh"])

        # Outcome keywords
        outcome_keywords = ["mortality", "survival", "efficacy", "safety", "adverse events", "remission", "hba1c", "ejection fraction", "fibrosis", "progression", "hospitalization", "toxicity", "nephrotoxicity"]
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
                "affect", "affects", "role", "mechanism", "mechanisms", "overview", "study", "studies", "are"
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
            expanded_boolean_query=expanded_query
        )
