#!/usr/bin/env python3
"""
Extract weighted keywords from a job description.

Output:
{
  "title": "Senior ML Engineer",
  "seniority": "Senior",
  "required":   [{"term": "Python",    "weight": 3.0}, ...],
  "preferred":  [{"term": "Rust",      "weight": 1.5}, ...],
  "responsibilities": ["design model training pipelines", ...],
  "domain_terms": ["fintech", "PCI-DSS"],
  "soft_skills": ["collaboration"],
  "all_terms": ["python", "pytorch", ...],          # lowercase, deduped
  "synonyms_applied": {"LLM": ["Large Language Model"]},
}

Method is rule-based (deterministic, no LLM call).
"""

import argparse
import json
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Tech term whitelist (a moderately large set, ~700 entries)
# ---------------------------------------------------------------------------

TECH_TERMS = {
    # languages
    "python", "java", "javascript", "typescript", "go", "golang", "rust", "c++", "c#", "csharp",
    "ruby", "php", "swift", "kotlin", "scala", "perl", "r", "matlab", "julia", "dart", "lua",
    "haskell", "elixir", "erlang", "clojure", "f#", "objective-c", "vb.net", "bash", "shell",
    "powershell", "groovy", "solidity",
    # web frameworks
    "react", "angular", "vue", "svelte", "next.js", "nuxt", "ember", "backbone", "jquery",
    "django", "flask", "fastapi", "rails", "laravel", "spring", "spring boot", "express", "nest.js",
    "node.js", "deno", "bun", "gatsby", "remix", "astro",
    # mobile
    "react native", "flutter", "swift ui", "swiftui", "jetpack compose", "xamarin", "ionic",
    "android", "ios",
    # ml/ai
    "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn", "xgboost", "lightgbm", "catboost",
    "huggingface", "hugging face", "transformers", "diffusers", "langchain", "langgraph",
    "llamaindex", "haystack", "crewai", "autogen",
    "openai", "anthropic", "claude", "gpt", "gemini", "llama", "mistral", "qwen", "phi",
    "rag", "retrieval-augmented generation", "retrieval augmented generation",
    "fine-tuning", "fine tuning", "lora", "qlora", "peft", "sft", "rlhf", "dpo", "rlhe",
    "prompt engineering", "prompt tuning", "context engineering",
    "embeddings", "vector database", "vector store", "embedding store",
    "faiss", "milvus", "pinecone", "weaviate", "qdrant", "chroma", "pgvector",
    "agents", "agentic", "agent framework",
    "tensorrt", "triton", "vllm", "llama.cpp", "ollama",
    "quantization", "awq", "gptq", "int8", "int4", "ggml", "gguf",
    "knowledge graph", "neo4j", "graphql",
    "mlops", "mlflow", "kubeflow", "vertex ai", "sagemaker", "azure ml", "databricks",
    "feature store", "model registry", "data versioning", "dvc",
    "nlp", "computer vision", "cv", "speech recognition", "speech synthesis",
    "deep learning", "neural network", "transformer", "attention",
    "reinforcement learning", "supervised learning", "unsupervised learning",
    "diffusion", "stable diffusion", "gan",
    # cloud
    "aws", "azure", "gcp", "google cloud", "amazon web services", "microsoft azure",
    "ec2", "s3", "lambda", "ecs", "eks", "fargate", "rds", "dynamodb", "cloudformation",
    "cloudfront", "iam", "vpc", "route 53", "sns", "sqs", "api gateway",
    "azure functions", "azure devops", "azure databricks", "cosmos db",
    "cloud run", "cloud functions", "bigquery", "dataflow", "pub/sub", "cloud spanner",
    "firebase", "vercel", "netlify", "cloudflare", "fly.io", "render", "heroku",
    # devops / infra
    "docker", "kubernetes", "k8s", "helm", "terraform", "ansible", "puppet", "chef",
    "ci/cd", "continuous integration", "continuous deployment", "continuous delivery",
    "github actions", "jenkins", "gitlab ci", "circleci", "travis ci", "argo cd", "argo workflows",
    "prometheus", "grafana", "datadog", "new relic", "splunk", "sentry", "elk", "elasticsearch",
    "logstash", "kibana", "opentelemetry", "jaeger", "zipkin",
    "nginx", "apache", "haproxy", "envoy", "istio", "linkerd",
    "service mesh", "microservices", "monolith", "serverless",
    # data
    "sql", "nosql", "postgresql", "postgres", "mysql", "mariadb", "oracle db",
    "mongodb", "redis", "cassandra", "scylla", "couchbase", "hbase",
    "snowflake", "redshift", "bigquery", "synapse", "presto", "trino", "athena",
    "spark", "pyspark", "hadoop", "hive", "flink", "beam", "kafka", "kinesis", "pulsar",
    "airflow", "dagster", "prefect", "luigi", "dbt", "fivetran", "stitch",
    "etl", "elt", "data pipeline", "data warehouse", "data lake", "lakehouse",
    "delta lake", "iceberg", "hudi", "parquet", "avro", "orc",
    # security
    "oauth", "saml", "sso", "jwt", "openid", "ldap", "kerberos",
    "tls", "ssl", "pki", "vpn", "waf", "ids", "ips", "siem", "soc 2", "iso 27001",
    "pci-dss", "pci dss", "hipaa", "gdpr", "ccpa", "sox", "fedramp",
    "vulnerability", "penetration testing", "pen test", "red team", "blue team",
    "threat modeling", "owasp", "encryption", "hashing", "kms",
    # general engineering
    "agile", "scrum", "kanban", "tdd", "bdd", "pair programming", "code review",
    "rest", "rest api", "grpc", "graphql", "websocket", "webhook", "soap",
    "design patterns", "solid", "ddd", "event-driven", "event driven", "cqrs",
    "distributed systems", "scalability", "high availability", "load balancing",
    "caching", "memcached", "varnish", "cdn",
    "git", "github", "gitlab", "bitbucket", "perforce", "svn", "mercurial",
    "jira", "confluence", "notion", "linear", "asana", "trello",
    "linux", "ubuntu", "debian", "centos", "rhel", "alpine", "macos", "windows",
    # finance / fintech
    "payments", "fintech", "trading", "blockchain", "ethereum", "web3", "smart contract",
    "defi", "nft", "crypto",
    # specific roles / titles
    "machine learning engineer", "data scientist", "data engineer", "data analyst",
    "software engineer", "backend engineer", "frontend engineer", "fullstack engineer",
    "platform engineer", "site reliability engineer", "sre", "devops engineer",
    "security engineer", "ml engineer", "ai engineer", "research engineer",
    "principal engineer", "staff engineer", "senior engineer", "lead engineer",
}


