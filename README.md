# 📊 Campus Facility Demand & Capacity Analytics

### Developed by James Zaharias
**Georgia Institute of Technology | Industrial Engineering**

This project provides a real-time decision support system for campus facility management. By integrating live web scraping with environmental data (weather), the application models and predicts facility occupancy to optimize throughput and reduce resource contention.

## 🚀 Key Features
* **Predictive ML Model:** Utilizes a Random Forest Regressor to forecast occupancy based on day, time, and weather.
* **Live Data Enrichment:** Automatically fetches historical weather data via Open-Meteo API to correlate environmental factors with user behavior.
* **IE Dashboard:** A Streamlit-based interface visualizing weekly load profiles and "Optimal Throughput Windows."
* **Dynamic Visualizations:** Facetted demand curves and box plots to analyze variance in facility utilization.

## 🛠️ Tech Stack
* **Language:** Python 3.x
* **Libraries:** Streamlit, Pandas, Scikit-Learn, Plotly, Requests
* **Data Source:** Live web scraping of GT Campus Recreation Center (CRC) occupancy.

## 📈 Operational Insights
The model identifies peak risk periods (e.g., Tuesdays at 5 PM) and suggests optimal usage windows to maximize system efficiency for student athletes and facility staff.