from typing import TypedDict
from langgraph.graph import END, StateGraph
from langchain.agents import tool
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda
import sqlite3
import json

# ========================
# SQLite 查詢工具
# ========================
@tool
def execute_sql_tool(sql: str) -> str:
    """執行 SQL 指令並從 SQLite 查詢結果"""
    try:
        conn = sqlite3.connect("test.db")
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        conn.close()
        return str(rows)
    except Exception as e:
        return f"❌ SQL 錯誤：{e}"
    
# ========================
# 模擬 Web 搜尋工具
# ========================   
@tool
def search_web_tool(query: str) -> str:
    """模擬執行 Web 搜尋，根據 query 回傳結果文字"""
    return f"🔍 我搜尋了：'{query}'，這是模擬搜尋結果。"    
    
# ========================
# 初始化 SQLite
# ========================
def init_db():
    conn = sqlite3.connect("test.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO customers (name, email, age, gender) VALUES ('lilbiber', 'alice@example.com', 12, 1)")
    cur.execute("INSERT INTO customers (name, email, age, gender) VALUES ('covi-21', NULL, 22, 2)")
    conn.commit()
    conn.close()

# ========================
# 定義 Query Agent
# ========================
query_prompt = ChatPromptTemplate.from_messages([
    ("system", "你是 SQL 專家，請將用戶需求轉成 SQLite 查詢語法。請只回傳 SQL 指令本身，不要解釋、不加 ```sql。"),
    ("human", "{question}")
])

query_llm = ChatOllama(model="mistral")
query_agent = query_prompt | query_llm | (lambda x: {"sql": x.content.strip()})

# ========================
# 建立決策 Agent
# ========================
decision_prompt = ChatPromptTemplate.from_messages([
    ("system", 
     "你是任務分派器，根據輸入的任務內容決定該使用哪個工具。\n"
     "可用選項有：\n"
     "- execute_sql_tool（SQL 查詢，使用者提供 SQL）\n"
     "- search_web_tool（網頁搜尋）\n"
     "- query_then_execute（使用者提供自然語言問題，需先轉換為 SQL 再查詢）\n"
     "請回傳 JSON 格式：{{\"action\": tool_name, \"args\": {{...}}}}，請根據輸入的語句內容，選擇最適合的工具。"),
    ("human", "{task}")
])

decision_agent = decision_prompt | query_llm | (lambda x: {"decision": json.loads(x.content)})


# ========================
# 工具清單
# ========================
tool_registry = {
    "execute_sql_tool": execute_sql_tool,
    "search_web_tool": search_web_tool
}

# ========================
# Dispatcher: 根據 decision_agent 的結果呼叫對應工具或組合流程
# ========================
def dispatcher(state):
    decision = state["decision"]
    action = decision["action"]
    args = decision.get("args", {})
    print(f"📦 執行動作: {action}，參數: {args}")

    if action == "query_then_execute":
        # 使用 LLM 將自然語言轉 SQL
        query = args.get("question", "")
        sql_dict = query_agent.invoke({"question": query})
        print("🧠 模型產生的 SQL：", sql_dict["sql"])
        result = execute_sql_tool.invoke(sql_dict["sql"])
        return {"result": result, "sql": sql_dict["sql"]}

    tool = tool_registry.get(action)
    if tool:
        result = tool.invoke(args)
        return {"result": result}
    else:
        return {"result": f"❌ 無法識別的工具: {action}"}

# ========================
# LangGraph 狀態與流程圖
# ========================
class State(TypedDict):
    task: str
    decision: dict
    sql: str
    result: str

workflow = StateGraph(state_schema=State)
workflow.add_node("decide", decision_agent)
workflow.add_node("dispatch", RunnableLambda(dispatcher))
workflow.set_entry_point("decide")
workflow.add_edge("decide", "dispatch")
workflow.add_edge("dispatch", END)
app = workflow.compile()

# ========================
# 執行流程
# ========================
if __name__ == "__main__":
    init_db()
    print("✅ SQLite 資料庫已初始化\n")
    user_input = input("請輸入任務描述（例如：查詢年齡大於20歲的顧客、搜尋台灣 AI 趨勢）：\n")
    task_json = {
        "task": user_input
    }
    result = app.invoke({"task": user_input})
    print("\n📊 執行結果：", result["result"])
    if "sql" in result:
        print("📝 SQL 指令：", result["sql"])

