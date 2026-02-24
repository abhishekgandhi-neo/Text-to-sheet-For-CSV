import os
import sys
import json
import pandas as pd
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.engine import SheetAgentEngine

def test_engine_flow():
    load_dotenv()
    engine = SheetAgentEngine()
    
    # Load sample data
    csv_path = r"c:\Neo_Company_work\project_neo_11\queryToExcel\data\sample.csv"
    if not os.path.exists(csv_path):
        # Create a dummy sample if missing
        df = pd.DataFrame({
            "Name": ["Alice", "Bob", "Charlie"],
            "Department": ["HR", "Engineering", "Marketing"],
            "Salary": [50000, 70000, 60000],
            "JoinDate": ["2020-01-01", "2019-05-15", "2021-03-20"]
        })
        df.to_csv(csv_path, index=False)
    
    engine.load_sheet(csv_path)
    
    def status_callback(status):
        print(f"[STATUS UPDATE]: {status}")

    # Complex Query: Add a new column 'Bonus' which is 10% of Salary if Salary > 55000, else 5%
    # This should trigger syntax search for pandas conditional column addition
    query = "Add a new column 'Bonus' which is 10% of 'Salary' if the salary is more than 55000, otherwise it should be 5% of the salary."
    
    print(f"\n--- Testing Query: {query} ---")
    summary, updated = engine.execute_query(query, status_callback=status_callback)
    
    print("\n--- Final Summary ---")
    print(summary)
    
    if updated:
        print("\n--- Updated DataFrame Head ---")
        print(engine.df.head())
        # Check if Bonus column exists
        if 'Bonus' in engine.df.columns:
            print("SUCCESS: 'Bonus' column added accurately.")
        else:
            print("FAILURE: 'Bonus' column missing.")

    # Validation Queries to check if it beats baseline
    query2 = "What is the average bonus for the Engineering department?"
    print(f"\n--- Testing Query: {query2} ---")
    summary2, updated2 = engine.execute_query(query2, status_callback=status_callback)
    print("\n--- Final Summary ---")
    if hasattr(summary2, '__iter__') and not isinstance(summary2, str):
        # Handle generator
        full_text = ""
        for chunk in summary2:
            if hasattr(chunk, 'choices') and chunk.choices[0].delta.content:
                full_text += chunk.choices[0].delta.content
        print(full_text)
    else:
        print(summary2)

if __name__ == "__main__":
    test_engine_flow()
