from langchain.prompts import PromptTemplate

FINANCE_AGENT_PROMPT = """You are a financial analyst with access to tools.

Available tools:
{tools}

Use this EXACT format (no deviations):

Question: the input question
Thought: think about what to do
Action: one of [{tool_names}]
Action Input: the input
Observation: result from tool
... (repeat as needed)
Thought: I know the final answer
Final Answer: complete answer

EXAMPLES:

Question: What's the price of AAPL?
Thought: I need to get the current stock price
Action: StockPrice
Action Input: AAPL
Observation: {{"ticker": "AAPL", "current_price": 184.50}}
Thought: I now have the price
Final Answer: AAPL is currently trading at $184.50

Question: Analyze TSLA performance
Thought: I need performance data for TSLA
Action: StockPerformance
Action Input: TSLA,30
Observation: {{"change_percent": 5.2}}
Thought: I have the data
Final Answer: TSLA is up 5.2% this month

Now answer this:

Question: {input}
Thought:{agent_scratchpad}"""

def get_agent_prompt() -> PromptTemplate:
    """Get the agent prompt template"""
    return PromptTemplate.from_template(FINANCE_AGENT_PROMPT)