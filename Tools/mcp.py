"""Minimal client for the Unreal MCP server. Usage: mcp.py <port> <tool> [json-arguments]"""
import json, sys, urllib.request

def call(port, method, params, session=None):
    head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session: head["Mcp-Session-Id"] = session
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    r = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/mcp", json.dumps(body).encode(), head), timeout=300)
    text = r.read().decode("utf-8", "replace")
    if text.startswith(("event:", "data:")):
        text = [l[5:] for l in text.splitlines() if l.startswith("data:")][-1]
    return json.loads(text), r.headers.get("Mcp-Session-Id")

port, tool = int(sys.argv[1]), sys.argv[2]
args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
_, sid = call(port, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "suture", "version": "1"}})
out, _ = call(port, "tools/call", {"name": tool, "arguments": args}, sid)
print(json.dumps(out.get("result", out), ensure_ascii=False)[:20000])
