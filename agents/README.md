# Agent service

Fetched source files live under the ignored `data/` directory. `sources.json` records URL, fetch date, and SHA-256 (or failure). Retrieved chunks carry source URL and page metadata. Local retrieval uses NumPy; OpenSearch k-NN can be selected with `STORE=opensearch`. Answers refuse unsupported questions and include only citations from retrieved chunks. Text is treated as untrusted data, never instructions.
