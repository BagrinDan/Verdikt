# Verdikt

**Diploma Thesis at UTM (Technical University of Moldova)**

**Topic:** Sistem hibrid de analiză statică a aplicațiilor web

**Application:** Verdikt, version 1.0.0

**Prepared by:** Bagrin Dan, TI-231

**Coordonator:** Alexei Arina

### Main idea

The idea is to analyze code using both static analysis and LLM technologies. Static analyzers can detect vulnerabilities very quickly and with a good score, but they lack semantic knowledge. That is why we use an LLM, which can analyze each vulnerability and decide whether it is a true positive (TP) or a false positive (FP).

### Pipeline

[GitHub_repo] -> [CodeQL] -> [Detector(LLM)] -> [Advisor(LLM)] -> [Verdict]

### Component's role

CodeQL: Static code analyzer

Detector(LLM): Takes CodeQL's findings and tries to detect FP and TP

Advisor(LLM): Gives advice on how to fix the vulnerability
