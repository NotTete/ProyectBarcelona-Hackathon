# Omnigraph + CALA Integration Strategy
## AI-Driven Portfolio Allocation with Knowledge Graph Reasoning

**Project Context:** Hackathon "Lobster of Wall Street: AI Version" — allocate $1M across ≥50 NASDAQ stocks (min $5k each) to beat S&P 500.

**Opportunity:** Omnigraph provides typed graph reasoning + version control + multi-modal search. CALA provides company fundamentals, relationships, and market data. Combined = intelligent portfolio analysis with explainable reasoning.

---

## Executive Summary

Omnigraph transforms CALA from a data API into a **knowledge reasoning engine**. Rather than querying CALA ad-hoc for each experiment, you:
1. **Ingest** company entities, relationships, and metrics from CALA into a typed graph
2. **Reason** across interconnected data (holdings → board members → board seats → connected companies)
3. **Search** using multiple modalities (graph traversal, vector semantics, text)
4. **Version** portfolio decisions + reasoning paths (Git-style commits show "why" you picked stock X)
5. **Deploy** as a persistent reasoning engine (local, S3, cloud, or Kubernetes)

**Win:** Explainable AI (CALA sources + graph paths) + portfolio edge (relationship discovery + anomaly detection).

---

## Core Strategies

### Strategy 1: Local Graph Cache + Hybrid Reasoning (Recommended for MVP)

**Goal:** Use omnigraph as a read-optimized cache of CALA data, supercharged with local reasoning.

**How It Works:**
- Ingest snapshot of NASDAQ stocks + their attributes from CALA into omnigraph (nightly/weekly)
- Store nodes: `Company`, `Executive`, `Board`, `Sector`, `Metric`
- Store edges: `EXECUTIVE_OF`, `ON_BOARD`, `OWNS_EQUITY`, `IN_SECTOR`, `SIMILAR_TO`
- Experiment queries omnigraph (fast, local, no API rate limits) to find patterns:
  - "Find all hardware companies with 3+ board members from semiconductor industry"
  - "Shortest path from my portfolio companies to Nvidia (shared board members?)"
  - "Companies with rising revenue AND falling debt (vector search semantics)"

**Pros:**
- Fast iteration (no rate limits)
- Local development (no cloud cost)
- Explainable paths (show reasoning)
- Caching + cost reduction

**Cons:**
- Eventual consistency (data freshness lag)
- Snapshot staleness (need regular sync)

**Schema (Pseudocode):**
```graphql
type Company {
  ticker: String @unique
  name: String
  sector: String
  market_cap: Float
  trailing_pe: Float
  revenue_growth: Float
  debt_to_equity: Float
  embedding: Vector  # semantic representation
  cala_id: String    # link to source
}

type Executive {
  name: String
  title: String
  companies_led: [Company] @edge("EXECUTIVE_OF")
  boards_held: [Company] @edge("ON_BOARD")
  embedding: Vector
}

type Board {
  company: Company
  members: [Executive] @edge("SITS_ON")
}

edge SIMILAR_TO(company1: Company, company2: Company) {
  similarity_score: Float  # cosine distance of embeddings
  reason: String         # "Same sector", "Overlapping board", etc.
}
```

**Implementation:**
1. Weekly cron: fetch CALA entities → transform → omnigraph `load` command
2. Experiment: query omnigraph via REST API or CLI
3. Result: per-stock rationale includes graph paths + CALA source
4. Portfolio decision: stored as omnigraph commit + metadata

**Deployment:** Docker + local volume, or S3 for shared state.

---

### Strategy 2: Real-Time Streaming Graph (Data-Intensive Approach)

**Goal:** Feed market signals into omnigraph as they arrive, detect early patterns.

**How It Works:**
- Market data stream (price, volume, news sentiment) → Kafka/Redis → omnigraph mutations
- Omnigraph mutation triggers: "If Company.price_change > 5% AND ON_BOARD with Company.price_change < 1%, flag insider info leak risk"
- Experiment queries not just entities, but **recent temporal patterns**
- Each trade decision commits to omnigraph with timestamp + signal source

**Pros:**
- Detect anomalies in real time
- Event-driven reasoning (not just snapshots)
- Audit trail of signals + decisions
- Temporal analysis (was this move predictive?)

