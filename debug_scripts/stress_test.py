import pandas as pd
import numpy as np
import os
import sys
import time

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.engine import SheetAgentEngine

def conduct_stress_test():
    """Generate a large CSV and verify performance and accuracy of gpt-4.1-mini."""
    csv_path = r"c:\Neo_Company_work\project_neo_11\queryToExcel\data\stress_test.csv"
    
    # 1. Generate large dataset (10,000 rows, multiple columns)
    print("Generating large dataset...")
    n_rows = 10000
    df = pd.DataFrame({
        'TransactionID': range(1000, 1000 + n_rows),
        'Date': pd.date_range(start='2020-01-01', periods=n_rows, freq='H'),
        'Category': np.random.choice(['Electronics', 'Clothing', 'Home', 'Beauty', 'Outdoors'], n_rows),
        'Sales': np.random.uniform(10, 500, n_rows),
        'Quantity': np.random.randint(1, 10, n_rows),
        'Region': np.random.choice(['North', 'South', 'East', 'West'], n_rows)
    })
    df['TotalCost'] = df['Sales'] * 0.7 * df['Quantity']
    df.to_csv(csv_path, index=False)
    print(f"Dataset saved to {csv_path} ({os.path.getsize(csv_path) / 1024:.2f} KB)")

    # 2. Initialize Engine
    engine = SheetAgentEngine()
    engine.load_sheet(csv_path)

    # 3. Test Complex Queries
    queries = [
        "What is the total sales for the 'Electronics' category in the 'North' region?",
        "Calculate a new column 'Profit' as 'Sales' * 'Quantity' - 'TotalCost' and tell me the top 5 most profitable transactions.",
        "Group the data by 'Region' and 'Category' and find the mean sales for each group.",
        "Find any transactions where Sales > 450 and Quantity < 2, and return their count."
    ]

    for i, query in enumerate(queries):
        print(f"\n--- Stress Test Query {i+1}: {query} ---")
        start_time = time.time()
        
        decision = engine.route_query(query)
        print(f"Decision Action: {decision.get('action')}")
        
        if decision.get("action") == "sheet_action":
            result, updated = engine.perform_sheet_action(decision.get("tool_params"))
            elapsed = time.time() - start_time
            print(f"Time Taken: {elapsed:.2f}s")
            print(f"Result (truncated):\n{str(result)[:500]}...")
            if updated:
                print("Sheet was mutated.")
        else:
            # For non-sheet_action, we run the full stream
            response, updated = engine.execute_query(query)
            full_resp = ""
            for chunk in response:
                if hasattr(chunk, 'choices') and chunk.choices[0].delta.content:
                    full_resp += chunk.choices[0].delta.content
            elapsed = time.time() - start_time
            print(f"Time Taken: {elapsed:.2f}s")
            print(f"AI Response:\n{full_resp[:500]}...")

    # 4. Clean up stress test file
    # os.remove(csv_path)
    print("\nStress test completed.")

if __name__ == "__main__":
    conduct_stress_test()
