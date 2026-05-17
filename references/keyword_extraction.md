# How JD keywords get extracted and weighted

The `extract_keywords.py` script reads a job description and produces a structured keyword bank that `tailor_resume.py` uses to rewrite the resume. This file explains the logic so you can debug it when matching is off.

## Keyword classes

Every JD keyword falls into one of these classes, weighted differently:

1. **Required hard skills** — explicit tech mentions in a Requirements / Must-have section. Weight = 3. Examples: "Python," "PyTorch," "Kubernetes," "5+ years of experience with distributed systems."
2. **Preferred / nice-to-have skills** — same kind of items but in a Preferred / Bonus section. Weight = 1.5.
3. **Role responsibilities** — verbs + objects in the Responsibilities section. Weight = 2. Examples: "design and implement model training pipelines," "drive technical roadmap."
4. **Title/seniority cue** — the role title itself + any modifier in the JD that signals seniority. Weight = 4 (highest). Examples: "Staff," "Principal," "Senior," "Lead."
5. **Domain terms** — words specific to the company's domain that aren't generic tech. Weight = 2. Examples: "fintech compliance," "PCI-DSS," "ad bidding," "voice cloning."
6. **Soft skills** — "collaboration," "communication," "ownership." Weight = 0.5. These rarely move ATS scores but do appear in human-review checklists.

## Extraction method

The script is deliberately rule-based, not LLM-based, so it's deterministic across runs.

1. **Section detection.** Split the JD into sections by heading patterns ("Requirements," "Qualifications," "Responsibilities," "About the role," etc.). Anything in a Requirements/Qualifications section gets weighted as hard skill.
2. **Noun-phrase extraction.** Pull out noun phrases of 1–4 words. Most ATS-relevant keywords are short noun phrases.
3. **Tech-term whitelist.** Cross-reference against a ~1500-term tech whitelist (frameworks, languages, tools, methods). Match → boost weight by 1.5.
4. **Title detection.** Look for the role title at the top of the JD. Capture seniority modifiers.
5. **Synonym clustering.** Group equivalents — "LLM" / "Large Language Model," "RAG" / "Retrieval-Augmented Generation," "TF" / "TensorFlow."

## Synonym clusters (the important ones for AI/ML/SWE roles)

When a JD uses one term in a cluster, the script treats them as a unit and the tailored resume can use any of them.

- **LLMs**: LLM, Large Language Model, language model, foundation model
- **RAG**: RAG, Retrieval-Augmented Generation, retrieval augmented, hybrid retrieval
- **Vector DBs**: vector database, vector store, embedding store, FAISS, Milvus, Pinecone, Weaviate, pgvector, Qdrant
- **Agent frameworks**: LangChain, LangGraph, LlamaIndex, CrewAI, AutoGen, Haystack
- **Fine-tuning**: fine-tune, fine-tuning, LoRA, QLoRA, PEFT, instruction tuning, SFT
- **RLHF / alignment**: RLHF, Reinforcement Learning from Human Feedback, DPO, RLHE, preference optimization, alignment
- **Inference optimization**: quantization, AWQ, GPTQ, INT8, INT4, paged KV cache, vLLM, TensorRT, Triton, llama.cpp
- **ML platform**: MLOps, ML platform, model serving, model registry, MLflow, Kubeflow, Vertex AI, SageMaker
- **Cloud**: AWS, Azure, GCP, Google Cloud, Amazon Web Services
- **Containers**: Docker, container, containerization, Kubernetes, k8s, K8s, OpenShift
- **CI/CD**: CI/CD, continuous integration, continuous deployment, GitHub Actions, Jenkins, GitLab CI, CircleCI, Azure DevOps
- **Languages**: Python, Java, Go, Golang, Rust, TypeScript, JavaScript, C++, C#, Kotlin, Swift, Ruby, Scala, R
- **Data**: SQL, NoSQL, PostgreSQL, MongoDB, Redis, Cassandra, DynamoDB, Snowflake, BigQuery, Redshift
- **Streaming**: Kafka, Kinesis, Pub/Sub, Pulsar, RabbitMQ
- **Frontend**: React, Next.js, Vue, Angular, Svelte
- **Mobile**: iOS, Android, Swift, Kotlin, React Native, Flutter

If a JD uses a cluster member, the tailored resume should use the same member as the JD (literal match scores best) AND optionally include the cluster's anchor term in parentheses for human readability.

## Match-report output

For each tailoring run, the script writes a `match_report.md` that looks like:

```
# Match Report — Anthropic / Senior ML Engineer

## Keyword coverage
- Total JD keywords: 47
- Matched in tailored resume: 41 (87%)
- Unmatched: 6 — [list]

## Top changes made
1. Bullet at Dell (line 23): "Built RAG pipelines" → "Built Retrieval-Augmented Generation (RAG) pipelines"
2. Skills section: moved PyTorch, LangChain, vLLM to the top
3. Added Technical Keywords line: ...

## Unmatched keywords (decide if you can honestly claim these)
- "5+ years in production Rust" — base resume has no Rust experience
- "Familiarity with formal verification" — base resume has no signal here
```

If unmatched count is high (>30% of keywords), the script prints a warning. That JD probably isn't a great fit for the user — consider skipping rather than forcing a tailor.

## Tuning the aggressiveness

The user's mode setting controls how much rewriting happens:

- `--mode honest`: only swap synonyms in existing bullets if the underlying experience is identical. No Keywords section. No skills reorder.
- `--mode balanced` (default for `tailor_resume.py`): synonym swaps + skills reorder + light summary tweak. No Keywords section.
- `--mode aggressive` (this skill's default): everything above + Keywords section + more substantial summary rewrite + bullets get rephrased to mirror JD verbs even when that means longer/less natural sentences.

Switch modes per role — the same user might want aggressive for a Fortune 500 Workday application and honest for a 30-person Series A.
