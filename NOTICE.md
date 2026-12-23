# NOTICE

Verdikt's RAG knowledge base (`rag/db_data/`: `kb_chunks.json`, `kb_vectors.npy`,
`kb_meta.json`) is built from third-party materials listed below. The texts
belong to their authors and are used under the licenses stated here.
The Verdikt source code itself is not covered by these licenses.

## 1. OWASP Cheat Sheet Series

- Source: https://cheatsheetseries.owasp.org
  (repository snapshot, commit `560f490`)
- Author: OWASP Foundation and the Cheat Sheet Series contributors
- License: Creative Commons Attribution-ShareAlike 4.0 International
  (CC BY-SA 4.0), https://creativecommons.org/licenses/by-sa/4.0/
- Changes: the cheat sheets were split into text chunks (about 700 characters,
  100 overlap) and converted to embedding vectors. The text was not
  otherwise edited.
- Share-alike: the chunks derived from OWASP material (the `owasp` source in
  `kb_chunks.json`) and the knowledge-base archive containing them are
  distributed under CC BY-SA 4.0.

## 2. CWE (Common Weakness Enumeration)

- Source: https://cwe.mitre.org (`mitre_v5.0.xml`, CWE version 5.0)
- Author: The MITRE Corporation
- Terms: https://cwe.mitre.org/about/termsofuse.html. CWE is free to use,
  provided the MITRE copyright and the terms of use are reproduced.
- Notice: CWE™ is a trademark of The MITRE Corporation. Copyright © The MITRE
  Corporation. Descriptions are used here to help explain code weaknesses.
- Changes: weakness descriptions and mitigations were extracted from the XML,
  split into chunks and converted to embedding vectors.

## 3. CodeQL query help (`.qhelp`)

- Source: https://github.com/github/codeql (commit `db65b65`)
- Author: GitHub, Inc.
- License: MIT License, Copyright (c) 2006-2025 GitHub, Inc.
  The full text is in the `LICENSE` file of the repository.
- Changes: the `.qhelp` documentation of the Python and Java security queries
  was converted to plain text, split into chunks and converted to embedding
  vectors.
- Note: this covers the query documentation in the repository only. The CodeQL
  CLI used to run scans is a separate product with its own terms
  (https://github.com/github/codeql-cli-binaries/blob/main/LICENSE.md).

## 4. Embedding model

- Vectors are computed with `nomic-embed-text` (Nomic AI), run locally
  through Ollama. See the model card for its license.

---

This file is a summary for attribution purposes and is not legal advice.
Check the original license texts before redistributing.