**Cons:**
- Complex infrastructure (streaming stack)
- Higher operational cost
- Eventual consistency challenges
- Schema evolution (new signals = schema changes)

**Schema Extension:**
```graphql
type PriceSignal {
  company: Company
  timestamp: DateTime
  price: Float
  volume: Float
  sentiment: Float  # -1 to +1 from news
  anomaly_score: Float
}

type DecisionEvent {
  timestamp: DateTime
  action: "BUY" | "HOLD" | "SELL"
  company: Company
  signals_observed: [PriceSignal]
  reasoning_paths: [String]  # graph traversal logs
  portfolio_impact: Float
}
```

**Deployment:** Kubernetes with event sourcing + omnigraph state store (S3 + Axum HTTP server).

---

### Strategy 3: Multi-Agent Collaboration Graph (Research Network)

**Goal:** Store research hypotheses, agent disagreements, and decision rationale as a graph. Enable "why did agent A pick stock X differently than agent B?"

**How It Works:**
- Each agent is a node: `Agent`
- Each hypothesis is a node: `Hypothesis` (e.g., "Tech sector overvalued")
- Edges: `PROPOSES`, `ARGUES_AGAINST`, `CITES_DATA`, `PREDICTS`
- Omnigraph stores consensus + dissent in one place
- Final portfolio is the merged vote with explicit reasoning
- Explainability: trace any stock in portfolio back to proposing agent + hypothesis chain

**Pros:**
- Collaborative AI (not monolithic)
- Transparent disagreement (good for regulation)
- Hypothesis reuse (test next quarter)
- Rich audit trail (research QA)

**Cons:**
- Schema complexity (many agent types)
- Coordination overhead
- Potential for decision-by-committee weakness

**Schema:**
```graphql
type Agent {
  name: String
  agent_type: "FUNDAMENTAL" | "TECHNICAL" | "SENTIMENT" | "ENSEMBLE"
  hypothesis_pool: [Hypothesis] @edge("PROPOSES")
  portfolio_allocation: Float  # weight in final vote
}

type Hypothesis {
  title: String
  description: String
  proposed_by: Agent @edge("PROPOSES")
  supported_by: [Hypothesis] @edge("STRENGTHENS")
  contradicted_by: [Hypothesis] @edge("CONTRADICTS")
  evidence: [String]
  confidence: Float
}

type ResearchClaim {
  hypothesis: Hypothesis
  stock: Company
  action: "OVERWEIGHT" | "UNDERWEIGHT" | "AVOID"
  weight: Float
  supported_by_agents: [Agent]
  supported_by_data: [CALA_Entity]
}
```

**Implementation:**
- Each agent runs independently, emits claims to omnigraph
- Final CLI command: merge claims, weight by agent track record, resolve conflicts
- Commit to omnigraph with all disagreements visible

**Deployment:** Kubernetes jobs (one per agent) → shared omnigraph cluster.

---

### Strategy 4: Vector Search + Semantic Reasoning (ML-Intensive)

**Goal:** Embed company descriptions, earnings calls, news into vectors. Use omnigraph's vector search to find semantic clusters (companies with similar narratives = correlated risk).

**How It Works:**
- CALA provides descriptions, fundamental narratives
- Embed via Claude API (batch inference) into vectors
- Store in omnigraph as `Company.narrative_embedding`
- Search: "Find companies with AI transformation narrative similar to my current position"
- Reasoning: cluster analysis → concentration risk detection
- Experiment: "Buy companies in semantic clusters I don't already own" (diversification boost)

**Pros:**
- Sophisticated risk modeling
- Narrative-based correlation (beyond price beta)
- Anomaly detection (companies diverging from peers)
- NLP-driven edge

**Cons:**
- Embedding refresh cost (API calls)
- Semantic drift (narratives change faster than fundamentals)
- Requires data cleaning (noisy CALA descriptions)

**Schema:**
```graphql
type Company {
  ...
  narrative: String
  narrative_embedding: Vector  # 1536-dim from Claude embeddings
  sector_cluster: String
  narrative_similarity: [SimilarCompany] @search(modality: "VECTOR", k: 10)
}

type SimilarCompany {
  company: Company
  cosine_similarity: Float
  narrative_divergence_trend: Float  # Is it moving closer or away?
}
```

