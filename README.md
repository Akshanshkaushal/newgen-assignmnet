# Scalable Data Processing API

This project keeps the assignment simple and interview-friendly:

- **Assignment 1:** join large CSV files without loading them fully into memory.
- **Assignment 2:** expose the join through FastAPI and run it in the background.

## Folder Structure

```text
src/
  assignment1/
    csv_utils.py       # Shared CSV helpers
    hash_join.py       # Approach 1: partitioned hash join
    sort_merge_join.py # Approach 2: external sort-merge join
  assignment2/
    main.py            # FastAPI routes
    runner.py          # Runs joins in background
    job_store.py       # Simple JSON job tracking
    celery_worker.py   # Celery + Redis worker
    schemas.py         # Request models
scripts/
  generate_data.py     # Provided-style data generator
data/
  input/
  output/
  tmp/
```

## Generate Input Files

To generate the full assignment scale datasets (~500MB each):

```powershell
python scripts/generate_data.py
```

Files generated:

```text
data/input/users.csv
data/input/transactions.csv
```

## Run with Docker

```powershell
docker compose up --build
```

Open:

```text
http://localhost:8000/docs
```

## Trigger Join

Use this Swagger body:

```json
{
  "users_csv": "input/users.csv",
  "transactions_csv": "input/transactions.csv",
  "output_csv": "output/result.csv",
  "join_key": "user_id",
  "algorithm": "hash",
  "backend": "background"
}
```

Response:

```json
{
  "job_id": "...",
  "status": "pending",
  "status_url": "/job/..."
}
```

Poll:

```powershell
curl http://localhost:8000/job/YOUR_JOB_ID
```

View output:

```powershell
Get-Content .\data\output\result.csv -TotalCount 10
```

## ⚠️ The Constraint (Crucial): 256MB RAM Limit

A core requirement of this assignment is that the system must process datasets (~500MB each) **without crashing a server that has only 256MB of RAM**. You cannot load both datasets fully into memory using `pandas.merge()` or `.read_csv()`.

To achieve this, we avoid reading entire files into RAM at once. Instead, we use chunking, streaming IO, and temporary disk storage. By breaking the 500MB files down into manageable pieces, we guarantee that the memory footprint at any given time remains strictly under 256MB.

## Data Processing Flow & Approaches

### Approach 1: Partitioned Hash Join (Data Chunking via Hashing)

**Why we used this:** Standard hash joins load an entire dataset into memory to create a fast lookup table. This fails when the dataset (500MB) exceeds RAM (256MB). We solve this by splitting both files into smaller "partitions" that *do* fit in memory.

**How it works (The Flow):**
1. **Partitioning:** We read `users.csv` line-by-line (streaming) and hash each `user_id`. Based on the hash, we append the row to one of 64 temporary partition files on disk (e.g., `users_0.csv` ... `users_63.csv`). We do the exactly same for `transactions.csv`.
2. **Chunked Alignment:** Since both files used the same hashing logic, all transactions for a specific user are guaranteed to end up in the exact same partition number as the user.
3. **In-Memory Join:** We process the partitions one pair at a time (e.g., `users_0.csv` and `transactions_0.csv`). We load `users_0.csv` into memory (which is now `500MB / 64 partitions = ~7.8MB`, well under our 256MB limit). Then we stream `transactions_0.csv` line-by-line, instantly finding matches in our 7.8MB dictionary and writing results to the final `result.csv`.
4. **Cleanup:** Temporary files are deleted.

**Pros:** Fast, close to linear time. Good default when data keys are evenly distributed.
**Cons:** Can suffer from memory issues if there is heavy data skew (e.g., if one user has millions of transactions, that single partition might still blow up the RAM limit).

### Approach 2: External Sort-Merge Join (Data Chunking via Sorting)

**Why we used this:** If the data is heavily skewed, a Partitioned Hash Join might still exceed the RAM limit. An External Sort-Merge Join guarantees a strictly bounded memory footprint regardless of data skew, because it only ever holds a tiny buffer in memory at a time.

**How it works (The Flow):**
1. **Chunked Sorting:** We read `users.csv` in small chunks of 50,000 rows. We sort this tiny chunk in memory and write it out as a temporary sorted "run" file (e.g., `user_run_1.csv`). We repeat this until the whole file is processed into sorted chunks. We do the same for `transactions.csv`.
2. **N-Way Merge:** We use a min-heap to stream the first row of all sorted chunks simultaneously. This allows us to merge the chunks and output two completely sorted streams (`users_sorted.csv` and `transactions_sorted.csv`) without holding more than 1 row per chunk in memory.
3. **Merge Join:** We open both sorted files and read them line-by-line. Since they are sorted, we can just "zip" them together. If a `user_id` matches, we join and write to `result.csv`. If one ID is smaller, we simply advance that file's pointer. We only ever hold the current row in memory.

**Pros:** Extremely memory-safe. Guarantees it will never exceed the 256MB limit regardless of how skewed or messy the data is.
**Cons:** Slower than hash joining due to the overhead of sorting chunks and doing multiple disk I/O passes.

## Two Background Approaches

### 1. FastAPI BackgroundTasks

Pros:
- Very simple.
- No Redis required.
- Best for assignment demo or MVP.

Cons:
- Job runs inside the API process.
- If the API process dies, the job dies.
- Not ideal for heavy production workloads.

### 2. Celery + Redis

Pros:
- API returns immediately and worker processes the job separately.
- More reliable for long-running jobs.
- Workers can be scaled independently.

Cons:
- Requires Redis.
- More moving parts than BackgroundTasks.

## Assignment Notes

The join code never uses `pandas.merge()` and never reads the full CSV into memory. It streams
rows, writes temporary partition/sorted files, and produces an inner join result.
