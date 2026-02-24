import os
import sys
import pandas as pd
import json

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from src.engine import SheetAgentEngine

def test_engine():
    """Verify that the engine works as expected with gpt-4.1-mini."""
    engine = SheetAgentEngine()
    
    # Load sample data
    csv_path = r"c:\Neo_Company_work\project_neo_11\queryToExcel\data\sample.csv"
    if not os.path.exists(csv_path):
        # Create a small dummy csv for testing if sample doesn't exist
        print("Creating dummy sample.csv for testing...")
        df_dummy = pd.DataFrame({
            "Product": ["Apple", "Banana", "Cherry"],
            "Sales": [100, 150, 200],
            "Cost": [50, 70, 90]
        })
        df_dummy.to_csv(csv_path, index=False)
    
    engine.load_sheet(csv_path)
    print(f"Loaded DataFrame shape: {engine.df.shape}")

    # Test Case 1: Analytical Query (Non-mutation)
    print("\n--- Test Case 1: Analytical Query ---")
    query1 = "What is the average sales?"
    decision1 = engine.route_query(query1)
    print(f"Decision: {decision1}")
    
    if decision1.get("action") == "sheet_action":
        result, updated = engine.perform_sheet_action(decision1.get("tool_params"))
        print(f"Result: {result}")
        print(f"Updated: {updated}")
    else:
        print("Expected sheet_action for analytical query.")

    # Test Case 2: Mutation (Add Row)
    print("\n--- Test Case 2: Mutation (Add Row) ---")
    query2 = "Add a row for Dragonfruit with 300 sales and 150 cost"
    decision2 = engine.route_query(query2)
    print(f"Decision: {decision2}")
    
    if decision2.get("action") == "sheet_action" and decision2.get("tool_params", {}).get("is_mutation"):
        result, updated = engine.perform_sheet_action(decision2.get("tool_params"))
        print(f"Result: {result}")
        print(f"Updated: {updated}")
        print(f"New Shape: {engine.df.shape}")
        print(f"New Tail:\n{engine.df.tail(1)}")
    else:
        print("Expected mutation for adding a row.")

    # Test Case 3: Complex Statistics
    print("\n--- Test Case 3: Complex Analytics ---")
    query3 = "Calculate the profit (Sales - Cost) for each item and give me the summary stats."
    decision3 = engine.route_query(query3)
    print(f"Decision: {decision3}")
    
    if decision3.get("action") == "sheet_action":
        result, updated = engine.perform_sheet_action(decision3.get("tool_params"))
        print(f"Result: {result}")

if __name__ == "__main__":
    test_engine()