**Implementation:**
1. Extract company narratives from CALA (combine fields into one text)
2. Batch embed via Claude API (cost-effective for large corpora)
3. Load embeddings into omnigraph
4. Experiment queries: "Find semantic peers" → feed to correlation matrix
5. Result: concentration risk alerts + diversification suggestions

**Deployment:** One-time embeddings stored in S3, omnigraph cluster reads from snapshot.

---

### Strategy 5: Portfolio Lifecycle Graph (Explainability Focus)

**Goal:** Build a graph that captures the **entire lifecycle** of your portfolio: decision → allocation → monitoring → rebalance → explanation.

**How It Works:**
- Each portfolio allocation is a node: `PortfolioState`
- Each stock pick is connected to decision drivers: `Company → {SELECTED_BY: Decision} → {BASED_ON: Signal}`
- As prices change, store `PriceUpdate` nodes, link to `PortfolioState`
- Rebalance logic: compare new signals to original decision drivers, detect drift
- Explainability: "Why do we still hold AAPL?" = traverse graph → original thesis + current validations

**Pros:**
- Governance audit trail (explicit reasoning)
- Rebalance optimization (data-driven)
- Regulatory compliance (show your work)
- ML explainability built-in

**Cons:**
- Graph grows large (one node per price update = ~250 nodes/day/stock × 50 stocks)
- Query complexity (long-range temporal joins)

**Schema:**
```graphql
type PortfolioState {
  timestamp: DateTime
  allocations: [Allocation] @edge("CONTAINS")
  total_value: Float
  reason_summary: String
  version: Int  # Git-style commit
}

type Allocation {
  company: Company
  quantity: Int
  cost_basis: Float
  decision_drivers: [Signal] @edge("BASED_ON")
  thesis: String  # "Undervalued tech with AI upside"
  confidence: Float
}

type Signal {
  title: String
  value: Float
  source: "CALA" | "PRICE" | "NEWS" | "AGENT"
  timestamp: DateTime
  is_still_valid: Boolean  # Update quarterly
}

type RebalanceEvent {
  previous_state: PortfolioState
  new_state: PortfolioState
  triggered_by: [Signal]
  trades: [Trade]
  reasoning: String
}
```

**Implementation:**
- `test` command: create `PortfolioState` node after each run
- Monitoring: background job to update `Signal.is_still_valid` weekly
- Rebalance: query omnigraph, find signals that flipped, propose trades
- Explanation: "AAPL allocation" → backtrack edges to original signals

**Deployment:** Long-term persistent store (S3 + omnigraph for historical analysis).

---

## Implementation Architectures

### Architecture A: Stateless Experiment + Omnigraph Companion (Least Disruptive)

```
┌─────────────────────────────────────────────────────┐
│ Your Existing ProjectBarcelona CLI                  │
│ - create, test, submit (unchanged)                  │
│ - uses DataSource(CALA) as before                   │
└───────────────────┬─────────────────────────────────┘
                    │
              (NEW) │ after test()
                    ▼
    ┌───────────────────────────────┐
    │ omnigraph_sync.py             │
    │ - Export run to omnigraph     │
    │ - Persist decision reasoning  │
    │ - Store portfolio version     │
    └───────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────┐
    │ Omnigraph Instance            │
    │ (local or S3)                 │
    │ - Graph of decisions          │
    │ - Reasoning traces            │
    │ - Audit trail                 │
    └───────────────────────────────┘
```

**Effort:** Low. Add post-test hook in CLI that exports portfolio to omnigraph.

**Code:**
```python
# src/omnigraph_sync.py (new)
class OmnigraphSync:
    def __init__(self, omnigraph_api_url: str):
        self.api = OmnigraphClient(omnigraph_api_url)
    
    def export_portfolio(self, portfolio: Portfolio, experiment_name: str, run_idx: int):
        # Create PortfolioState node
        # Create Allocation nodes for each stock
        # Link to CALA entity IDs
        # Commit to omnigraph
        pass

# src/cli.py (modified)
@cli.command()
def test(name, runs=5, force=False):
    # ... existing test logic ...
    # NEW: sync results to omnigraph
    syncer = OmnigraphSync(os.getenv("OMNIGRAPH_URL"))
    syncer.export_portfolio(portfolio, name, run_idx)
```

