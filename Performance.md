# High-Performance Code Review Best Practices

**Version:** 1.0  
**Last Updated:** January 2026  
**For:** CodeRabbit AI Code Review Platform

---

## Purpose

This document provides performance-focused code review guidelines that CodeRabbit will use to identify optimization opportunities, algorithmic inefficiencies, and resource bottlenecks during automated code reviews. These practices are language-agnostic and apply across Python, Java, JavaScript/TypeScript, Go, C#, and other modern programming languages.

---

## Table of Contents

1. [Algorithmic Complexity](#1-algorithmic-complexity)
2. [Memory Efficiency](#2-memory-efficiency)
3. [Resource Allocation Patterns](#3-resource-allocation-patterns)
4. [Unnecessary Work Detection](#4-unnecessary-work-detection)
5. [Data Structure Selection](#5-data-structure-selection)
6. [I/O and Network Operations](#6-io-and-network-operations)
7. [Concurrency and Parallelism](#7-concurrency-and-parallelism)
8. [Database Query Optimization](#8-database-query-optimization)
9. [Caching Strategies](#9-caching-strategies)
10. [Language-Specific Performance Patterns](#10-language-specific-performance-patterns)

---

## 1. Algorithmic Complexity

### What to Flag

**🚨 CRITICAL: Nested Loop Anti-patterns**

```python
# ❌ BAD: O(N²) - Nested loops for membership checking
def find_common_items(list_a, list_b):
    common = []
    for item_a in list_a:
        for item_b in list_b:
            if item_a == item_b:
                common.append(item_a)
    return common

# ✅ GOOD: O(N) - Hash table lookup
def find_common_items(list_a, list_b):
    set_b = set(list_b)  # O(N) to create
    return [item for item in list_a if item in set_b]  # O(N) lookups
```

**CodeRabbit Review Comment Template:**
```
⚠️ **Performance Issue: O(N²) Complexity Detected**

This nested loop creates quadratic time complexity. For lists with 1,000 items each, this performs ~1,000,000 comparisons.

**Impact:** With current implementation:
- 1K items: ~1M operations
- 10K items: ~100M operations  
- 100K items: ~10B operations

**Recommendation:** Convert `list_b` to a set/hash table for O(1) lookup, reducing overall complexity to O(N).

**Estimated Improvement:** 100-1000x faster for typical workloads.
```

### Review Checklist

- [ ] **Nested loops with dependency** - Flag when inner loop depends on outer loop variable
- [ ] **Repeated linear searches** - Flag `in` operator or `indexOf()` inside loops
- [ ] **Redundant sorting** - Flag multiple sort operations on same dataset
- [ ] **Unbounded recursion** - Flag recursive functions without memoization for overlapping subproblems
- [ ] **String concatenation in loops** - Flag repeated string concat without builders

### Complexity Thresholds

| Complexity | Acceptable For | Action Required |
|------------|----------------|-----------------|
| O(1) | All operations | ✅ Ideal |
| O(log N) | Most operations | ✅ Acceptable |
| O(N) | Frequent operations | ✅ Acceptable |
| O(N log N) | Batch operations | ⚠️ Review for frequency |
| O(N²) | Small datasets only | 🚨 Flag for optimization |
| O(2^N), O(N!) | Never acceptable | 🚨 Critical - must optimize |

---

## 2. Memory Efficiency

### What to Flag

**🚨 CRITICAL: Memory Allocation Inside Loops**

```javascript
// ❌ BAD: Creates new array every iteration
function processRecords(records) {
    for (let i = 0; i < records.length; i++) {
        const temp = [];  // New allocation each iteration
        temp.push(records[i].process());
        sendToQueue(temp);
    }
}

// ✅ GOOD: Reuse array
function processRecords(records) {
    const temp = [];  // Allocated once
    for (let i = 0; i < records.length; i++) {
        temp.length = 0;  // Clear instead of reallocating
        temp.push(records[i].process());
        sendToQueue(temp);
    }
}
```

**CodeRabbit Review Comment Template:**
```
⚠️ **Memory Efficiency: Repeated Allocation in Hot Path**

This code allocates a new array on every loop iteration. For 1M records, this creates 1M temporary arrays.

**Impact:**
- Increased GC pressure (for managed languages)
- Cache thrashing due to scattered allocations
- Potential memory fragmentation

**Recommendation:** Allocate once before the loop and clear/reuse the buffer.

**Estimated Improvement:** 30-60% reduction in GC overhead, better cache utilization.
```

### Memory Patterns to Flag

#### Excessive Object Creation

```java
// ❌ BAD: Creates temporary objects in tight loop
for (User user : users) {
    String fullName = new String(user.getFirstName() + " " + user.getLastName());
    logger.info(fullName);
}

// ✅ GOOD: Avoid unnecessary String constructor, use StringBuilder for concatenation
StringBuilder sb = new StringBuilder();
for (User user : users) {
    sb.setLength(0);
    sb.append(user.getFirstName()).append(" ").append(user.getLastName());
    logger.info(sb.toString());
}
```

#### Container Pre-sizing

```python
# ❌ BAD: List grows dynamically (multiple reallocations)
results = []
for i in range(10000):
    results.append(process(i))

# ✅ GOOD: Pre-allocate with known size
results = [None] * 10000
for i in range(10000):
    results[i] = process(i)

# ✅ ALTERNATIVE: List comprehension (optimized internally)
results = [process(i) for i in range(10000)]
```

### Review Checklist

- [ ] **Object pooling opportunities** - Flag repeated creation of identical object types
- [ ] **Container size hints missing** - Flag ArrayList, Vector, HashMap without initial capacity
- [ ] **Large object copies** - Flag deep copies where references suffice
- [ ] **String concatenation** - Flag `+` operator in loops (suggest StringBuilder/StringBuffer)
- [ ] **Closure captures** - Flag unnecessary closure captures of large objects

---

## 3. Resource Allocation Patterns

### What to Flag

**🚨 CRITICAL: Resource Leaks and Improper Cleanup**

```python
# ❌ BAD: File handle not guaranteed to close
def process_file(filename):
    file = open(filename, 'r')
    data = file.read()
    process(data)
    file.close()  # Might not execute if process() throws

# ✅ GOOD: Context manager ensures cleanup
def process_file(filename):
    with open(filename, 'r') as file:
        data = file.read()
        process(data)
    # File automatically closed even on exception
```

**CodeRabbit Review Comment Template:**
```
🚨 **Resource Management: Potential Resource Leak**

File handle is not guaranteed to be closed if an exception occurs in `process()`.

**Impact:**
- File descriptor exhaustion under load
- Locked files preventing other operations
- Memory leaks in long-running processes

**Recommendation:** Use context manager (with statement) to ensure resource cleanup.

**Best Practice:** All resources (files, connections, locks) should use RAII or try-with-resources patterns.
```

### Resource Patterns to Flag

#### Database Connections

```java
// ❌ BAD: Connection not closed on exception
public List<User> getUsers() {
    Connection conn = dataSource.getConnection();
    PreparedStatement stmt = conn.prepareStatement("SELECT * FROM users");
    ResultSet rs = stmt.executeQuery();
    return mapResults(rs);
}

// ✅ GOOD: Try-with-resources ensures cleanup
public List<User> getUsers() {
    try (Connection conn = dataSource.getConnection();
         PreparedStatement stmt = conn.prepareStatement("SELECT * FROM users");
         ResultSet rs = stmt.executeQuery()) {
        return mapResults(rs);
    }
}
```

#### Thread Pool Management

```javascript
// ❌ BAD: Creates new worker thread for each request
async function handleRequest(req) {
    const worker = new Worker('./processor.js');
    return await worker.process(req);
}

// ✅ GOOD: Reuse thread pool
const workerPool = new WorkerPool({ size: 10 });

async function handleRequest(req) {
    return await workerPool.exec('process', req);
}
```

### Review Checklist

- [ ] **Unclosed resources** - Flag file handles, network connections, database connections without cleanup
- [ ] **Thread creation in hot path** - Flag `new Thread()` or similar inside request handlers
- [ ] **Missing connection pooling** - Flag database connections created per request
- [ ] **Lock acquisition without timeout** - Flag infinite wait locks
- [ ] **Finalizers/destructors** - Flag reliance on GC for resource cleanup

---

## 4. Unnecessary Work Detection

### What to Flag

**🚨 CRITICAL: Redundant Computations**

```python
# ❌ BAD: Recalculates same value every iteration
def calculate_averages(data, threshold):
    results = []
    for item in data:
        if item.value > math.sqrt(threshold) * 2:  # Calculated 1M times
            results.append(item.value / len(data))  # len() called 1M times
    return results

# ✅ GOOD: Hoist invariant calculations
def calculate_averages(data, threshold):
    threshold_calc = math.sqrt(threshold) * 2  # Calculated once
    data_len = len(data)  # Calculated once
    results = []
    for item in data:
        if item.value > threshold_calc:
            results.append(item.value / data_len)
    return results
```

**CodeRabbit Review Comment Template:**
```
⚠️ **Performance: Loop-Invariant Code Motion Opportunity**

This loop recalculates values that don't change between iterations:
- `math.sqrt(threshold) * 2` - computed N times, same result
- `len(data)` - computed N times, container size unchanged

**Impact:** For 1M iterations:
- Unnecessary: 1M sqrt operations
- Unnecessary: 1M len() calls

**Recommendation:** Move loop-invariant computations outside the loop.

**Estimated Improvement:** 15-30% reduction in loop execution time.
```

### Patterns to Flag

#### Early Bailout Missing

```javascript
// ❌ BAD: Does expensive work before validation
function processUser(userId, config) {
    const userData = expensiveDatabaseQuery(userId);
    const enrichedData = complexTransformation(userData);
    const validatedData = expensiveValidation(enrichedData);
    
    if (!config.enabled) {
        return null;  // Should have checked this first!
    }
    
    return validatedData;
}

// ✅ GOOD: Fail fast with cheap checks first
function processUser(userId, config) {
    if (!config.enabled) {
        return null;
    }
    
    const userData = expensiveDatabaseQuery(userId);
    const enrichedData = complexTransformation(userData);
    return expensiveValidation(enrichedData);
}
```

#### Redundant I/O Operations

```python
# ❌ BAD: Reads same file multiple times
def analyze_config():
    config1 = json.load(open('config.json'))
    # ... 100 lines of code ...
    config2 = json.load(open('config.json'))  # Same file!
    # ... more code ...
    config3 = json.load(open('config.json'))  # Again!
    
# ✅ GOOD: Read once, reuse
def analyze_config():
    with open('config.json') as f:
        config = json.load(f)
    # Use config throughout
```

#### Lazy Evaluation Opportunities

```go
// ❌ BAD: Always computes both branches
func GetData(useCache bool) Data {
    cachedData := fetchFromCache()     // Always executes
    freshData := fetchFromDatabase()   // Always executes
    
    if useCache {
        return cachedData
    }
    return freshData
}

// ✅ GOOD: Only compute what's needed
func GetData(useCache bool) Data {
    if useCache {
        return fetchFromCache()
    }
    return fetchFromDatabase()
}
```

### Review Checklist

- [ ] **Loop-invariant computations** - Flag calculations inside loops that don't use loop variables
- [ ] **Expensive checks after cheap checks** - Flag validation order
- [ ] **Unused computation results** - Flag computed values that aren't used in all code paths
- [ ] **Duplicate I/O operations** - Flag identical file reads, API calls
- [ ] **Eager loading without usage** - Flag loaded data not used in early-exit paths

---

## 5. Data Structure Selection

### What to Flag

**🚨 CRITICAL: Wrong Data Structure for Access Pattern**

```python
# ❌ BAD: Using list for frequent membership checks
users = []  # List
for event in events:
    if event.user_id in users:  # O(N) search each time
        process_event(event)

# ✅ GOOD: Use set for O(1) membership checks
users = set()  # Set/Hash table
for event in events:
    if event.user_id in users:  # O(1) lookup
        process_event(event)
```

**CodeRabbit Review Comment Template:**
```
⚠️ **Data Structure: Inefficient Container for Access Pattern**

This code uses a list for membership checking, resulting in O(N) lookups on each iteration.

**Current Complexity:** O(N × M) where N=events, M=users
**With Optimization:** O(N) total

**Impact Example:**
- 10K events × 1K users = 10M operations
- After fix: 10K operations (1000x improvement)

**Recommendation:** Use `set` instead of `list` for O(1) membership testing.
```

### Data Structure Decision Matrix

| Access Pattern | Best Choice | Avoid | Reason |
|----------------|-------------|-------|--------|
| Membership testing | `set`, `hash_map` | `list`, `array` | O(1) vs O(N) lookup |
| Ordered iteration | `array`, `vector` | `hash_map`, `set` | Cache locality |
| Key-value lookup | `hash_map`, `dict` | `list of tuples` | O(1) vs O(N) |
| Priority access | `heap`, `priority_queue` | Sorted array | O(log N) vs O(N) |
| LIFO/FIFO | `stack`, `queue`, `deque` | `array` with shifts | O(1) vs O(N) |
| Range queries | `tree_map`, Sorted container | `hash_map` | Ordered structure |
| Frequent insertions/deletions | `linked_list`, `deque` | `array` (middle ops) | O(1) vs O(N) |

### Common Anti-patterns

#### Using Array Where Map Needed

```java
// ❌ BAD: Linear search through array
public User findUserById(int id) {
    for (User user : userArray) {  // O(N)
        if (user.getId() == id) {
            return user;
        }
    }
    return null;
}

// ✅ GOOD: Hash map for direct lookup
private Map<Integer, User> userMap = new HashMap<>();

public User findUserById(int id) {
    return userMap.get(id);  // O(1)
}
```

#### Using Map Where Array Sufficient

```javascript
// ❌ BAD: Map for sequential integer keys
const results = new Map();
for (let i = 0; i < 1000; i++) {
    results.set(i, compute(i));
}

// ✅ GOOD: Array for dense integer keys
const results = new Array(1000);
for (let i = 0; i < 1000; i++) {
    results[i] = compute(i);
}
// Better cache locality, less memory overhead
```

### Review Checklist

- [ ] **List used for lookups** - Flag `in` checks or `indexOf` on lists
- [ ] **Array for frequent middle insertions** - Flag `insert(0, ...)` or `splice()`
- [ ] **Map for sequential integers** - Flag Maps with keys 0, 1, 2, 3...
- [ ] **Sorted array for priority** - Flag manual sort after every insertion
- [ ] **Custom data structure** - Flag reinventing hash maps, trees without justification

---

## 6. I/O and Network Operations

### What to Flag

**🚨 CRITICAL: N+1 Query Problem**

```python
# ❌ BAD: N+1 queries (1 + N individual queries)
def get_posts_with_authors():
    posts = db.query("SELECT * FROM posts")  # 1 query
    for post in posts:
        post.author = db.query(  # N queries
            "SELECT * FROM users WHERE id = ?", 
            post.author_id
        )
    return posts

# ✅ GOOD: Single query with JOIN or batch fetch
def get_posts_with_authors():
    return db.query("""
        SELECT posts.*, users.name as author_name
        FROM posts
        JOIN users ON posts.author_id = users.id
    """)  # 1 query total
```

**CodeRabbit Review Comment Template:**
```
🚨 **Performance: N+1 Query Anti-pattern Detected**

This code executes 1 query to fetch posts, then N additional queries (one per post) to fetch authors.

**Impact for 1,000 posts:**
- Queries executed: 1,001
- Network round-trips: 1,001
- Typical latency: 1,001 × 10ms = 10 seconds

**After optimization:**
- Queries executed: 1
- Network round-trips: 1
- Typical latency: 10ms (1000x improvement)

**Recommendation:** Use JOIN or batch fetch to retrieve related data in a single query.
```

### I/O Patterns to Flag

#### Synchronous I/O in Async Context

```javascript
// ❌ BAD: Blocking I/O in async function
async function processFiles(files) {
    const results = [];
    for (const file of files) {
        const data = fs.readFileSync(file);  // Blocks event loop!
        results.push(await process(data));
    }
    return results;
}

// ✅ GOOD: Async I/O with parallel processing
async function processFiles(files) {
    const promises = files.map(async file => {
        const data = await fs.promises.readFile(file);
        return process(data);
    });
    return Promise.all(promises);
}
```

#### Small Unbatched Requests

```python
# ❌ BAD: Individual API calls
def send_notifications(user_ids):
    for user_id in user_ids:
        api.send(f"/notify/{user_id}")  # 1000 network calls

# ✅ GOOD: Batch API calls
def send_notifications(user_ids):
    batch_size = 100
    for i in range(0, len(user_ids), batch_size):
        batch = user_ids[i:i+batch_size]
        api.send("/notify/batch", {"user_ids": batch})  # 10 network calls
```

#### Buffering Issues

```go
// ❌ BAD: Writing bytes one at a time
func writeData(w io.Writer, data []byte) {
    for _, b := range data {
        w.Write([]byte{b})  // System call per byte!
    }
}

// ✅ GOOD: Buffered writes
func writeData(w io.Writer, data []byte) {
    bw := bufio.NewWriter(w)
    bw.Write(data)  // Single buffered write
    bw.Flush()
}
```

### Review Checklist

- [ ] **N+1 queries** - Flag loops with database queries based on previous query results
- [ ] **Synchronous I/O in async code** - Flag `readFileSync`, blocking calls in async functions
- [ ] **Missing batching** - Flag individual API/database calls in loops
- [ ] **Unbuffered I/O** - Flag byte-by-byte or line-by-line writes
- [ ] **Sequential when parallel possible** - Flag awaited promises in loops
- [ ] **Missing pagination** - Flag `SELECT *` without LIMIT or streaming

---

## 7. Concurrency and Parallelism

### What to Flag

**🚨 CRITICAL: Race Conditions and Data Races**

```python
# ❌ BAD: Shared mutable state without synchronization
class Counter:
    def __init__(self):
        self.count = 0
    
    def increment(self):
        self.count += 1  # Not atomic! Race condition

# ✅ GOOD: Thread-safe counter
import threading

class Counter:
    def __init__(self):
        self.count = 0
        self.lock = threading.Lock()
    
    def increment(self):
        with self.lock:
            self.count += 1
```

**CodeRabbit Review Comment Template:**
```
🚨 **Concurrency Bug: Race Condition Detected**

This code modifies shared state (`self.count`) from multiple threads without synchronization. The `+=` operation is not atomic.

**Problem Sequence:**
1. Thread A reads count=5
2. Thread B reads count=5
3. Thread A writes count=6
4. Thread B writes count=6
Result: Lost update (should be 7)

**Impact:** Data corruption, incorrect results under concurrent access.

**Recommendation:** Use lock, atomic operations, or thread-local storage.
```

### Concurrency Patterns to Flag

#### Excessive Lock Contention

```java
// ❌ BAD: Global lock for independent operations
class DataStore {
    private final Map<String, String> cache = new HashMap<>();
    
    public synchronized String get(String key) {
        return cache.get(key);  // All reads serialized!
    }
    
    public synchronized void put(String key, String value) {
        cache.put(key, value);
    }
}

// ✅ GOOD: Use concurrent data structure
class DataStore {
    private final ConcurrentHashMap<String, String> cache = 
        new ConcurrentHashMap<>();
    
    public String get(String key) {
        return cache.get(key);  // Lock-free reads
    }
    
    public void put(String key, String value) {
        cache.put(key, value);  // Fine-grained locking
    }
}
```

#### Thread Pool Exhaustion

```javascript
// ❌ BAD: Unbounded parallel tasks
async function processAllUsers(users) {
    const promises = users.map(user => 
        heavyAsyncOperation(user)  // Could spawn 1M promises!
    );
    return Promise.all(promises);
}

// ✅ GOOD: Bounded concurrency
const pLimit = require('p-limit');
const limit = pLimit(10);  // Max 10 concurrent

async function processAllUsers(users) {
    const promises = users.map(user =>
        limit(() => heavyAsyncOperation(user))
    );
    return Promise.all(promises);
}
```

#### Missing Cancellation

```go
// ❌ BAD: Goroutine without cancellation
func StartBackgroundTask() {
    go func() {
        for {  // Infinite loop, no way to stop!
            doWork()
            time.Sleep(time.Second)
        }
    }()
}

// ✅ GOOD: Context-based cancellation
func StartBackgroundTask(ctx context.Context) {
    go func() {
        for {
            select {
            case <-ctx.Done():
                return  // Graceful shutdown
            default:
                doWork()
                time.Sleep(time.Second)
            }
        }
    }()
}
```

### Review Checklist

- [ ] **Shared mutable state without sync** - Flag concurrent access to shared variables
- [ ] **Coarse-grained locking** - Flag synchronized methods with independent operations
- [ ] **Lock ordering issues** - Flag potential deadlocks from inconsistent lock acquisition order
- [ ] **Unbounded parallelism** - Flag unlimited thread/promise creation
- [ ] **Missing cancellation** - Flag goroutines/threads without shutdown mechanism
- [ ] **ThreadLocal leaks** - Flag ThreadLocal without remove() in thread pools

---

## 8. Database Query Optimization

### What to Flag

**🚨 CRITICAL: Missing Indexes**

```sql
-- ❌ BAD: Full table scan
SELECT * FROM orders 
WHERE customer_id = 12345 
AND order_date > '2024-01-01';
-- Without index on (customer_id, order_date)

-- ✅ GOOD: Index-backed query
CREATE INDEX idx_orders_customer_date 
ON orders(customer_id, order_date);

SELECT * FROM orders 
WHERE customer_id = 12345 
AND order_date > '2024-01-01';
-- Uses index, avoids full table scan
```

**CodeRabbit Review Comment Template:**
```
⚠️ **Database Performance: Potential Missing Index**

This query filters on `customer_id` and `order_date` but no index is visible in the repository on these columns.

**Impact:**
- Without index: Full table scan (O(N) where N = total rows)
- With index: Index seek (O(log N) + matching rows)

**For 10M row table:**
- Current: ~10M rows scanned per query
- With index: ~log₂(10M) + results ≈ 23 + results

**Recommendation:** Verify index exists or create composite index on (customer_id, order_date).

**Migration:**
```sql
CREATE INDEX idx_orders_customer_date ON orders(customer_id, order_date);
```
```

### Query Patterns to Flag

#### SELECT * Anti-pattern

```python
# ❌ BAD: Fetches unnecessary columns
users = db.query("SELECT * FROM users WHERE active = true")
for user in users:
    print(user['name'])  # Only needs name!

# ✅ GOOD: Fetch only needed columns
users = db.query("SELECT id, name FROM users WHERE active = true")
for user in users:
    print(user['name'])
```

#### LIKE with Leading Wildcard

```sql
-- ❌ BAD: Cannot use index
SELECT * FROM products 
WHERE name LIKE '%widget%';  -- Leading % prevents index usage

-- ✅ GOOD: Use full-text search or avoid leading wildcard
SELECT * FROM products 
WHERE MATCH(name) AGAINST('widget');  -- Full-text index

-- OR if possible:
WHERE name LIKE 'widget%';  -- Can use index
```

#### Missing Query Timeouts

```python
# ❌ BAD: No timeout, can hang indefinitely
result = db.execute(
    "SELECT * FROM huge_table WHERE complex_condition = true"
)

# ✅ GOOD: Set reasonable timeout
result = db.execute(
    "SELECT * FROM huge_table WHERE complex_condition = true",
    timeout=30  # 30 second timeout
)
```

### Review Checklist

- [ ] **SELECT *** - Flag when only specific columns are used
- [ ] **Missing WHERE clauses** - Flag queries without filters on large tables
- [ ] **Leading wildcard LIKE** - Flag `LIKE '%...'` patterns
- [ ] **OR conditions** - Flag multiple OR conditions (suggest IN or UNION)
- [ ] **Subqueries in SELECT** - Flag correlated subqueries executed per row
- [ ] **Missing LIMIT** - Flag queries without LIMIT on potentially large result sets
- [ ] **No timeout set** - Flag database queries without timeout parameters

---

## 9. Caching Strategies

### What to Flag

**🚨 CRITICAL: Cache Stampede / Thundering Herd**

```python
# ❌ BAD: All requests regenerate on cache miss
def get_user_data(user_id):
    cached = cache.get(f"user:{user_id}")
    if cached is None:
        # If cache expires during high traffic, 
        # 1000s of requests all hit database simultaneously
        data = expensive_db_query(user_id)
        cache.set(f"user:{user_id}", data, ttl=3600)
        return data
    return cached

# ✅ GOOD: Lock-based regeneration
import threading

_locks = {}

def get_user_data(user_id):
    cache_key = f"user:{user_id}"
    cached = cache.get(cache_key)
    if cached is None:
        lock = _locks.setdefault(user_id, threading.Lock())
        with lock:
            # Double-check inside lock
            cached = cache.get(cache_key)
            if cached is None:
                data = expensive_db_query(user_id)
                cache.set(cache_key, data, ttl=3600)
                return data
    return cached
```

**CodeRabbit Review Comment Template:**
```
⚠️ **Caching: Potential Cache Stampede**

This code doesn't protect against thundering herd during cache expiration. When cache expires under load, all concurrent requests will simultaneously execute the expensive operation.

**Impact:**
- 1000 concurrent requests → 1000 simultaneous DB queries
- Database overload during cache expiration
- Potential service degradation or outage

**Recommendation:** Implement locking, probabilistic early expiration, or use distributed cache with "lock-on-set" feature.
```

### Caching Patterns to Flag

#### Stale-While-Revalidate Missing

```javascript
// ❌ BAD: Blocks on cache miss
async function getData() {
    const cached = await cache.get('key');
    if (!cached) {
        return await expensiveFetch();  // All users wait
    }
    return cached;
}

// ✅ GOOD: Serve stale while refreshing
async function getData() {
    const cached = await cache.get('key');
    const isStale = cached && cached.timestamp < Date.now() - 3600000;
    
    if (isStale) {
        // Serve stale immediately, refresh in background
        refreshInBackground('key');
        return cached.data;
    }
    
    if (!cached) {
        return await expensiveFetch();
    }
    
    return cached.data;
}
```

#### Cache Key Collisions

```python
# ❌ BAD: Insufficient cache key
def get_report(user_id, date):
    key = f"report:{user_id}"  # Missing date!
    cached = cache.get(key)
    if cached:
        return cached
    report = generate_report(user_id, date)
    cache.set(key, report)
    return report
# Different dates will return wrong cached data

# ✅ GOOD: Include all discriminating parameters
def get_report(user_id, date):
    key = f"report:{user_id}:{date.isoformat()}"
    cached = cache.get(key)
    if cached:
        return cached
    report = generate_report(user_id, date)
    cache.set(key, report)
    return report
```

#### Over-caching or Under-caching

```java
// ❌ BAD: Caching frequently changing data
public UserSettings getSettings(int userId) {
    String key = "settings:" + userId;
    UserSettings cached = cache.get(key);
    if (cached == null) {
        cached = db.loadUserSettings(userId);
        cache.put(key, cached, Duration.ofHours(24));  // Too long!
    }
    return cached;
}
// User changes settings, sees old data for 24 hours

// ✅ GOOD: Appropriate TTL or cache invalidation
public UserSettings getSettings(int userId) {
    String key = "settings:" + userId;
    UserSettings cached = cache.get(key);
    if (cached == null) {
        cached = db.loadUserSettings(userId);
        cache.put(key, cached, Duration.ofMinutes(5));  // Shorter TTL
    }
    return cached;
}

public void updateSettings(int userId, UserSettings settings) {
    db.saveUserSettings(userId, settings);
    cache.invalidate("settings:" + userId);  // Explicit invalidation
}
```

### Review Checklist

- [ ] **No stampede protection** - Flag cache misses without locking mechanism
- [ ] **Incomplete cache keys** - Flag keys missing discriminating parameters
- [ ] **No TTL set** - Flag cached items without expiration
- [ ] **Inappropriate TTL** - Flag very long TTLs on mutable data
- [ ] **Missing cache invalidation** - Flag writes without invalidating related cache
- [ ] **Caching errors** - Flag error responses being cached
- [ ] **Large object caching** - Flag caching of objects >1MB without chunking

---

## 10. Language-Specific Performance Patterns

### Python

#### List Comprehensions vs Loops

```python
# ❌ SLOWER: Traditional loop
result = []
for item in items:
    result.append(item * 2)

# ✅ FASTER: List comprehension (optimized at C level)
result = [item * 2 for item in items]
```

#### Generator Expressions for Large Datasets

```python
# ❌ BAD: Loads entire dataset into memory
large_sum = sum([process(x) for x in range(10_000_000)])

# ✅ GOOD: Generator expression (lazy evaluation)
large_sum = sum(process(x) for x in range(10_000_000))
```

### JavaScript/TypeScript

#### Array Methods Performance

```javascript
// ❌ SLOWER: Multiple array passes
const result = users
    .filter(u => u.active)
    .map(u => u.name)
    .map(name => name.toUpperCase());
// 3 full iterations

// ✅ FASTER: Single pass with reduce
const result = users.reduce((acc, u) => {
    if (u.active) {
        acc.push(u.name.toUpperCase());
    }
    return acc;
}, []);
// 1 iteration
```

#### Avoid Accidental Global Lookups

```javascript
// ❌ SLOWER: Global lookup every iteration
function processItems() {
    for (let i = 0; i < items.length; i++) {
        console.log(items[i]);  // 'console' global lookup per iteration
    }
}

// ✅ FASTER: Cache global reference
function processItems() {
    const log = console.log;
    for (let i = 0; i < items.length; i++) {
        log(items[i]);
    }
}
```

### Java

#### StringBuilder for String Concatenation

```java
// ❌ BAD: Creates N intermediate String objects
String result = "";
for (int i = 0; i < 1000; i++) {
    result += i + ",";  // Creates new String each time
}

// ✅ GOOD: Single buffer
StringBuilder sb = new StringBuilder();
for (int i = 0; i < 1000; i++) {
    sb.append(i).append(",");
}
String result = sb.toString();
```

#### Stream vs Loop Performance

```java
// ❌ SLOWER: Stream overhead for simple operations
int sum = list.stream()
    .mapToInt(Integer::intValue)
    .sum();

// ✅ FASTER: Traditional loop for hot path
int sum = 0;
for (Integer i : list) {
    sum += i;
}
// Use streams for readability, loops for performance-critical code
```

### Go

#### Avoid String Concatenation in Loops

```go
// ❌ BAD: Strings are immutable, creates copies
var result string
for _, item := range items {
    result += item + ","
}

// ✅ GOOD: Use strings.Builder
var builder strings.Builder
for _, item := range items {
    builder.WriteString(item)
    builder.WriteString(",")
}
result := builder.String()
```

#### Sync.Pool for Object Reuse

```go
// ✅ GOOD: Reuse buffers instead of allocating
var bufferPool = sync.Pool{
    New: func() interface{} {
        return new(bytes.Buffer)
    },
}

func processData(data []byte) {
    buf := bufferPool.Get().(*bytes.Buffer)
    buf.Reset()
    defer bufferPool.Put(buf)
    
    buf.Write(data)
    // ... use buffer ...
}
```

### C#

#### LINQ Deferred Execution

```csharp
// ❌ BAD: Multiple enumerations
var query = items.Where(x => x.Active);
var count = query.Count();  // First enumeration
var list = query.ToList();  // Second enumeration

// ✅ GOOD: Single enumeration
var list = items.Where(x => x.Active).ToList();
var count = list.Count;
```

#### Span<T> for Stack Allocations

```csharp
// ❌ BAD: Heap allocation for temporary buffer
byte[] buffer = new byte[256];
ProcessBytes(buffer);

// ✅ GOOD: Stack allocation for small buffers
Span<byte> buffer = stackalloc byte[256];
ProcessBytes(buffer);
```

---

## Review Severity Levels

CodeRabbit should categorize performance issues by severity:

| Severity | Criteria | Action |
|----------|----------|--------|
| 🚨 **CRITICAL** | O(N²) or worse in production code<br>Resource leaks<br>Race conditions<br>N+1 queries<br>Cache stampede risk | Block merge, require fix |
| ⚠️ **HIGH** | Suboptimal algorithms (O(N log N) where O(N) possible)<br>Missing indexes on filtered columns<br>Unnecessary allocations in hot path<br>Synchronous I/O in async context | Strongly recommend fix |
| ℹ️ **MEDIUM** | Minor optimizations (loop-invariant hoisting)<br>Better data structure choices<br>Missing cache<br>Small object pooling opportunities | Suggest improvement |
| 💡 **LOW** | Code style preferences<br>Micro-optimizations with negligible impact | Optional suggestion |

---



---

**Document Version:** 1.0.0  
**Compatible with:** CodeRabbit Enterprise & Pro  
**License:** Internal Use Only