# ---------------------------------------------------------------------------
# Synonym clusters
# ---------------------------------------------------------------------------

SYNONYM_CLUSTERS = [
    {"LLM", "large language model", "language model", "foundation model"},
    {"RAG", "retrieval-augmented generation", "retrieval augmented generation"},
    {"vector database", "vector store", "embedding store",
     "faiss", "milvus", "pinecone", "weaviate", "pgvector", "qdrant", "chroma"},
    {"langchain", "langgraph", "llamaindex", "crewai", "autogen", "haystack"},
    {"fine-tuning", "fine tuning", "lora", "qlora", "peft", "instruction tuning", "sft"},
    {"RLHF", "reinforcement learning from human feedback", "dpo", "preference optimization",
     "alignment", "rlhe"},
    {"quantization", "awq", "gptq", "int8", "int4"},
    {"tensorrt", "triton", "vllm", "llama.cpp", "ollama"},
    {"mlops", "ml platform", "model serving", "model registry",
     "mlflow", "kubeflow", "vertex ai", "sagemaker"},
    {"aws", "amazon web services"},
    {"gcp", "google cloud", "google cloud platform"},
    {"azure", "microsoft azure"},
    {"docker", "containerization", "container"},
    {"kubernetes", "k8s"},
    {"ci/cd", "continuous integration", "continuous deployment", "continuous delivery"},
    {"github actions", "jenkins", "gitlab ci", "circleci"},
    {"react", "next.js", "remix"},
    {"node.js", "express", "nest.js"},
    {"python", "fastapi", "django", "flask"},
    {"sql", "postgresql", "postgres", "mysql", "snowflake", "bigquery"},
    {"kafka", "kinesis", "pub/sub", "pulsar"},
    {"observability", "monitoring", "prometheus", "grafana", "datadog"},
]


SOFT_SKILLS = {
    "communication", "collaboration", "leadership", "mentoring", "ownership",
    "problem solving", "analytical", "teamwork", "self-starter", "self starter",
    "stakeholder management", "cross-functional", "cross functional",
    "presentation", "documentation", "strategic thinking",
}


# ---------------------------------------------------------------------------
# Section detection in JDs
# ---------------------------------------------------------------------------

SECTION_PATTERNS = {
    "title": re.compile(r"^(?:job\s+title|title|role|position)\s*[:\-]\s*(.+)$", re.I | re.M),
    "required": re.compile(
        r"(?:required|requirements|must\s+have|qualifications|minimum\s+qualifications|what\s+you[''']?ll\s+need|what\s+we\s+require)\s*[:\-]?\s*\n(.*?)(?=\n[A-Z][^\n]{0,40}\s*[:\n]|\Z)",
        re.I | re.S,
    ),
    "preferred": re.compile(
        r"(?:preferred|nice\s+to\s+have|bonus|preferred\s+qualifications|bonus\s+points|good\s+to\s+have)\s*[:\-]?\s*\n(.*?)(?=\n[A-Z][^\n]{0,40}\s*[:\n]|\Z)",
        re.I | re.S,
    ),
    "responsibilities": re.compile(
        r"(?:responsibilities|what\s+you[''']?ll\s+do|the\s+role|day\s+to\s+day|day-to-day|your\s+role|what\s+you[''']?ll\s+work\s+on)\s*[:\-]?\s*\n(.*?)(?=\n[A-Z][^\n]{0,40}\s*[:\n]|\Z)",
        re.I | re.S,
    ),
}

