# AI Safety, Provenance & Privacy Design

1. **No Autonomous Clinical Decisions:** Neither the AI Health Passport nor the conversational AI Assistant diagnoses diseases, prescribes drugs, recommends dosage changes, or interprets lab changes as guaranteed improvement/deterioration.
2. **Source-Linked Evidence:** Every generated clinical statement attaches a `source_document_id`, document title, hospital, date, excerpt, and verification badge (`patient_reported`, `ai_extracted`, `clinician_verified`, or `lab_verified`).
3. **Strict Patient Isolation (Pre-Retrieval AuthZ):** Authorization and category-level consent filters execute *before* any document text, lab value, or medication is passed to summarization or RAG.
4. **Prompt-Injection Defense:** Uploaded documents are treated as untrusted data. Known injection patterns are detected, flagged on the document record, and quarantined before processing.
5. **External LLM Gate:** By default `AI_PROVIDER=mock` and `ALLOW_EXTERNAL_AI_FOR_PHI=false`. Real Gemini or OpenAI calls are never invoked with patient records unless explicitly enabled with appropriate legal agreements (DPAs/BAAs).
6. **Multilingual Support:** Supports English, Hindi (`hi`), and Telugu (`te`) with localized safety disclaimers.
