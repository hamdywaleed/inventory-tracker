import streamlit as st
import pandas as pd
import json
import time
import threading
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

# ==========================================
# PART 1: THE DATA (JSON HANDLING)
# ==========================================
DATA_FILE = "stock.json"

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        # Default data if file doesn't exist
        default_data = {"Bottled Water": 15, "Soda": 10, "Chips": 20}
        with open(DATA_FILE, "w") as f:
            json.dump(default_data, f)
        return default_data

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

# ==========================================
# PART 2: THE WEBHOOK LISTENER (BACKGROUND)
# ==========================================
# This API runs on port 8000
api = FastAPI()

class Order(BaseModel):
    item_name: str
    quantity: int

@api.post("/webhook")
def receive_order(order: Order):
    data = load_data()
    
    if order.item_name in data:
        # Decrease stock
        data[order.item_name] = max(0, data[order.item_name] - order.quantity)
        save_data(data)
        print(f"✅ WEBHOOK: Sold {order.quantity} of {order.item_name}")
        return {"status": "success", "new_stock": data[order.item_name]}
    
    return {"status": "error", "message": "Item not found"}

def run_fastapi():
    # Run FastAPI on port 8000
    uvicorn.run(api, host="0.0.0.0", port=8000)

# Use @st.cache_resource to ensure this thread only runs ONCE
@st.cache_resource
def start_background_server():
    thread = threading.Thread(target=run_fastapi, daemon=True)
    thread.start()

# Start the background webhook server
start_background_server()

# ==========================================
# PART 3: THE DASHBOARD (FRONTEND)
# ==========================================
st.set_page_config(page_title="Live Inventory", layout="centered")

st.title("⚡ Real-Time Inventory Tracker")
st.caption("Listening for Webhooks on: http://localhost:8000/webhook")

# Auto-refresh logic (Refresh every 2 seconds to check for updates)
if st.toggle("Enable Live Updates", value=True):
    time.sleep(2)
    st.rerun()

# Load current data
stock_data = load_data()

# Check for alerts (If any stock was just updated or is low)
for item, qty in stock_data.items():
    if qty < 5:
        st.error(f"🚨 LOW STOCK ALERT: {item} has only {qty} left!")

# Display Data
col1, col2 = st.columns(2)

with col1:
    st.subheader("Current Stock")
    # Convert dict to DataFrame for display
    df = pd.DataFrame(list(stock_data.items()), columns=["Product", "Quantity"])
    st.dataframe(df, hide_index=True, use_container_width=True)

with col2:
    st.subheader("Visuals")
    st.bar_chart(df.set_index("Product"))

# Manual Test Button (To simulate an order without using curl)
st.divider()
st.subheader("🛠️ Manual Simulation")
test_item = st.selectbox("Simulate sale for:", list(stock_data.keys()))
if st.button(f"Simulate selling 1 {test_item}"):
    # Directly modify data to mimic a webhook
    stock_data[test_item] -= 1
    save_data(stock_data)
    st.success("Sold! (Wait for auto-refresh)")
