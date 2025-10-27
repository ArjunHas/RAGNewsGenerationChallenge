# Quick Start Guide

Get the RAG News Generation system running in 5 minutes.

## Prerequisites

- Docker Desktop installed and running
- Congress.gov API key

## Step-by-Step Setup

### 1. Get API Key (2 minutes)

1. Visit https://api.congress.gov/
2. Click "Sign Up for an API Key"
3. Fill out the form (takes 30 seconds)
4. Check your email for the API key
5. Copy the API key

### 2. Configure Environment (30 seconds)

```bash
# Export your API key
export CONGRESS_API_KEY=paste_your_key_here
```

### 3. Run the System (2 minutes)

```bash
# Navigate to project directory
cd /Users/301arjun/dev/rag-news

# Make scripts executable
chmod +x *.sh

# Run setup (first time only)
./setup.sh

# Start the pipeline
./run.sh
```

The system will:
1. ✅ Start Redpanda (Kafka broker)
2. ✅ Start Ollama and download Llama model (~2GB)
3. ✅ Start 6 worker containers
4. ✅ Process 10 bills
5. ✅ Generate articles

### 4. Check Results (30 seconds)

```bash
# View generated articles
cat output/articles.json

# View performance metrics
cat logs/benchmark.log

# Check processing logs
tail -f logs/controller.log
```

## Expected Output

```
output/articles.json - 10 news articles in JSON format
logs/benchmark.log   - Performance metrics
logs/*.log          - Detailed processing logs
```

## Troubleshooting

### Problem: "CONGRESS_API_KEY not set"
**Solution:**
```bash
export CONGRESS_API_KEY=your_key_here
```

### Problem: "Docker not running"
**Solution:**
1. Open Docker Desktop
2. Wait for it to start
3. Run `./run.sh` again

### Problem: "Ollama model download slow"
**Solution:**
- First run downloads ~2GB model
- Takes 5-10 minutes on average internet
- Subsequent runs use cached model

### Problem: "Workers not processing"
**Solution:**
```bash
# Check worker logs
docker-compose logs question-worker-1

# Restart if needed
docker-compose restart
```

## What's Happening?

```
Controller
    ↓
Fetches bill data from Congress.gov
    ↓
Creates tasks → Kafka
    ↓
Workers process in parallel
    ↓
Generates articles with LLM
    ↓
Saves to output/articles.json
```

## Performance Expectations

- **Target:** 10 bills in < 10 minutes
- **Typical:** 8-12 minutes on laptop
- **Fast:** 5-8 minutes on desktop with GPU

## Next Steps

1. **View articles:** Open `output/articles.json`
2. **Check logs:** Browse `logs/` directory
3. **Run tests:** `python -m pytest tests/ -v`
4. **Scale workers:** Edit `docker-compose.yml` to add more workers
5. **Customize:** Edit `src/config.py` to change bills or questions

## Stopping the System

```bash
./stop.sh
```

Or:

```bash
docker-compose down
```

## Common Commands

```bash
# View all logs
docker-compose logs -f

# View specific worker
docker-compose logs -f question-worker-1

# Restart a service
docker-compose restart controller

# Clean everything
docker-compose down -v
rm -f task_tracking.db
rm -f output/articles.json
```

## Getting Help

1. Check `logs/controller.log` for errors
2. Verify API key is set: `echo $CONGRESS_API_KEY`
3. Check Docker is running: `docker ps`
4. Review `ARCHITECTURE.md` for system details
5. Run tests: `python -m pytest tests/ -v`

## System Requirements

- **RAM:** 8GB minimum, 16GB recommended
- **Disk:** 10GB free space
- **CPU:** 4+ cores recommended
- **Network:** Stable internet for API calls

## Production Deployment

For production use:

1. Use proper secrets management (not env vars)
2. Add monitoring (Prometheus/Grafana)
3. Scale workers based on load
4. Use external Kafka cluster
5. Add rate limiting for API
6. Implement caching layer (Redis)
7. Add authentication/authorization

See `ARCHITECTURE.md` for details.

---

**Questions?** Check the full `README.md` or `ARCHITECTURE.md`

