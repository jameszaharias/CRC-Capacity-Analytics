import streamlit as st
import pandas as pd
import plotly.express as px
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="CRC Capacity Forecast", page_icon="📊", layout="wide")

# --- DATA LOADING & MACHINE LEARNING ---
@st.cache_resource 
def train_model(df):
    # Prepare data for Machine Learning
    le_day = LabelEncoder()
    le_weather = LabelEncoder()
    
    # --- THE FIX IS HERE ---
    # This drops any rows that are missing Occupancy, Temp, or Weather 
    # so the model has a "clean" dataset to learn from.
    train_df = df.dropna(subset=['Occupancy_Pct', 'Temperature_F', 'Weather_Condition']).copy()
    
    # Random Forest cannot read "Monday" or "Raining", so we encode them as numbers
    train_df['Day_Num'] = le_day.fit_transform(train_df['Day'])
    train_df['Weather_Num'] = le_weather.fit_transform(train_df['Weather_Condition'])
    
    # Define our Features (Inputs) and our Target (What we want to predict)
    X = train_df[['Hour', 'Day_Num', 'Temperature_F', 'Weather_Num']]
    y = train_df['Occupancy_Pct']
    
    # Train the Random Forest Regressor
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)
    
    return model, le_day, le_weather

@st.cache_data
def load_data():
    df = pd.read_csv("gt_rec_enriched.csv")
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    df['Hour'] = df['Timestamp'].dt.hour
    
    # Define chronological order for sorting and charts
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    df['Day'] = pd.Categorical(df['Day'], categories=day_order, ordered=True)
    return df

# --- APP EXECUTION ---
try:
    df = load_data()
    with st.spinner("Training Predictive Model..."):
        model, le_day, le_weather = train_model(df)
except FileNotFoundError:
    st.error("Error: Could not find 'gt_rec_enriched.csv'. Please run 'enrich_data.py' first.")
    st.stop()

# --- HEADER ---
st.title("📊 Facility Capacity & Demand Analytics")
st.markdown("Developed by **James Zaharias** | *Georgia Institute of Technology, Industrial Engineering*")

# --- SECTION 1: STRATEGIC INSIGHTS ---
st.divider()
st.subheader("💡 Operational Insights")
avg_occ = df['Occupancy_Pct'].mean()
peak_day = df.groupby('Day', observed=False)['Occupancy_Pct'].mean().idxmax()
# Logic to find the best time (lowest occupancy)
best_time = df[df['Occupancy_Pct'] < 30]['Hour'].mode().iloc[0] if not df[df['Occupancy_Pct'] < 30].empty else "Early Morning"

col1, col2, col3 = st.columns(3)
col1.info(f"**Average System Load:** {int(avg_occ)}%")
col2.warning(f"**Peak Demand Day:** {peak_day}")
col3.success(f"**Optimal Throughput Window:** ~{best_time}:00")

# --- SECTION 2: WEEKLY LOAD PROFILES ---
st.divider()
st.subheader("📈 Daily Utilization Profiles")

def is_within_hours(row):
    day = row['Day']
    hr = row['Hour']
    if day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']:
        return 5.5 <= hr <= 23
    elif day == 'Saturday':
        return 9.0 <= hr <= 22
    elif day == 'Sunday':
        return 12.0 <= hr <= 23
    return False

# Group for a cleaner average line
daily_profile = df.groupby(['Day', 'Hour'], observed=False)['Occupancy_Pct'].mean().reset_index()
daily_profile = daily_profile[daily_profile.apply(is_within_hours, axis=1)]

fig_facet = px.area(
    daily_profile, x="Hour", y="Occupancy_Pct", facet_col="Day", facet_col_wrap=4,
    color="Day", facet_row_spacing=0.15,
    labels={'Occupancy_Pct': 'Load %', 'Hour': 'Hour'},
    title="Average Capacity Utilization (Operating Hours Only)"
)
fig_facet.update_xaxes(matches=None, showticklabels=True, dtick=2, tickmode='linear')
fig_facet.update_yaxes(range=[0, 100])
fig_facet.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
fig_facet.update_layout(showlegend=False, height=700, margin=dict(t=80, b=50))
st.plotly_chart(fig_facet, use_container_width=True)

# --- SECTION 3: THE ML PREDICTOR ---
st.divider()
st.subheader("🔮 ML Demand Predictor")
st.markdown("Input specific variables below to generate a real-time occupancy forecast.")

p_col1, p_col2, p_col3, p_col4 = st.columns(4)
with p_col1:
    u_day = st.selectbox("Day of Week", options=['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'])
with p_col2:
    u_hour = st.slider("Hour of Day (24h)", 6, 23, 17)
with p_col3:
    u_temp = st.number_input("Forecasted Temp (°F)", min_value=30, max_value=105, value=70)
with p_col4:
    u_weather = st.selectbox("Weather Condition", options=df['Weather_Condition'].unique())

# Generate Prediction
input_df = pd.DataFrame({
    'Hour': [u_hour],
    'Day_Num': [le_day.transform([u_day])[0]],
    'Temperature_F': [u_temp],
    'Weather_Num': [le_weather.transform([u_weather])[0]]
})
prediction = model.predict(input_df)[0]

# Display Result
st.write(f"### Predicted System Load: **{int(prediction)}%**")
if prediction > 80:
    st.error("Status: Extreme Demand / High Resource Contention")
elif prediction > 50:
    st.warning("Status: Moderate Demand / Standard Throughput")
else:
    st.success("Status: Low Demand / Optimal Throughput")

# --- SECTION 4: ENVIRONMENTAL DRIVERS ---
st.divider()
st.subheader("🌦️ Environmental Impact Analysis")
col_a, col_b = st.columns(2)
with col_a:
    fig_temp = px.scatter(df, x='Temperature_F', y='Occupancy_Pct', trendline="ols", labels={'Occupancy_Pct': 'Occupancy %'})
    st.plotly_chart(fig_temp, use_container_width=True)
with col_b:
    fig_weather = px.box(df, x='Weather_Condition', y='Occupancy_Pct', color='Weather_Condition')
    st.plotly_chart(fig_weather, use_container_width=True)

with st.expander("View Raw Enriched Dataset"):
    st.dataframe(df)