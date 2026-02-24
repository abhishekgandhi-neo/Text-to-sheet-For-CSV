import json
import logging
import os
import sys
import warnings
import asyncio

import pandas as pd
from dotenv import find_dotenv, load_dotenv
from openai import OpenAI

# Suppress warnings
warnings.filterwarnings("ignore", message="This package .* has been renamed to ddgs")

try:
    from duckduckgo_search import DDGS
except ImportError:
    try:
        from ddgs import DDGS
    except ImportError:
        DDGS = None

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

# Load from root .env
load_dotenv(find_dotenv())


class SheetAgentEngine:
    """Core engine for querying spreadsheet data and performing web searches with Pandas power."""

    def __init__(self, api_key=None, base_url="https://openrouter.ai/api/v1"):
        """Initialize the engine with OpenRouter API settings."""
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            logger.error("OPENROUTER_API_KEY not found in environment variables.")

        self.client = OpenAI(
            base_url=base_url,
            api_key=self.api_key,
        )
        self.model = "openai/gpt-4.1-mini"
        self.df = None

    def load_sheet(self, file_path):
        """Load CSV or Excel file into a pandas DataFrame."""
        try:
            if file_path.endswith(".csv"):
                self.df = pd.read_csv(file_path)
            elif file_path.endswith((".xls", ".xlsx")):
                self.df = pd.read_excel(file_path)
            else:
                raise ValueError("Unsupported file format. Please use CSV or Excel.")
            logger.info(f"Successfully loaded sheet: {file_path}")
            return self.df
        except Exception as e:
            logger.error(f"Error loading sheet: {e}")
            return None

    def _get_sheet_context(self, sample_rows=5):
        """Extract full schema context: columns, dtypes, and top-k sample rows."""
        if self.df is None:
            return "No sheet loaded."

        schema = []
        for col in self.df.columns:
            col_type = str(self.df[col].dtype)
            null_count = self.df[col].isnull().sum()
            unique_count = self.df[col].nunique()
            schema.append({
                "column": col,
                "type": col_type,
                "null_values": int(null_count),
                "unique_values": int(unique_count)
            })

        sample_data = self.df.head(sample_rows).to_dict(orient="records")
        
        info = {
            "total_rows": len(self.df),
            "total_columns": len(self.df.columns),
            "schema": schema,
            "sample_data": sample_data
        }
        return json.dumps(info, indent=2)

    async def route_query(self, query):
        """Decide the query path using an enhanced prompt for Pandas operations."""
        sheet_context = self._get_sheet_context(sample_rows=8)

        prompt = f"""
        You are an expert Data Scientist and AI Assistant. Your task is to analyze user queries against a spreadsheet and determine the best action.
        
        CSV SCHEMA CONTEXT:
        {sheet_context}
        
        USER QUERY: "{query}"
        
        Available Actions:
        1. "sheet_query": Use this for simple retrieval or descriptive/summary questions.
        2. "web_search": Use this for queries needing EXTERNAL knowledge.
        3. "hybrid_response": Combine sheet context with web search.
        4. "sheet_action": CALCULATIONS, or MODIFICATIONS using PANDAS.
           Use this for: adding/deleting rows, mathematical updates, multi-step data manipulation.
           
        Response Format (Strict JSON):
        {{
            "action": "sheet_query|web_search|hybrid_response|sheet_action",
            "reason": "short explanation",
            "tool_params": {{
                "type": "pandas_code", 
                "code": "python_pandas_expression_or_assignment",
                "is_mutation": true|false
            }}
        }}
        """

        try:
            # OpenAI client is sync, use to_thread for safety
            def api_call():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": "You are a professional data analysis agent."},
                            {"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                )
            
            response = await asyncio.to_thread(api_call)
            decision = json.loads(response.choices[0].message.content)
            logger.info(f"Routing Decision: {decision}")
            return decision
        except Exception as e:
            logger.error(f"Error in routing: {e}")
            return {"action": "sheet_query", "reason": f"Fallback: {str(e)}"}

    async def get_pandas_syntax(self, query, current_code):
        """Use DDGS to check for the correct pandas syntax for the given query."""
        if DDGS is None:
            return "DDGS not available."
        
        search_query = f"pandas syntax for: {query}. Initial code: {current_code}"
        logger.info(f"Web searching syntax for: {search_query}")
        try:
            def fetch():
                with DDGS() as ddgs:
                    return list(ddgs.text(search_query, max_results=3))
            
            results = await asyncio.to_thread(fetch)
            return json.dumps(results)
        except Exception as e:
            logger.error(f"Syntax Search Error: {e}")
            return f"Error: {e}"

    async def refine_pandas_code(self, query, initial_code, syntax_context):
        """Refine pandas code using web search context."""
        prompt = f"""
        User Query: "{query}"
        Initial Code: `{initial_code}`
        Web Search Context (Pandas Syntax Examples):
        {syntax_context}
        
        Review the initial code against the web search context. 
        Ensure the code uses correct pandas names and logic. 
        If the initial code is already correct, keep it. 
        Otherwise, provide the FIXED version.
        
        Constraint: The variable 'df' is the dataframe.
        
        Response Format (Strict JSON):
        {{
            "refined_code": "code_here",
            "explanation": "what was fixed if anything"
        }}
        """
        try:
            def api_call():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": "You are a pandas expert."},
                            {"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                )
            
            response = await asyncio.to_thread(api_call)
            result = json.loads(response.choices[0].message.content)
            return result.get("refined_code", initial_code), result.get("explanation", "No changes.")
        except Exception as e:
            logger.error(f"Refinement Error: {e}")
            return initial_code, f"Error refining: {e}"

    def perform_sheet_action(self, code, is_mutation=False):
        """Execute complex pandas code."""
        if self.df is None:
            return "No sheet loaded.", False

        try:
            exec_context = {"df": self.df, "pd": pd, "json": json}
            if is_mutation:
                exec(code, {}, exec_context)
                if "df" in exec_context:
                    self.df = exec_context["df"]
                return "Success: Data modified.", True
            else:
                try:
                    result = eval(code, {}, exec_context)
                except:
                    exec(f"__result__ = {code}", {}, exec_context)
                    result = exec_context.get("__result__")
                
                if isinstance(result, (pd.DataFrame, pd.Series)):
                    return result.to_markdown(), False
                return str(result), False
        except Exception as e:
            logger.error(f"Execution Error: {e}")
            return f"Error: {str(e)}", False

    async def generate_conversational_summary(self, query, action_result, action_details, search_findings=None):
        """Generate a Gemini-like descriptive summary of the action performed."""
        findings_context = f"\nWeb Search Findings: {search_findings}" if search_findings else ""
        
        prompt = f"""
        User Query: "{query}"
        Internal Action: {action_details.get('action')}
        Reasoning: {action_details.get('reason')}
        Code Executed: {action_details.get('tool_params', {}).get('code')}{findings_context}
        Result Location/Value: {action_result}
        
        Write a friendly, professional, Gemini-style summary for the chat interface. 
        Describe clearly what was done and what the final result is.
        Integrate the search findings if they were used to ensure accuracy.
        Focus on the user's intent and provide a detailed conversational summary.
        """
        try:
            def api_call():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": "You are a helpful, conversational AI sheet assistant."},
                            {"role": "user", "content": prompt}],
                    stream=False
                )
            response = await asyncio.to_thread(api_call)
            return response.choices[0].message.content
        except Exception as e:
            return f"Action outcome: {action_result}"

    async def execute_query(self, query, status_callback=None):
        """Full execution loop with descriptive summary and syntax-aware agentic flow."""
        if status_callback: await status_callback("Analyzing request...")
        
        decision = await self.route_query(query)
        action = decision.get("action")

        if action == "sheet_action":
            tool_params = decision.get("tool_params", {})
            initial_code = tool_params.get("code")
            
            if status_callback: await status_callback("Searching for correct syntax...")
            syntax_context = await self.get_pandas_syntax(query, initial_code)
            
            if status_callback: await status_callback("Refining operation...")
            refined_code, explanation = await self.refine_pandas_code(query, initial_code, syntax_context)
            
            if status_callback: await status_callback("Executing operation...")
            result, updated = self.perform_sheet_action(refined_code, tool_params.get("is_mutation", False))
            
            if status_callback: await status_callback("Summarizing results...")
            summary = await self.generate_conversational_summary(query, result, decision, search_findings=explanation)
            return summary, updated

        sheet_context = self._get_sheet_context(sample_rows=15)
        web_results = []
        if action in ["web_search", "hybrid_response"]:
            if status_callback: await status_callback("Searching the web...")
            def fetch():
                with DDGS() as ddgs:
                    return list(ddgs.text(query, max_results=5))
            web_results = await asyncio.to_thread(fetch)

        if status_callback: await status_callback("Generating response...")
        final_prompt = f"""
        You are a conversational AI assistant for spreadsheets (Gemini style).
        Answer the query in a descriptive manner based on the context.
        
        Sheet Context:
        {sheet_context}
        
        Web Results:
        {json.dumps(web_results, indent=2)}
        
        User Query: "{query}"
        """

        try:
            def api_call():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": final_prompt}],
                    stream=True,
                )
            response = await asyncio.to_thread(api_call)
            return response, False
        except Exception as e:
            logger.error(f"Final Step Error: {e}")
            return f"Error: {str(e)}", False
