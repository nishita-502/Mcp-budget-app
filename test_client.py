import asyncio
from fastmcp import Client

async def main():
    # Connect to your local MCP server file via stdio
    async with Client("mcp_server.py") as client:
        # 1. List tools
        tools = await client.list_tools()
        print("Connected successfully! Available tools:", [t.name for t in tools])

        # 2. Test adding a transaction
        result = await client.call_tool(
            "add_transaction", 
            {"description": "Lunch at canteen", "price": 180.0, "mode_of_payment": "upi lite"}
        )
        print("\n--- Add Transaction Result ---")
        print(result)

        # 3. Test reading transactions
        txs = await client.call_tool("get_transactions", {})
        print("\n--- Get Transactions Result ---")
        print(txs)

if __name__ == "__main__":
    asyncio.run(main())