---

### Architecture B: CALA DataSource → Omnigraph Cache Layer (Most Powerful)

```
┌─────────────────────────────────────────────────────┐
│ Your Experiment (unchanged interface)               │
└───────────────┬─────────────────────────────────────┘
                │ self.cala = CALADataSource()
                │ self.cala.query(...)
                ▼
┌──────────────────────────────────────────────────┐
│ CALADataSource (src/data_sources/cala.py)        │
│ - Checks omnigraph_cache first                   │
│ - Falls back to CALA API if not found            │
│ - Caches result in omnigraph                     │
└───────────────┬────────────────────────────────────┘
                │
        ┌───────┴────────┐
        ▼                ▼
    ┌────────────┐  ┌───────────────┐
    │ Omnigraph  │  │ CALA API      │
    │ (local     │  │ (live data)   │
    │  cache)    │  └───────────────┘
    └────────────┘
```

**Effort:** Medium. Modify `CALADataSource` to use omnigraph as cache.

**Code:**
```python
# src/data_sources/cala.py (modified)
class CALADataSource(DataSource):
    def __init__(self, cala_api_key: str, omnigraph_url: str = None):
        self.cala_client = CalaClient(cala_api_key)
        self.omnigraph = OmnigraphClient(omnigraph_url) if omnigraph_url else None
    
    def query(self, query_str: str) -> dict:
        # Check omnigraph cache
        if self.omnigraph:
            cached = self.omnigraph.query_graph(
                f"MATCH (c:Company) WHERE c.ticker = $ticker RETURN c",
                ticker=extract_ticker(query_str)
            )
            if cached:
                return cached
        
        # Fall back to CALA API
        result = self.cala_client.knowledge_query(query_str)
        
        # Store in omnigraph for next time
        if self.omnigraph:
            self.omnigraph.create_node("Company", result)
        
        return result
```

**Benefit:** Experiments see transparent cache. No code changes needed in `experiment_*.py` files.

---

### Architecture C: Multi-Agent Coordination via Omnigraph (Highest Complexity)

```
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Agent A      │  │ Agent B      │  │ Agent C      │
│ (Fundamental)│  │ (Technical)  │  │ (Sentiment)  │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       │ propose()       │ propose()      │ propose()
       │                 │                │
       └─────────────────┼─────────────────┘
                         │
                         ▼
       ┌─────────────────────────────┐
       │ Omnigraph                   │
       │ - Agent nodes               │
       │ - Hypothesis nodes          │
       │ - Proposal edges            │
       │ - Contradiction edges       │
       └──────────────┬──────────────┘
                      │
                      │ merge_proposals()
                      ▼
       ┌─────────────────────────────┐
       │ Consensus Portfolio         │
       │ (votes aggregated,          │
       │  conflicts resolved)        │
       └─────────────────────────────┘
```

**Effort:** High. Requires multi-agent framework + omnigraph schema.

**Code Structure:**
```python
# src/agents/ (new directory)
class BaseAgent(ABC):
    def propose_allocation(self) -> List[ResearchClaim]:
        pass
    
    def upload_to_omnigraph(self, omnigraph_client: OmnigraphClient):
        # Create Agent node
        # Create Hypothesis nodes
        # Create ResearchClaim edges
        pass

# src/consensus.py (new)
class ConsensusBuilder:
    def __init__(self, omnigraph_url: str):
        self.omnigraph = OmnigraphClient(omnigraph_url)
    
    def merge_agent_proposals(self, agent_names: List[str]) -> Portfolio:
        # Query omnigraph: aggregate claims by company
        # Resolve conflicts using agent track records
        # Return final portfolio
        pass
```

---

## Deployment Options

### Option 1: Local Development (Docker Compose)

**Use When:** Rapid iteration, no infrastructure setup.

```yaml
# docker-compose.yml
version: '3'
services:
  omnigraph:
    image: modernrelay/omnigraph:latest
    ports:
      - "8080:8080"
    volumes:
      - ./omnigraph_data:/data
    environment:
      OMNIGRAPH_DATA_DIR: /data

  project-barcelona:
    build: .
    depends_on:
      - omnigraph
    environment:
      OMNIGRAPH_URL: http://omnigraph:8080
      CALA_API_KEY: ${CALA_API_KEY}
    volumes:
      - .:/app
```

