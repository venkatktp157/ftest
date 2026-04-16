import streamlit as st
import pandas as pd
import numpy as np
from scipy import stats
from groq import Groq
import plotly.express as px
import os
from dotenv import load_dotenv

# 1. Configuration & Security
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

st.set_page_config(page_title="Marine Engine F-Test Lab", layout="wide")

# CSS to Force Table Centering
st.markdown("""
    <style>
        th { text-align: center !important; }
        td { text-align: center !important; }
    </style>
""", unsafe_allow_html=True)

## --- UI Header ---
st.title("🚢 Marine Engine Variance Analyzer (F-Test)")
st.markdown("""
Standardize engine conditions and compare **Reference vs. Target** datasets using an F-Test 
to identify significant mechanical degradation or instability.
""")

## --- Sidebar: Data Loading & Filtering ---
with st.sidebar:
    st.header("1. Data Upload")
    ref_file = st.file_uploader("Upload Reference Dataset (CSV)", type="csv", key="ref")
    target_file = st.file_uploader("Upload Target Dataset (CSV)", type="csv", key="target")
    
    st.divider()
    st.header("2. Standardization Filters")
    st.info("Filter both sets to common operating windows.")
    
    # User-defined ranges for standardization
    load_min, load_max = st.slider("Engine Load Range (%)", 0, 100, (70, 85))
    weather_limit = st.slider("Max Weather (Beaufort Scale)", 0, 9, 3)

    st.divider()
    st.header("3. Statistical Sensitivity")
    # Alpha slider: Common values are 0.01, 0.05, 0.10
    alpha = st.select_slider(
        "Significance Level (Alpha)",
        options=[0.01, 0.05, 0.10],
        value=0.05,
        help="0.01 = 99% Confidence (Strict), 0.05 = 95% Confidence (Standard), 0.10 = 90% Confidence (Sensitive)"
    )
    
