# RAG News Generation Challenge

A distributed, high-quality, high-throughput article generation system that produces Markdown-based news stories about U.S. congressional bills using the Congress.gov API and Retrieval-Augmented Generation (RAG).

## 📋 Overview

This system generates comprehensive news articles for 10 specific congressional bills by:
- Fetching structured data from the Congress.gov API
- Answering 7 specific questions about each bill
- Using open-source LLMs (Llama) for intelligent summarization
- Distributing work across multiple workers via Kafka/Redpanda
- Generating well-structured Markdown articles with hyperlinks

## 🎯 Target Bills

1. **H.R.1** - House Bill
2. **H.R.5371** - House Bill
3. **H.R.5401** - House Bill
4. **S.2296** - Senate Bill
5. **S.24** - Senate Bill
6. **S.2882** - Senate Bill
7. **S.499** - Senate Bill
8. **S.Res.412** - Senate Resolution
9. **H.Res.353** - House Resolution
10. **H.R.1968** - House Bill

## 🔍 Required Questions

Each article answers the following seven questions:

1. What does this bill do? Where is it in the process?
2. What committees is this bill in?
3. Who is the sponsor?
4. Who cosponsored this bill? Are any of the cosponsors on the committee that the bill is in?
5. Have any hearings happened on the bill? If so, what were the findings?
6. Have any amendments been proposed on the bill? If so, who proposed them and what do they do?
7. Have any votes happened on the bill? If so, was it a party-line vote or a bipartisan one?

## 🏗️ Architecture

```
┌─────────────────────┐
│  Congress.gov API   │
│  - Bills            │
│  - Committees       │
│  - Members          │
│  - Amendments       │
│  - Votes            │
└──────────┬──────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│         Main Controller (Python)          │
│  - Orchestrates pipeline                  │
│  - Publishes tasks to Kafka               │
│  - Monitors progress                      │
│  - Exports final JSON                     │
└─────────────┬────────────────────────────┘
              │
              ▼
    ┌─────────────────┐
    │ Kafka/Redpanda  │
    │  Topics:        │
    │  - query.*      │
    │  - hyperlink.*  │
    │  - draft.*      │
    │  - error        │
    └────┬────────────┘
         │
         ├─────────────────────────────┐
         │                             │
         ▼                             ▼
┌──────────────────┐          ┌──────────────────┐
│ Question Workers │          │ Article Workers  │
│  (3 instances)   │          │  (2 instances)   │
│  - Fetch data    │          │  - Generate      │
│  - Answer Qs     │          │    articles      │
│  - Use LLM       │          │  - Add links     │
└──────────────────┘          └──────────────────┘
         │                             │
         └─────────────┬───────────────┘
                       ▼
              ┌─────────────────┐
              │  Ollama (LLM)   │
              │  - Llama 3.2    │
              │  - Local        │
              │  - Open-source  │
              └─────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │ SQLite Database │
              │  Task Tracking  │
              └─────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │ output/         │
              │  articles.json  │
              └─────────────────┘
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Congress.gov API key ([Get one here](https://api.congress.gov/))
- 8GB+ RAM (for LLM)
- 10GB+ disk space

### Setup

1. **Clone the repository:**
   ```bash
   cd /path/to/rag-news
   ```

2. **Get a Congress.gov API key:**
   - Visit https://api.congress.gov/
   - Sign up for a free API key

3. **Run the setup script:**
   ```bash
   chmod +x setup.sh run.sh
   ./setup.sh
   ```

### Running the Pipeline

**Option 1: Using the run script (recommended)**
```bash
./run.sh
```

**Option 2: Using docker-compose directly**
```bash
docker-compose up
```

The pipeline will:
1. Start Redpanda (Kafka broker)
2. Start Ollama (LLM service) and pull the model
3. Start 3 question workers
4. Start 2 article workers
5. Start 1 link-check worker
6. Start the main controller
7. Process all 10 bills
8. Generate `output/articles.json`

### Expected Runtime

- **Target:** Under 10 minutes for all 10 articles
- **Actual:** Varies based on:
  - API response times
  - LLM inference speed
  - Network conditions

## 📂 Project Structure

```
rag-news/
├── src/
│   ├── config.py                 # Configuration and constants
│   ├── controller.py             # Main orchestration script
│   ├── utils/
│   │   ├── congress_api.py       # Congress.gov API client
│   │   ├── kafka_utils.py        # Kafka producer/consumer
│   │   ├── state_store.py        # SQLite task tracking
│   │   └── logger.py             # Logging utilities
│   ├── llm/
│   │   └── ollama_client.py      # Ollama LLM integration
│   └── workers/
│       ├── question_worker.py    # Question answering
│       ├── link_check_worker.py  # URL validation
│       └── article_worker.py     # Article generation
├── tests/
│   └── test_smoke.py             # Smoke tests
├── output/
│   └── articles.json             # Generated articles
├── logs/
│   ├── controller.log
│   ├── question_worker.log
│   ├── article_worker.log
│   └── benchmark.log             # Performance metrics
├── docker-compose.yml            # Docker orchestration
├── Dockerfile                    # Container definition
├── requirements.txt              # Python dependencies
├── setup.sh                      # Setup script
├── run.sh                        # Run script
└── README.md                     # This file
```

## 🧪 Testing

Run the smoke tests:

```bash
pip install -r requirements.txt
python -m pytest tests/test_smoke.py -v
```

## 📊 Output Format

The system generates `output/articles.json` with the following schema:

```json
[
  {
    "bill_id": "hr1-118",
    "bill_title": "For the People Act of 2023",
    "sponsor_bioguide_id": "S001168",
    "bill_committee_ids": ["HSRU00", "HSGO00"],
    "article_content": "## For the People Act (H.R.1)\n\n[View Full Bill Text](https://www.congress.gov/bill/118th-congress/house-bill/1)\n\nThis bill, sponsored by [Rep. John Sarbanes](https://www.congress.gov/member/s001168), aims to..."
  }
]
```

Each article includes:
- Bill metadata (ID, title, sponsor, committees)
- Markdown-formatted content
- Working hyperlinks to Congress.gov
- Answers to all 7 required questions

## ⚙️ Configuration

Key configuration options in `src/config.py`:

- `TARGET_BILLS`: List of bills to process
- `REQUIRED_QUESTIONS`: Questions to answer
- `KAFKA_TOPICS`: Message queue topics
- `OLLAMA_MODEL`: LLM model to use (default: llama3.2:3b)

Environment variables:
- `CONGRESS_API_KEY`: Your API key (required)
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka connection (default: localhost:9092)
- `OLLAMA_BASE_URL`: Ollama API URL (default: http://localhost:11434)

## 🔧 Development

### Running Individual Components

**Start infrastructure only:**
```bash
docker-compose up -d redpanda ollama
```

**Run controller locally:**
```bash
export CONGRESS_API_KEY=your_key
export KAFKA_BOOTSTRAP_SERVERS=localhost:19092
python -m src.controller
```

**Run a worker locally:**
```bash
python -m src.workers.question_worker
```

### Monitoring

**View logs:**
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f controller
docker-compose logs -f question-worker-1
```