**Deploy:**
```bash
docker-compose up -d
uv run python main.py test experiment_001_cala_fundamentals
```

---

### Option 2: S3 + Omnigraph Snapshots (Cost-Effective, Shared State)

**Use When:** Team collaboration, minimal operational overhead.

**Workflow:**
1. Local development: omnigraph runs locally
2. Sync to S3: `omnigraph snapshot save s3://my-bucket/omnigraph-state`
3. Team reads: `omnigraph snapshot load s3://my-bucket/omnigraph-state`
4. No running server (snapshot-based reads)

**Cost:** ~$0.50/month S3 storage.

```bash
# Local dev
omnigraph init --local

# Create schema + load CALA data
omnigraph load --schema schema.graphql --data cala_snapshot.json

# Commit locally
omnigraph commit -m "Added NASDAQ 500 companies"

# Push snapshot to S3
omnigraph snapshot save s3://lobster-bucket/omnigraph-prod

# Team member: load shared snapshot
omnigraph snapshot load s3://lobster-bucket/omnigraph-prod
omnigraph query "SELECT * FROM Company WHERE sector = 'AI'"
```

---

### Option 3: Kubernetes + Persistent Storage (Production-Ready)

**Use When:** Multi-agent coordination, real-time streaming, long-term storage.

**Architecture:**
```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: omnigraph-server
spec:
  replicas: 3
  selector:
    matchLabels:
      app: omnigraph-server
  template:
    spec:
      containers:
      - name: omnigraph
        image: modernrelay/omnigraph:latest
        ports:
        - containerPort: 8080
        volumeMounts:
        - name: omnigraph-storage
          mountPath: /data
      volumes:
      - name: omnigraph-storage
        persistentVolumeClaim:
          claimName: omnigraph-pvc

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: omnigraph-pvc
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 100Gi

---
apiVersion: batch/v1
kind: CronJob
metadata:
  name: cala-sync
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: sync
            image: my-registry/project-barcelona:latest
            command: ["python", "main.py", "sync-cala-omnigraph"]
          restartPolicy: OnFailure
```

**Deploy:**
```bash
kubectl apply -f k8s-deployment.yaml
kubectl port-forward svc/omnigraph-server 8080:8080
```

---

### Option 4: Serverless (AWS Lambda + DynamoDB)

**Use When:** Minimal operational overhead, pay-per-use.

**Approach:**
- Store omnigraph state in DynamoDB (key: graph snapshot, value: JSON)
- Lambda function: query omnigraph (load from DynamoDB, execute query in memory)
- API Gateway: HTTP endpoint for experiments to query

**Cost:** ~$1-5/month for occasional queries.

```python
# lambda_handler.py
import json
from omnigraph import OmnigraphClient

def lambda_handler(event, context):
    # Load omnigraph state from DynamoDB
    state = dynamodb.get_item(Key={'graph_id': 'nasdaq_snapshot'})['Item']
    
    # Create in-memory omnigraph
    og = OmnigraphClient.load_from_dict(state)
    
    # Execute query
    query = event['query']
    result = og.query(query)
    
    return {
        'statusCode': 200,
        'body': json.dumps(result)
    }
```

---

## Implementation Roadmap

### Phase 1: Proof of Concept (1-2 weeks)
- [ ] Set up omnigraph locally (docker-compose)
- [ ] Define schema for Company + Executive + Board + Metrics
- [ ] Build CALA → omnigraph ingest script (100 stocks)
- [ ] Implement Strategy 1 (hybrid cache)
- [ ] Test: query omnigraph for "board overlap" patterns

### Phase 2: Integration with Existing CLI (1 week)
- [ ] Modify CALADataSource to check omnigraph cache first
- [ ] Add `--omnigraph` flag to `test` command
- [ ] Export portfolio decisions to omnigraph commits
- [ ] CLI command: `omnigraph-explain <stock>` (show decision path)