## --- Main Logic ---
if ref_file and target_file:
    # Load Data
    df_ref = pd.read_csv(ref_file)
    df_target = pd.read_csv(target_file)
    
    # Standardizing conditions function
    def filter_data(df):
        # Assumes columns: 'Consumption', 'Load_Pct', 'Weather_Beaufort'
        return df[
            (df['Load_Pct'] >= load_min) & 
            (df['Load_Pct'] <= load_max) & 
            (df['Windforce_BF'] <= weather_limit)
        ].copy()

    df_ref_f = filter_data(df_ref)
    df_target_f = filter_data(df_target)

    if df_ref_f.empty or df_target_f.empty:
        st.error("Zero records found for the selected filter range. Please broaden your sliders.")
    else:
        # 2. Descriptive Analysis (Post-Filtering)
        st.subheader("📊 Post-Filtering Descriptive Analysis")
        
        # Calculate extended descriptive stats
        def get_detailed_stats(series):
            n = len(series)
            return {
                "Count": n,
                "Degrees of Freedom (df)": n - 1,
                "Mean": series.mean(),
                "Median": series.median(),
                "Mode": series.mode()[0] if not series.mode().empty else np.nan,
                "Std Dev": series.std(),
                "Variance": series.var(),
                "CV (%)": (series.std() / series.mean()) * 100,
                "Skewness": series.skew(),
                "Kurtosis": series.kurtosis(),
                "Min": series.min(),
                "Max": series.max()
            }

        desc_ref = get_detailed_stats(df_ref_f['FOC_kg/hr'])
        desc_target = get_detailed_stats(df_target_f['FOC_kg/hr'])
        
        desc_df = pd.DataFrame({"Reference Set": desc_ref, "Target Set": desc_target})

        # --- CENTERING LOGIC FOR TABLE ---
        # We use .set_properties to align text and headers to the center
        styled_df = desc_df.style.format("{:.2f}").set_properties(**{
            'text-align': 'center'
        }).set_table_styles([
            dict(selector='th', props=[('text-align', 'center')])
        ])       

        st.table(styled_df)              
        
        with st.expander("How to interpret these values?"):
            st.markdown("""
            * **CV (%)**: Values > 5% in 'Good Weather' often indicate governor hunting or fuel rack instability.
            * **Skewness**: If positive, the engine is experiencing frequent 'high-consumption' spikes.
            * **Kurtosis**: High values ( > 3) suggest frequent outliers or 'noise' in the fuel system.
            """)

        # 3. Statistical Calculation (F-Test)
        var_ref = df_ref_f['FOC_kg/hr'].var()
        var_target = df_target_f['FOC_kg/hr'].var()
        
        # --- ADJUSTED F-TEST LOGIC ---
        # Statistically, F is s_max / s_min. 
        # We calculate it this way for the P-value, but report the ratio relative to baseline.
        s_max, s_min = (var_target, var_ref) if var_target > var_ref else (var_ref, var_target)
        df_max, df_min = (len(df_target_f)-1, len(df_ref_f)-1) if var_target > var_ref else (len(df_ref_f)-1, len(df_target_f)-1)
        
        f_ratio = s_max / s_min
        p_value = 1 - stats.f.cdf(f_ratio, df_max, df_min)

        # --- F-Critical Value ---
        f_critical = stats.f.ppf(1 - alpha, df_max, df_min)
        
        performance_ratio = var_target / var_ref

        # Effect Size for Means (Cohen's d)
        # Measures how much the average consumption shifted in terms of standard deviations
        pooled_std = np.sqrt((var_ref + var_target) / 2)
        cohens_d = (desc_target['Mean'] - desc_ref['Mean']) / pooled_std

        # 2. Effect Size for Variance (Variance Ratio)
        # This is essentially your performance_ratio, but we categorize it
        effect_size_var = performance_ratio
        
        # UI Table
        stats_df = pd.DataFrame({
            "Metric": ["Mean", "Variance", "CV (%)", "Skewness"],
            "Reference (Baseline)": [df_ref_f['FOC_kg/hr'].mean(), var_ref, (df_ref_f['FOC_kg/hr'].std()/df_ref_f['FOC_kg/hr'].mean())*100, df_ref_f['FOC_kg/hr'].skew()],
            "Target (Current)": [df_target_f['FOC_kg/hr'].mean(), var_target, (df_target_f['FOC_kg/hr'].std()/df_target_f['FOC_kg/hr'].mean())*100, df_target_f['FOC_kg/hr'].skew()]
        }).set_index("Metric")
        
        st.subheader("📊 Standardized Data Profile")
        st.table(stats_df.style.format("{:.2f}"))

        col1, col2 = st.columns([1,3])
        with col1:
            st.metric("Condition Variance Ratio", f"{performance_ratio:.3f}x", 
                      delta=f"{((performance_ratio-1)*100):.1f}% Change")
            st.write(f"**Statistical F-Stat:** {f_ratio:.3f}")
            st.write(f"**F-Critical Value:** {f_critical:.4f}")
            st.write(f"**P-Value:** {p_value:.6f}")
        
        with col2:
            st.subheader("Effect Size")            
            # Adding Cohen's d for Mean Shift
            st.metric("Effect Size (Cohen's d)", f"{cohens_d:.2f}")         

            with st.expander("How to interpret these values?"):
                st.markdown("""
                * Cohen’s $d$ measures the distance between the means of your Reference and Target datasets in units of standard deviation.
                * 0.20- Small - Negligible change; likely due to minor fuel quality variations.
                * 0.50 - Medium - Noticeable shift; might indicate slight hull fouling or steady wear.
                * 0.80+ - Large - Significant shift; indicates a major change in engine resistance or load.
                  
                Magnitude Matters:
                * -0.2: Negligible decrease in consumption.
                * -0.5: Moderate improvement in efficiency.
                * -0.8 or lower: Major efficiency gain.
            """)    

            with st.expander("Contrast with Variance & Interpretation?"):
                st.markdown("""
                ** Scenario: Ideal 
                * Cohen's d (Mean): Negative (Lower FOC kg/hr)
                * Variance Ratio (Stability): < 1.0 (More Stable/Less 'Noise')
                * Interpretation: Engine is performing better with less variability. Likely a successful overhaul or improved governor calibration.
                            
                ** Scenario: Confusing
                * Cohen's d (Mean): Negative (Lower FOC kg/hr)
                * Variance Ratio (Stability): > 1.0 (High 'Noise')
                * Interpretation: The engine is consuming less on average, but hunting or surging. Potential governor issue despite low load.

                ** Scenario: Concerning
                * Cohen's d (Mean): Positive (Higher FOC kg/hr)
                * Variance Ratio (Stability): > 1.0 (High 'Noise')
                * Interpretation: Engine is consuming more on average and is unstable. Strong indication of mechanical degradation. Deterioration.                                  
            """)              
        
            # Logic for Interpretation
            if abs(cohens_d) > 0.8:
                st.warning("⚠️ Large shift in Mean Consumption detected.")
            if performance_ratio > 2.0:
                st.error("🚨 Excessive Increase in 'Noise' (Variance).")

        if p_value < alpha:
            st.error("🚨 SIGNIFICANT MECHANICAL SIGNATURE CHANGE DETECTED.")   
            st.error("REJECT NULL HYPOTHESIS THAT THERE IS NO SIGNIFICANT DIFFERENCE BETWEEN TWO DATASETS.")
        else:
            st.success("✅ STABLE OR INSIGNIFICANT VARIANCE.")
            st.success("FAIL TO REJECT NULL HYPOTHESIS. NO SIGNIFICANT DIFFERENCE IN VARIANCE DETECTED.")        

        #Plotting the distribution of fuel consumption for both datasets
        df_ref_f['Dataset'] = 'Reference'
        df_target_f['Dataset'] = 'Target'
        combined = pd.concat([df_ref_f, df_target_f])
        
        fig = px.violin(combined, x="Dataset", y="FOC_kg/hr", color="Dataset", 
                    box=True, points="all", title="Consumption Distribution Spread")
        st.plotly_chart(fig, use_container_width=True)                 
        
        ## --- AI Technical Inference ---
        st.divider()
        if st.button("Generate Technical Inference"):
            if not GROQ_API_KEY:
                st.error("Groq API Key missing in .env file. Please check your configuration.")
            else:
                client = Groq(api_key=GROQ_API_KEY)
                
                # Context-aware prompt based on the F-Test directionality
                prompt = f"""
                Act as a Chief Marine Engineer and Data Scientist. 
                Analyze the following engine fuel consumption performance data.

                STANDARDIZATION CRITERIA (The noise from load and weather has been removed):
                - Operating Load Window: {load_min}% to {load_max}%
                - Weather Limit: < Beaufort {weather_limit} (Good Weather Only)

                STATISTICAL COMPARISON (Reference vs. Target):
                - Reference Variance (Baseline): {var_ref:.4f}
                - Target Variance (Current): {var_target:.4f}
                - Condition Variance Ratio (Target/Ref): {performance_ratio:.3f}
                - Statistical F-Stat (MaxVar/MinVar): {f_ratio:.3f}
                - P-Value: {p_value:.6f}
                - Target Skewness: {df_target_f['FOC_kg/hr'].skew():.2f}
                - Alpha Selection: {alpha}
                
                EFFECT SIZE & MAGNITUDE:
                - Variance Ratio (Effect Size): {performance_ratio:.3f}x 
                - Cohen's d (Mean Shift): {cohens_d:.2f}
                
                DIAGNOSTIC REQUIREMENTS:
                1. Based on the chosen Alpha of {alpha}, determine if the P-Value ({p_value:.6f}) confirms a statistically significant change.
                2. Explain if F-Stat ({f_ratio:.4f}) exceeding F-Critical ({f_critical:.4f}) indicates a mechanical fault.
                3. Significance vs. Magnitude: Even if P < {alpha}, is the Effect Size ({performance_ratio:.3f}x) large enough to warrant an immediate engine teardown?
                4. Distinguish between a 'Mean Shift' (Cohen's d) suggesting increased resistance/load and a 'Variance Shift' suggesting mechanical instability.
                5. Mechanical Interpretation: 
                   - If the Ratio > 1: Explain why variance increased despite steady load/weather. Focus on mechanical hunting, fuel pump timing inconsistency, or injector wear.
                   - If the Ratio < 1: Determine if this suggests a successful overhaul or improved governor calibration.
                6. Data Shape: Comment on Skewness (e.g., if positive, are we seeing intermittent high-consumption 'spikes'?).
                7. Decision Tree: Provide 3 prioritized inspection steps for the engine room crew.
                """

                with st.spinner("AI analyzing mechanical signatures..."):
                    try:
                        response = client.chat.completions.create(
                            model="llama-3.3-70b-versatile",
                            messages=[{"role": "user", "content": prompt}],
                            temperature=0.1  # Low temperature for technical precision
                        )
                        st.info("### 🛠️ AI Technical Inference")
                        st.markdown(response.choices[0].message.content)
                    except Exception as e:
                        st.error(f"AI Inference failed: {e}")

else:
    st.info("Waiting for both Reference and Target CSV files to be uploaded...")