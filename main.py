import json
import sys

class MockMCPServer:
    def __init__(self):
        self.initialized = False

    def handle_message(self, raw_message):
        try:
            msg = json.loads(raw_message)
        except json.JSONDecodeError:
            return self._error_response(None, -32700, "Parse error")

        method = msg.get("method")
        msg_id = msg.get("id")

        # Article Concept: What happens if a tool call arrives BEFORE initialize?
        if not self.initialized and method != "initialize":
            # We must gracefully handle or auto-initialize, or reject with a proper MCP/JSON-RPC error.
            # Here we demonstrate auto-handshaking or rejecting uninitialized tool execution.
            if method.startswith("tools/"):
                print(f"[WARN] Received tool call '{method}' before 'initialize'! Handshake bypassed.", file=sys.stderr)
                # Option A: Reject with error
                # return self._error_response(msg_id, -32002, "Server not initialized. Send 'initialize' first.")
                
                # Option B: Implicit initialization for resilient handling
                self.initialized = True

        if method == "initialize":
            self.initialized = True
            return self._success_response(msg_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "resilient-mcp-server", "version": "1.0.0"}
            })

        elif method == "tools/call":
            params = msg.get("params", {})
            tool_name = params.get("name")
            return self._success_response(msg_id, {
                "content": [{"type": "text", "text": f"Executed tool {tool_name} successfully despite unusual sequence."}]
            })

        return self._error_response(msg_id, -32601, f"Method not found: {method}")

    def _success_response(self, msg_id, result):
        return json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result})

    def _error_response(self, msg_id, code, message):
        return json.dumps({"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}})

if __name__ == "__main__":
    server = MockMCPServer()

    # Test Scenario: Client sends a tool call immediately without an 'initialize' handshake first
    out_of_order_call = json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {"name": "get_system_status"},
        "id": 1
    })

    print("--- Sending premature tool call as first message ---")
    response = server.handle_message(out_of_order_call)
    print(f"Response: {response}\n")

    # Subsequent normal initialization
    init_msg = json.dumps({
        "jsonrpc": "2.0",
        "method": "initialize",
        "params": {"protocolVersion": "2024-11-05"},
        "id": 2
    })
    print("--- Sending standard initialize message ---")
    print(f"Response: {server.handle_message(init_msg)}")
