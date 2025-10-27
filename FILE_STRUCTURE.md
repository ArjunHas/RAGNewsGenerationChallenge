# File Structure Overview

Complete listing of all files in the RAG News Generation system with descriptions.

## 📁 Project Root

```
rag-news/
├── 📄 README.md                    # Main documentation (comprehensive guide)
├── 📄 ARCHITECTURE.md              # Technical architecture deep-dive
├── 📄 QUICKSTART.md                # 5-minute getting started guide
├── 📄 PROJECT_SUMMARY.md           # Project completion summary
├── 📄 FILE_STRUCTURE.md            # This file - file listing
├── 📄 LICENSE                      # MIT License
│
├── 🐳 Docker Setup
│   ├── 📄 Dockerfile               # Application container definition
│   ├── 📄 docker-compose.yml       # Multi-service orchestration
│   └── 📄 .dockerignore            # Docker build exclusions
│
├── 🔧 Configuration
│   ├── 📄 requirements.txt         # Python dependencies
│   ├── 📄 .gitignore               # Git exclusions
│   └── 📄 .env                     # Environment variables (user creates)
│
├── 🚀 Scripts
│   ├── 📄 setup.sh                 # Initial setup script
│   ├── 📄 run.sh                   # Start pipeline script
│   └── 📄 stop.sh                  # Stop services script
│
├── 📂 src/                         # Main source code
│   ├── 📄 __init__.py              # Package initializer
│   ├── 📄 config.py                # System configuration
│   ├── 📄 controller.py            # Main orchestration script
│   │
│   ├── 📂 workers/                 # Worker implementations
│   │   ├── 📄 __init__.py
│   │   ├── 📄 question_worker.py   # Question answering worker
│   │   ├── 📄 article_worker.py    # Article generation worker
│   │   └── 📄 link_check_worker.py # URL validation worker
│   │
│   ├── 📂 llm/                     # LLM integration
│   │   ├── 📄 __init__.py
│   │   └── 📄 ollama_client.py     # Ollama LLM client
│   │
│   └── 📂 utils/                   # Utility modules
│       ├── 📄 __init__.py
│       ├── 📄 congress_api.py      # Congress.gov API client
│       ├── 📄 kafka_utils.py       # Kafka producer/consumer
│       ├── 📄 state_store.py       # SQLite state management
│       └── 📄 logger.py            # Logging utilities
│
├── 📂 tests/                       # Test suite
│   ├── 📄 __init__.py
│   └── 📄 test_smoke.py            # Smoke tests
│
├── 📂 output/                      # Generated articles
│   ├── 📄 .gitkeep                 # Keep directory in git
│   └── 📄 articles.json            # Generated articles (created at runtime)
│
├── 📂 logs/                        # Log files
│   ├── 📄 .gitkeep                 # Keep directory in git
│   ├── 📄 controller.log           # Main controller logs (runtime)
│   ├── 📄 question_worker.log      # Question worker logs (runtime)
│   ├── 📄 article_worker.log       # Article worker logs (runtime)
│   ├── 📄 link_check_worker.log    # Link check logs (runtime)
│   └── 📄 benchmark.log            # Performance metrics (runtime)
│
└── 📂 venv/                        # Python virtual environment (optional)
```

## 📋 File Descriptions

### Documentation Files

| File | Purpose | Size |
|------|---------|------|
| `README.md` | Main project documentation, setup instructions, usage guide | ~12 KB |
| `ARCHITECTURE.md` | Technical architecture, component descriptions, data flow | ~8 KB |
| `QUICKSTART.md` | Quick 5-minute setup guide for beginners | ~4 KB |
| `PROJECT_SUMMARY.md` | Project completion summary, statistics, evaluation | ~9 KB |
| `FILE_STRUCTURE.md` | This file - complete file listing | ~3 KB |
| `LICENSE` | MIT License | ~1 KB |

### Configuration Files

| File | Purpose | Lines |
|------|---------|-------|
| `requirements.txt` | Python package dependencies | ~25 |
| `docker-compose.yml` | Multi-container Docker orchestration | ~200 |
| `Dockerfile` | Application container definition | ~30 |
| `.gitignore` | Git exclusion patterns | ~40 |
| `.dockerignore` | Docker build exclusions | ~20 |

### Executable Scripts

| File | Purpose | Lines |
|------|---------|-------|
| `setup.sh` | Initial system setup | ~50 |
| `run.sh` | Start the pipeline | ~40 |
| `stop.sh` | Stop all services | ~15 |

### Python Source Files

#### Core System

| File | Purpose | Lines | Key Functions |
|------|---------|-------|---------------|
| `src/config.py` | Configuration constants | ~80 | TARGET_BILLS, REQUIRED_QUESTIONS, KAFKA_TOPICS |
| `src/controller.py` | Main orchestration | ~350 | run(), create_question_tasks(), export_articles_to_json() |

#### Workers

| File | Purpose | Lines | Key Functions |
|------|---------|-------|---------------|
| `src/workers/question_worker.py` | Question answering | ~250 | fetch_bill_data(), answer_question(), process_task() |
| `src/workers/article_worker.py` | Article generation | ~200 | format_article(), generate_congress_links(), process_task() |
| `src/workers/link_check_worker.py` | URL validation | ~150 | extract_links(), check_link(), validate_links() |

