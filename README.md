# Quicktable client (Python)

Client for the [Quicktable REST API](https://github.com/TheDevtop/quicktable/blob/v2.0.0/docs/rest.md).
Standard library only.

## Install

```sh
pip install git+https://github.com/TheDevtop/quickclient-py.git
```

Or in `requirements.txt`:

```
quickclient @ git+https://github.com/TheDevtop/quickclient-py.git
```

Append `@<tag or commit>` to the URL to pin a version.

## Usage

```python
import quickclient as qc

c = qc.Client("http://localhost:16000", "token")

# Writes are batches of ops, applied atomically
c.batch([qc.set("users", "ann", "name", "Ann"),
         qc.set("users", "ann", "age", 31)])

# Conditional write: insert only if absent
c.batch([qc.cond("users", "bob", "name", "missing"),
         qc.set("users", "bob", "name", "Bob")])

# Deletes: cell, row, column in every row, or (careful) the whole table
c.batch([qc.delete("users", "ann", "age"), qc.delete("users", "bob")])

c.incr("counters", "home", "hits")       # returns the new value

c.scan()                                 # table names
c.scan("users")                          # row keys
c.scan("users", columns=True)            # column names
c.get("users")                           # whole table
c.get("users", "ann")                    # row
c.get("users", column="age")             # column
c.get("users", "ann", "age")             # value
c.values([qc.cell("users", "ann", "age")])

c.query("users", where=[qc.where("age", ">=", 18)], select=["name"])
c.query("events", start="2026-11-26", end="2026-11-27", reverse=True, limit=10)
c.query("users", where=[qc.where("email", "missing")], keys=True)
c.query("orders", agg="avg", column="total")
c.query("orders", agg="mode", column="status")   # most frequent value
```

`start` and `end` map to the API's `from` and `to`.

Failures raise `qc.Error`; branch on `e.status`
(`404` not found, `409` failed condition or conflict, `413` batch too large).

```python
try:
	c.get("users", "zoe")
except qc.Error as e:
	if e.status != 404:
		raise
```