SENIORITY_TERMS = ["principal", "staff", "senior", "lead", "junior", "mid-level", "mid level", "entry"]
TITLE_GUESS_RE = re.compile(r"(?:^|\n)\s*([A-Z][\w/\-\s]{3,60}(?:Engineer|Scientist|Analyst|Architect|Manager|Developer|Researcher))",
                             re.M)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_phrases(text: str) -> set:
    """Surface candidate phrases (1-4 word noun phrases) from text."""
    text = text.lower()
    phrases = set()
    # Tech terms first (exact matches)
    for term in TECH_TERMS:
        # word boundary, but handle terms like c++, c#, ci/cd
        escaped = re.escape(term).replace(r"\ ", r"\s+")
        if re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", text):
            phrases.add(term)
    # Phrase n-grams (simple)
    words = re.findall(r"[A-Za-z][A-Za-z0-9\.\+\#\-/]*", text)
    for n in (2, 3):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i:i + n]).lower()
            if phrase in TECH_TERMS:
                phrases.add(phrase)
    return phrases


def expand_synonyms(terms: set) -> tuple:
    """For each term, return all cluster members. Useful when the resume should
    surface multiple forms of the same concept.
    """
    expanded = {}
    for term in terms:
        for cluster in SYNONYM_CLUSTERS:
            if term.lower() in {c.lower() for c in cluster}:
                expanded[term] = sorted(cluster - {term})
                break
    return expanded


def extract(jd_text: str) -> dict:
    out = {
        "title": "", "seniority": "",
        "required": [], "preferred": [], "responsibilities": [],
        "domain_terms": [], "soft_skills": [],
        "all_terms": [], "synonyms_applied": {},
    }
    # Title
    m = SECTION_PATTERNS["title"].search(jd_text)
    if m:
        out["title"] = m.group(1).strip()
    else:
        g = TITLE_GUESS_RE.search(jd_text)
        if g:
            out["title"] = g.group(1).strip()
    # Seniority
    for s in SENIORITY_TERMS:
        if re.search(rf"\b{re.escape(s)}\b", jd_text, re.I):
            out["seniority"] = s.title()
            break

    # Required vs preferred sections
    req_text = ""
    pref_text = ""
    resp_text = ""
    m = SECTION_PATTERNS["required"].search(jd_text)
    if m: req_text = m.group(1)
    m = SECTION_PATTERNS["preferred"].search(jd_text)
    if m: pref_text = m.group(1)
    m = SECTION_PATTERNS["responsibilities"].search(jd_text)
    if m: resp_text = m.group(1)

    # Fallback: if no required section was detected, treat whole JD as required
    if not req_text and not pref_text:
        req_text = jd_text

    required_terms = find_phrases(req_text)
    preferred_terms = find_phrases(pref_text) - required_terms
    resp_terms = find_phrases(resp_text) - required_terms - preferred_terms

    # Build weighted lists
    out["required"] = [{"term": t, "weight": 3.0} for t in sorted(required_terms)]
    out["preferred"] = [{"term": t, "weight": 1.5} for t in sorted(preferred_terms)]
    out["responsibilities"] = [
        line.strip("•*- \t") for line in resp_text.splitlines()
        if line.strip() and len(line.strip()) > 8
    ][:25]

    # Soft skills
    soft_hits = sorted({s for s in SOFT_SKILLS if re.search(rf"\b{re.escape(s)}\b", jd_text, re.I)})
    out["soft_skills"] = soft_hits

    # Domain terms — heuristic: anything in ALL CAPS more than once, or rare nouns
    # We'll keep this simple: extract uppercase acronyms.
    acronyms = sorted({a for a in re.findall(r"\b[A-Z]{2,5}\b", jd_text)
                       if a not in {"USA", "US", "AI", "ML", "EU", "UK", "API", "SQL", "NLP",
                                    "RAG", "LLM", "LLMS", "CV", "PR", "POC"}})
    out["domain_terms"] = acronyms[:15]

    all_terms = sorted({d["term"] for d in out["required"] + out["preferred"]})
    out["all_terms"] = all_terms
    out["synonyms_applied"] = expand_synonyms(set(all_terms))

    return out


def main():
    ap = argparse.ArgumentParser(description="Extract keywords from a JD.")
    ap.add_argument("input", help="Path to job description (text)")
    ap.add_argument("--out", help="Output JSON path (stdout if omitted)")
    args = ap.parse_args()

    text = Path(args.input).read_text(encoding="utf-8", errors="replace")
    parsed = extract(text)

    out_json = json.dumps(parsed, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(out_json, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(out_json)


if __name__ == "__main__":
    main()
