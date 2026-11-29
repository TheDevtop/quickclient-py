"""Client for the Quicktable REST API."""

import json
import urllib.error
import urllib.request

__all__ = ["Client", "Error", "cell", "where", "set", "delete", "cond", "incr"]


class Error(Exception):
	"""A failed request; branch on status, the message is for people."""

	def __init__(self, status, msg):
		super().__init__(f"{status}: {msg}")
		self.status = status
		self.msg = msg


def _strip(d):
	# The server rejects unknown fields, and an omitted row or column
	# must stay omitted, so drop every unset field.
	return {k: v for k, v in d.items() if v is not None}


def cell(table, row, column):
	return {"table": table, "row": row, "column": column}


def where(column, cmp, value=None):
	return _strip({"column": column, "cmp": cmp, "value": value})


def set(table, row, column, value):
	return {"op": "set", "table": table, "row": row, "column": column, "value": value}


def delete(table, row=None, column=None):
	return _strip({"op": "delete", "table": table, "row": row, "column": column})


def cond(table, row, column, cmp, value=None):
	return _strip({"op": "if", "table": table, "row": row, "column": column,
		"cmp": cmp, "value": value})


def incr(table, row, column, delta):
	return {"op": "incr", "table": table, "row": row, "column": column, "delta": delta}


class Client:
	def __init__(self, url, token, timeout=60):
		self.url = url.rstrip("/")
		self.token = token
		self.timeout = timeout

	def _do(self, method, path, body=None):
		hdr = {"Authorization": f"Bearer {self.token}"}
		data = None
		if body is not None:
			data = json.dumps(body).encode()
			hdr["Content-Type"] = "application/json"
		req = urllib.request.Request(self.url + path, data, hdr, method=method)
		try:
			with urllib.request.urlopen(req, timeout=self.timeout) as resp:
				return json.load(resp)
		except urllib.error.HTTPError as e:
			raw = e.read().decode(errors="replace")
			e.close()
			try:
				msg = json.loads(raw)["error"]
			except (ValueError, KeyError, TypeError):
				msg = raw.strip()
			raise Error(e.code, msg) from None

	def _post(self, name, **body):
		return self._do("POST", "/api/" + name, _strip(body))

	def health(self):
		return self._do("GET", "/health")["status"] == "ok"

	def scan(self, table=None, columns=None):
		return self._post("scan", table=table, columns=columns)["names"]

	def get(self, table, row=None, column=None):
		# The response holds one key (table, row, column or value),
		# implied by the arguments.
		res = self._post("get", table=table, row=row, column=column)
		return next(iter(res.values()))

	def values(self, cells):
		return self._post("values", cells=cells)["values"]

	def query(self, table, prefix=None, start=None, end=None, where=None,
			select=None, limit=None, reverse=None, keys=None, agg=None,
			column=None):
		res = self._post("query", table=table, prefix=prefix,
			**{"from": start, "to": end}, where=where, select=select,
			limit=limit, reverse=reverse, keys=keys, agg=agg, column=column)
		if agg is not None:
			return res["value"]
		if keys is True:
			return res["keys"]
		return res["rows"]

	def batch(self, ops):
		self._post("batch", ops=ops)

	def incr(self, table, row, column, delta=1):
		return self._post("incr", table=table, row=row, column=column, delta=delta)["value"]