**Check Kafka topics:**
```bash
docker exec rag-news-redpanda rpk topic list
docker exec rag-news-redpanda rpk topic consume query.output
```

**Check database:**
```bash
sqlite3 task_tracking.db "SELECT * FROM tasks;"
sqlite3 task_tracking.db "SELECT * FROM articles;"
```

## 📈 Performance Optimization

This system is optimized for:

1. **Speed:**
   - Parallel workers (3 question workers, 2 article workers)
   - Data caching to reduce API calls
   - Asynchronous task processing via Kafka

2. **Accuracy:**
   - Low LLM temperature (0.2-0.4) for factual responses
   - Direct data extraction from Congress.gov
   - Link validation for all URLs

3. **Scalability:**
   - Horizontal scaling via more worker containers
   - Kafka for distributed task management
   - SQLite for lightweight state tracking

## 🎨 Key Features

- ✅ **Distributed Architecture:** Kafka-based task distribution
- ✅ **Open-Source LLM:** Llama 3.2 via Ollama
- ✅ **Robust API Client:** Retry logic and error handling
- ✅ **Task Tracking:** SQLite-based state management
- ✅ **Link Validation:** Ensures all URLs are valid
- ✅ **Docker Support:** Easy deployment and scaling
- ✅ **Comprehensive Logging:** Detailed logs for debugging
- ✅ **Benchmark Tracking:** Performance metrics

## 🐛 Troubleshooting

**API Key Issues:**
```bash
# Check if key is set
echo $CONGRESS_API_KEY

# Set it
export CONGRESS_API_KEY=your_key_here
```

**Ollama Model Not Found:**
```bash
# Pull the model manually
docker exec rag-news-ollama ollama pull llama3.2:3b

# Or use a different model
export OLLAMA_MODEL=llama2:7b
```

**Kafka Connection Issues:**
```bash
# Check if Redpanda is running
docker ps | grep redpanda

# Restart Redpanda
docker-compose restart redpanda
```

**Workers Not Processing:**
```bash
# Check worker logs
docker-compose logs question-worker-1

# Restart workers
docker-compose restart question-worker-1
```

## 📝 Approach: Optimizing for Speed and Accuracy

### Speed Optimization

1. **Parallel Processing:** Multiple workers process different bills/questions simultaneously
2. **Data Caching:** Bill data is fetched once and shared across question workers
3. **Kafka Distribution:** Asynchronous task processing avoids blocking
4. **Local LLM:** Ollama runs locally, eliminating network latency

### Accuracy Optimization

1. **Direct API Access:** All data comes from Congress.gov (no hallucinations)
2. **Low Temperature:** LLM temperature 0.2-0.4 ensures factual outputs
3. **Structured Prompts:** Clear, specific prompts guide LLM responses
4. **Link Validation:** All URLs are checked for validity (HTTP 200)

### Trade-offs

- **LLM Model Size:** Using 3B model for speed; larger models (7B+) would improve quality
- **Worker Count:** Balanced for local development; production could scale to 10+ workers
- **API Rate Limits:** Conservative retry logic to avoid hitting rate limits

## 📜 License

MIT License - See LICENSE file for details

## 👤 Author

**Arjun Hasnain**

Built for the RAG News Generation Challenge - A demonstration of distributed systems, RAG architecture, and LLM integration for automated news article generation.
---



