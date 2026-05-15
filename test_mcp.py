#!/usr/bin/env python3
"""Simple MCP client test - 调用 boss_login"""

import json
import sys

def test_mcp_tools():
    """测试 MCP Server 是否正常工作"""
    
    # MCP JSON-RPC 请求
    initialize_request = {
        "jsonrpc": "2.0",
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "test-client",
                "version": "0.1"
            }
        },
        "id": 1
    }
    
    list_tools_request = {
        "jsonrpc": "2.0",
        "method": "tools/list",
        "params": {},
        "id": 2
    }
    
    call_tool_request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "boss_login",
            "arguments": {}
        },
        "id": 3
    }
    
    print("=" * 60)
    print("MCP 测试客户端")
    print("=" * 60)
    print("\n1. 初始化连接...")
    print(json.dumps(initialize_request, ensure_ascii=False, indent=2))
    
    print("\n2. 列出可用工具...")
    print(json.dumps(list_tools_request, ensure_ascii=False, indent=2))
    
    print("\n3. 调用 boss_login...")
    print(json.dumps(call_tool_request, ensure_ascii=False, indent=2))
    
    print("\n" + "=" * 60)
    print("手动测试说明：")
    print("=" * 60)
    print("""
由于 MCP 使用 stdio 传输，需要手动测试：

方法1：使用 npx @modelcontextprotocol/cli
   npx @modelcontextprotocol/cli test localhost:9222

方法2：直接通过 Trae-CN 界面调用
   - 在 Trae-CN 中打开项目
   - 确保 MCP 配置已加载
   - 在 AI Chat 中描述需求

方法3：启动 MCP Inspector（推荐）
   npx @modelcontextprotocol/inspector
   然后连接到 boss-zhipin-mcp
""")
    
    return True

if __name__ == "__main__":
    test_mcp_tools()