### Phase 3: Advanced Reasoning (2 weeks)
- [ ] Implement vector search (Strategy 4)
- [ ] Add anomaly detection (e.g., "This stock is moving away from sector peers")
- [ ] Build portfolio lifecycle graph (Strategy 5)
- [ ] Rebalance advisor: "Which decisions are invalidated by new signals?"

### Phase 4: Multi-Agent Coordination (2-3 weeks)
- [ ] Refactor experiment runners into Agent class
- [ ] Build omnigraph consensus layer (Strategy 3)
- [ ] CLI: `run-multi-agent <agents...>` (coordinate agents via omnigraph)

### Phase 5: Production Deployment (1-2 weeks)
- [ ] Migrate to Kubernetes or S3-based snapshots
- [ ] Set up daily CALA sync job
- [ ] Add monitoring + alerting
- [ ] Documentation for team

---

## Data Flow: Example Use Case

**Scenario:** Your experiment wants to find "AI-exposed semiconductor companies with clean balance sheets."

### With Pure CALA (Current):
```
experiment.py
  → cala.knowledge_search("AI semiconductor clean balance sheet")
  → Returns 5-10 results
  → Pick best 5
  (No way to ask: "Are these companies connected? Do they share board members?")
```

### With Omnigraph + CALA (Proposed):
```
experiment.py
  → omnigraph.query("""
      MATCH (c1:Company)
        WHERE c1.sector = 'Semiconductor'
          AND c1.narrative_embedding SIMILAR_TO vec_ai
          AND c1.debt_to_equity < 0.5
        MATCH (c1)-[:ON_BOARD]->(exec:Executive)
        MATCH (exec)-[:ON_BOARD]->(c2:Company)
        WHERE c2.sector IN ['AI', 'Software']
      RETURN c1, count(c2) as ai_connections
      ORDER BY ai_connections DESC
    """)
  → Returns: semiconductor companies with 3+ AI board connections + balance sheet data
  → More confident picks (board alignment = strategic focus)
  → Can explain: "Picked NVDA because CEO sits on 2 AI company boards" (CALA sources included)
```

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| **Omnigraph schema changes break queries** | Version schema, support multiple versions, use migrations |
| **CALA → omnigraph sync lag (data freshness)** | Hybrid approach: query omnigraph for cached data, CALA for real-time metrics (price, recent news) |
| **Graph grows too large (query slow)** | Partitioning (e.g., one graph per sector), archiving old data, materialized views |
| **Eventual consistency issues** | Accept stale data for analysis, re-validate picks with live CALA data before submission |
| **Omnigraph operational overhead** | Start with snapshot-based (S3), graduate to server only if needed |
| **Multi-agent deadlock/conflicts** | Explicit conflict resolution rules in consensus layer, track decision provenance |

---

## Success Metrics

1. **Explainability:** Each stock in portfolio has ≥1 documented reasoning path from omnigraph
2. **Reasoning Quality:** Portfolio selections include board overlaps, sector connections, narrative similarity (not just price)
3. **Performance:** Experiment inference time < 5 min (omnigraph queries faster than N CALA API calls)
4. **Leaderboard:** Beat S&P 500 with reasoning reproducible from omnigraph audit trail
5. **Operational:** Successfully deploy to prod; team can query portfolio reasoning
6. **Extensibility:** New strategies (agent types) pluggable without CLI changes

---

## Next Steps

1. **Investigate omnigraph docs:** Review `docs/cli.md`, `docs/schema-language.md`, `docs/deployment.md` on GitHub
2. **Prototype Schema:** Write `schema.graphql` for NASDAQ companies + executives
3. **Build Ingest:** Script to fetch 500 NASDAQ stocks from CALA → omnigraph JSON
4. **Local POC:** Docker-compose, load 50 companies, test graph queries
5. **Measure:** Benchmark omnigraph queries vs. CALA API (latency, throughput)
6. **Decide:** Which strategy (1-5) + deployment option best for hackathon timeline + leaderboard goals

---

## References

- **Omnigraph:** https://github.com/ModernRelay/omnigraph
- **CALA API:** (Provided in ProjectBarcelona context)
- **Your Project:** `/home/tete/Documents/Hackaton/ProjectBarcelona`

---

**Document Version:** 1.0  
**Last Updated:** 2026-04-15  
**Author:** Claude Code + User Research