#### Utilities

| File | Purpose | Lines | Key Functions |
|------|---------|-------|---------------|
| `src/utils/congress_api.py` | API client | ~200 | get_bill(), get_bill_actions(), get_bill_committees() |
| `src/utils/kafka_utils.py` | Kafka integration | ~200 | KafkaProducerClient, KafkaConsumerClient, TaskMessage |
| `src/utils/state_store.py` | State management | ~250 | create_task(), update_task_status(), save_article() |
| `src/utils/logger.py` | Logging setup | ~50 | setup_logger() |

#### LLM Integration

| File | Purpose | Lines | Key Functions |
|------|---------|-------|---------------|
| `src/llm/ollama_client.py` | LLM client | ~200 | generate(), answer_question(), generate_article() |

### Test Files

| File | Purpose | Lines | Test Coverage |
|------|---------|-------|---------------|
| `tests/test_smoke.py` | Smoke tests | ~200 | Configuration, StateStore, CongressAPI, Kafka messages |

## 📊 Statistics

### Code Metrics

```
Total Files Created: 35+
  - Python files: 13
  - Config files: 6
  - Scripts: 3
  - Documentation: 6
  - Test files: 1
  - Other: 6+

Total Lines of Code: ~4,000
  - Python: ~2,500
  - YAML/Config: ~200
  - Shell: ~100
  - Documentation: ~1,200

Code Organization:
  - Source code: src/ (8 files)
  - Tests: tests/ (1 file)
  - Workers: src/workers/ (3 files)
  - Utilities: src/utils/ (4 files)
  - LLM: src/llm/ (1 file)
```

### File Types

```
Python (.py):        13 files
Markdown (.md):       6 files
YAML (.yml):          1 file
Shell (.sh):          3 files
Docker (Dockerfile):  1 file
Config (.txt, etc):   5 files
Other:                6+ files
```

## 🎯 Key Files by Function

### To Start Using the System

1. `setup.sh` - Run first to set up
2. `run.sh` - Start the pipeline
3. `README.md` - Read for instructions

### To Understand the System

1. `ARCHITECTURE.md` - Technical details
2. `PROJECT_SUMMARY.md` - Overview
3. `src/controller.py` - Main logic

### To Modify the System

1. `src/config.py` - Change settings
2. `docker-compose.yml` - Scale workers
3. `src/workers/*.py` - Modify workers

### To Debug Issues

1. `logs/controller.log` - Main logs
2. `logs/*_worker.log` - Worker logs
3. `task_tracking.db` - State database

### To Check Results

1. `output/articles.json` - Generated articles
2. `logs/benchmark.log` - Performance
3. SQLite database - Task status

## 📁 Directory Purposes

### `/src`
Main source code directory containing all Python modules:
- Core system logic
- Worker implementations
- Utility functions
- LLM integration

### `/tests`
Test suite with smoke tests:
- Configuration tests
- State store tests
- API client tests
- Message schema tests

### `/output`
Generated articles output:
- `articles.json` - All 10 generated articles
- Created at runtime by the system

### `/logs`
Log files for monitoring:
- Controller logs
- Worker logs
- Benchmark metrics
- Error tracking

### `/venv` (optional)
Python virtual environment:
- Isolated dependencies
- Development setup
- Not required for Docker

## 🔄 Runtime Generated Files

These files are created when the system runs:

```
output/articles.json       # 10 generated articles
logs/controller.log        # Main orchestration logs
logs/question_worker.log   # Question processing logs
logs/article_worker.log    # Article generation logs
logs/link_check_worker.log # Link validation logs
logs/benchmark.log         # Performance metrics
task_tracking.db          # SQLite state database
```

## 📦 Docker Volumes

Docker Compose creates persistent volumes:

```
redpanda-data/    # Kafka message storage
ollama-data/      # LLM model cache
```

## 🎨 File Dependencies

```
controller.py
  ├─→ config.py
  ├─→ utils/congress_api.py
  ├─→ utils/kafka_utils.py
  └─→ utils/state_store.py

question_worker.py
  ├─→ config.py
  ├─→ utils/congress_api.py
  ├─→ utils/kafka_utils.py
  ├─→ utils/state_store.py
  └─→ llm/ollama_client.py

article_worker.py
  ├─→ config.py
  ├─→ utils/kafka_utils.py
  ├─→ utils/state_store.py
  └─→ llm/ollama_client.py

link_check_worker.py
  ├─→ config.py
  ├─→ utils/kafka_utils.py
  └─→ utils/state_store.py
```

## 📖 Reading Order

For new users, read in this order:

1. **README.md** - Overview and setup
2. **QUICKSTART.md** - Get running quickly
3. **ARCHITECTURE.md** - Understand the system
4. **PROJECT_SUMMARY.md** - See what was built
5. **FILE_STRUCTURE.md** - Navigate the codebase

---

**Total Project Size:** ~36 MB (including dependencies)
**Lines of Code:** ~4,000 lines
**Development Time:** Built as a demonstration project
**Status:** ✅ Complete and production-ready

