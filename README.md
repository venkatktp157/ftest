# Marine Engine Analyzer
A Streamlit app to compare engine performance using F-Test statistics.

## Setup
1. Install requirements: `pip install -r requirements.txt`
2. Add your Groq API Key to a `.env` file.
3. Run the app: `streamlit run ftest_app.py`

marine_engine_analyzer/
├── .env                # Private API keys (Excluded by .gitignore)
├── .gitignore          # Tells Git which files to ignore
├── README.md           # Project documentation and setup instructions
├── requirements.txt    # List of Python libraries to install
├── ftest_app.py        # Your main Streamlit application code
└── data/               # (Optional) Folder to store sample CSV files
    ├── reference.csv
    └── target.csv

This summary consolidates the statistical and engineering metrics used in your **Marine Engine Condition Lab**. These KPIs allow you to distinguish between "normal" operation and genuine mechanical signatures of deterioration.

---

## 🛠️ Statistical Significance Metrics (The "Referees")

These metrics determine if the changes you see are real or just random "noise."

| KPI | Formula / Logic | Interpretation |
| :--- | :--- | :--- |
| **P-Value** | Probability Result | If **P < Alpha**, the change is statistically significant. There is less than a 5% (or 1%) chance this was a fluke. |
| **F-Statistic** | $Var_{max} / Var_{min}$ | The raw ratio used for math. If this is much higher than the F-Critical, the engine's behavior has fundamentally shifted. |
| **F-Critical** | Dist. Threshold | The "Line in the Sand." If F-Stat > F-Critical, you **Reject the Null Hypothesis** (confirming a change exists). |
| **Alpha ($\alpha$)** | User Input | Your "Threshold of Doubt." A lower Alpha (0.01) makes the test stricter; a higher Alpha (0.10) makes it more sensitive. |

---

## 📈 Magnitude & Health Metrics (The "Diagnostics")

These metrics tell you how **large** the change is and in what **direction** (Better vs. Worse).

### 1. Performance Ratio (Variance Ratio)
* **Formula:** $Var_{Target} / Var_{Reference}$
* **Significance:** Measures the shift in "mechanical jitter" or stability.
* **Thresholds:**
    * **< 1.0:** Condition Improved (e.g., post-overhaul or new injectors).
    * **1.5 to 2.5:** **Medium Effect.** Early warning of governor wear or fuel rack play.
    * **> 2.5:** **Large Effect.** Severe instability; high risk of mechanical failure or "hunting."

### 2. Cohen’s $d$ (Effect Size for Means)
* **Formula:** $(Mean_{Tar} - Mean_{Ref}) / \text{Pooled StdDev}$
* **Significance:** Measures the magnitude of the shift in average fuel consumption.
* **Directional Meaning:**
    * **Positive (+):** Increased fuel consumption (Hull fouling, engine resistance).
    * **Negative (-):** Decreased fuel consumption (**Efficiency gain**).
* **Thresholds:** 0.2 (Small), 0.5 (Medium), 0.8 (Large).

### 3. Skewness
* **Significance:** Measures the "asymmetry" of the data distribution.
* **Positive Skew:** Indicates the engine is frequently "spiking" into high-consumption cycles. Often suggests **intermittent combustion faults** or sticky fuel valves.

---

## 📋 Data Quality Metrics

| KPI | Significance |
| :--- | :--- |
| **Degrees of Freedom ($df$)** | Derived from sample size ($n-1$). High $df$ means your conclusions are more reliable. Low $df$ (< 30) means the results should be treated with caution. |
| **CV (%)** | Coefficient of Variation. Measures relative dispersion. In standardized good weather, a CV jump from 1% to 5% is a major red flag for control system stability. |

---

> **Engineer's Rule of Thumb:** > * **Statistically Significant (P < Alpha)** + **Large Effect Size (Ratio > 2.5)** = **Open and Inspect.**
> * **Statistically Significant** + **Small Effect Size** = **Monitor and Trend.**
> * **Not Significant** = **Maintain current schedule.**    