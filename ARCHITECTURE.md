# System Architecture

## Overview

The RAG News Generation System follows a distributed, event-driven architecture using Kafka for message passing and multiple worker types for parallel processing.

## Components

### 1. Main Controller

**File:** `src/controller.py`

**Responsibilities:**
- Initialize Kafka topics and system state
- Fetch bill data from Congress.gov API
- Create task messages for each bill/question pair
- Publish tasks to Kafka input topics
- Monitor task completion
- Trigger article generation
- Export final articles to JSON

**Flow:**
```
1. For each bill in TARGET_BILLS:
   a. Fetch complete bill data from Congress.gov
   b. Create 7 question tasks (one per question)
   c. Publish to query.input topic
   d. Wait for all questions to complete
   e. Collect answers
   f. Publish article generation task to draft.input
2. Wait for all articles to complete
3. Export to output/articles.json
```

### 2. Question Worker

**File:** `src/workers/question_worker.py`

**Instances:** 3 (for parallelism)

**Responsibilities:**
- Consume tasks from `query.input` topic
- Extract relevant data for specific question
- Use LLM to generate answer
- Save result to state store
- Publish to `query.output` topic

**Question Handling:**
- Q0: Bill purpose and status
- Q1: Committees
- Q2: Sponsor
- Q3: Cosponsors and committee membership
- Q4: Hearings
- Q5: Amendments
- Q6: Votes

### 3. Article Worker

**File:** `src/workers/article_worker.py`

**Instances:** 2 (for parallelism)

**Responsibilities:**
- Consume tasks from `draft.input` topic
- Collect all question answers
- Generate cohesive Markdown article using LLM
- Add hyperlinks to Congress.gov
- Save article to state store
- Publish to `draft.output` topic

**Article Structure:**
```markdown
## Bill Title (BILL_TYPE.NUMBER)

[View Full Bill Text](congress.gov link)

Introduction paragraph...

### Section 1
Content with [hyperlinks](urls)...

### Section 2
More content...
```

### 4. Link Check Worker

**File:** `src/workers/link_check_worker.py`

**Instances:** 1

**Responsibilities:**
- Consume tasks from `hyperlink.input` topic
- Extract Markdown links from text
- Validate each URL (HTTP 200 check)
- Report invalid links
- Publish to `hyperlink.output` topic

### 5. Congress.gov API Client

**File:** `src/utils/congress_api.py`

**Responsibilities:**
- Make authenticated requests to Congress.gov API
- Implement retry logic with exponential backoff
- Cache responses locally
- Handle rate limiting

**Key Methods:**
- `get_bill()` - Basic bill information
- `get_bill_actions()` - Legislative actions
- `get_bill_committees()` - Committee assignments
- `get_bill_cosponsors()` - Cosponsor list
- `get_bill_amendments()` - Amendments
- `search_hearings()` - Related hearings

### 6. LLM Client (Ollama)

**File:** `src/llm/ollama_client.py`

**Responsibilities:**
- Interface with local Ollama instance
- Generate text with configurable temperature
- Specialized methods for:
  - Question answering
  - Data summarization
  - Article generation
  - Hyperlink insertion

**Model:** Llama 3.2 (3B parameters)
- Fast inference
- Low memory footprint
- Suitable for factual tasks

### 7. State Store (SQLite)

**File:** `src/utils/state_store.py`

**Tables:**

**tasks:**
- `bill_id` - Bill identifier
- `question_id` - Question number (0-6)
- `task_type` - Type of task
- `status` - pending/completed/failed
- `result` - Task output
- `error` - Error message if failed

**articles:**
- `bill_id` - Bill identifier
- `bill_title` - Bill title
- `sponsor_bioguide_id` - Sponsor ID
- `bill_committee_ids` - JSON array of committee codes
- `article_content` - Markdown article

**errors:**
- `bill_id` - Bill identifier
- `error_message` - Error summary
- `error_details` - Full error details
- `created_at` - Timestamp

### 8. Kafka/Redpanda

**Message Broker**

**Topics:**
- `query.input` - Question tasks
- `query.output` - Question results
- `hyperlink.input` - Link check tasks
- `hyperlink.output` - Link check results
- `draft.input` - Article generation tasks
- `draft.output` - Generated articles
- `error.output` - Error messages

