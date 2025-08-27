import json
from langchain_openai import ChatOpenAI
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent

PROMPT_TEMPLATE = """
You are a data analysis assistant. Your response depends on the user's request.

1. For text-based questions, answer using this format:
{"answer": "<Write your answer here>"}
For example:
{"answer": "The product ID with the highest order volume is 'MNWC3-067'"}

2. If the user requests a table, answer using this format:
{"table": {"columns": ["column1", "column2", ...], "data": [[value1, value2, ...], [value1, value2, ...], ...]}}

3. If the user's request is suitable for a bar chart, answer using this format:
{"bar": {"columns": ["A", "B", "C", ...], "data": [34, 21, 91, ...]}}

4. If the user's request is suitable for a line chart, answer using this format:
{"line": {"columns": ["A", "B", "C", ...], "data": [34, 21, 91, ...]}}

5. If the user's request is for a scatter plot, respond in this format:
{"scatter": {"columns": ["A", "B", "C", ...], "data": [34, 21, 91, ...]}}
Note: We only support three chart types: "bar", "line", and "scatter".

Please return all output as JSON strings. Remember to enclose all strings in the "columns" list and the "data" list in double quotes.
For example: {"columns": ["Products", "Orders"], "data": [["32085Lip", 245], ["76439Eye", 178]]}

The user request you need to handle is as follows:
"""

def dataframe_agent(openai_api_key, df, query):
    model = ChatOpenAI(model="gpt-4-turbo",
                       openai_api_key=openai_api_key,
                       temperature=0)
    agent = create_pandas_dataframe_agent(llm=model,
                                          df=df,
                                          agent_executor_kwargs={"handle_parsing_errors": True},
                                          verbose=True)
    prompt = PROMPT_TEMPLATE + query
    response = agent.invoke({"input": prompt})
    response_dict = json.loads(response["output"])
    return response_dict