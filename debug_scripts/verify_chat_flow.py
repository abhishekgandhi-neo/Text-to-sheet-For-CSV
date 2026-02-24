import os
import sys
import json

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.engine import SheetAgentEngine

def verify():
    engine = SheetAgentEngine()
    csv_path = r"c:\Neo_Company_work\project_neo_11\queryToExcel\data\sample.csv"
    
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} not found.")
        return

    print(f"--- Loading Sheet: {csv_path} ---")
    engine.load_sheet(csv_path)
    
    # Test 1: Summary query
    print("\n--- Test 1: Summary Query ---")
    query1 = "Give me a summary of the sheet"
    result1, updated1 = engine.execute_query(query1)
    
    # Handle streaming vs string
    if isinstance(result1, str):
        print(f"Summary Response:\n{result1}")
    else:
        print("Summary Response (Streaming started):")
        full_text = ""
        for chunk in result1:
            if hasattr(chunk, 'choices') and chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)
                full_text += chunk.choices[0].delta.content
        print("\n(Streaming finished)")

    # Test 2: Mutation query
    print("\n--- Test 2: Mutation Query ---")
    query2 = "Add 50 to the stock of 'iPhone 15' and explain what you did"
    result2, updated2 = engine.execute_query(query2)
    
    if isinstance(result2, str):
        print(f"Mutation Response:\n{result2}")
    else:
        print("Mutation Response (Streaming started):")
        for chunk in result2:
            if hasattr(chunk, 'choices') and chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)
        print("\n(Streaming finished)")
    
    print(f"Updated status: {updated2}")
    if updated2:
        print("Verifying change in DF...")
        iphone_stock = engine.df[engine.df['Name'] == 'iPhone 15']['Stock'].values[0]
        print(f"New iPhone 15 Stock: {iphone_stock}")

if __name__ == "__main__":
    verify()