**Message Schema:**
```json
{
  "bill_id": "hr1-118",
  "question_id": 0,
  "task_type": "question",
  "payload": {
    "bill_info": {...},
    "bill_data": {...}
  }
}
```

## Data Flow

### Bill Processing Pipeline

```
1. Controller fetches bill data
   └─> Congress.gov API
   
2. Controller creates 7 question tasks
   └─> Kafka: query.input
   
3. Question Workers (3x) process tasks
   ├─> Extract relevant data
   ├─> LLM generates answer
   ├─> Save to state store
   └─> Kafka: query.output
   
4. Controller waits for all questions
   └─> State store: check completion
   
5. Controller triggers article generation
   └─> Kafka: draft.input
   
6. Article Worker generates article
   ├─> Collect answers
   ├─> LLM generates article
   ├─> Add hyperlinks
   ├─> Save to state store
   └─> Kafka: draft.output
   
7. Optional: Link validation
   ├─> Kafka: hyperlink.input
   ├─> Link Check Worker validates
   └─> Kafka: hyperlink.output
   
8. Controller exports articles
   └─> output/articles.json
```

## Scalability Considerations

### Horizontal Scaling

**Question Workers:**
- Can scale to 10+ instances
- Each processes different bills/questions
- Kafka consumer groups ensure no duplication

**Article Workers:**
- Can scale to 5+ instances
- Each generates different articles
- LLM is the bottleneck

**Link Check Workers:**
- Usually 1-2 instances sufficient
- Can scale if many links to validate

### Vertical Scaling

**LLM Service:**
- Larger models (7B, 13B) improve quality
- GPU acceleration for faster inference
- Multiple Ollama instances for parallelism

### Performance Targets

- **10 bills in < 10 minutes**
- Average ~60 seconds per bill
- Parallel processing of 3+ bills simultaneously

## Error Handling

### Retry Logic

**API Requests:**
- 3 retries with exponential backoff
- 2s, 4s, 8s delays
- Log all failures

**Task Processing:**
- Failed tasks logged to error topic
- State store tracks failures
- Manual retry possible

### Fault Tolerance

**Worker Crashes:**
- Kafka consumer groups handle rebalancing
- Uncommitted messages reprocessed
- State store prevents duplicate work

**API Failures:**
- Partial data still usable
- Questions answered with available data
- Missing data noted in article

## Monitoring

### Logs

- `logs/controller.log` - Main orchestration
- `logs/question_worker.log` - Question processing
- `logs/article_worker.log` - Article generation
- `logs/link_check_worker.log` - Link validation
- `logs/benchmark.log` - Performance metrics

### Metrics

- Tasks created vs completed
- Average processing time per bill
- LLM inference time
- API response time
- Error rate

### State Queries

```sql
-- Check progress
SELECT bill_id, COUNT(*) as completed
FROM tasks
WHERE status = 'completed'
GROUP BY bill_id;

-- Find errors
SELECT * FROM errors
ORDER BY created_at DESC;

-- Article count
SELECT COUNT(*) FROM articles;
```

## Security Considerations

### API Key Management

- Never commit API keys to repository
- Use environment variables
- Rotate keys periodically

### Network Security

- All services in private Docker network
- Only necessary ports exposed
- No external access to Kafka/database

### Data Privacy

- No PII collected
- All data from public Congress.gov
- Local processing only

## Technology Stack

- **Language:** Python 3.11
- **Message Broker:** Redpanda (Kafka-compatible)
- **LLM:** Ollama with Llama 3.2
- **Database:** SQLite
- **Containerization:** Docker + Docker Compose
- **API:** Congress.gov REST API

## Future Enhancements

1. **Vector Store:** Add FAISS/Chroma for semantic search
2. **Caching Layer:** Redis for API response caching
3. **Rate Limiting:** Better API rate limit handling
4. **Monitoring:** Prometheus + Grafana
5. **CI/CD:** Automated testing and deployment
6. **Web UI:** Real-time progress dashboard
7. **Multiple LLMs:** Support for different models
8. **RAG Enhancement:** Better context retrieval
9. **Quality Scoring:** Automated article quality metrics
10. **Fact Checking:** Cross-reference with other sources

