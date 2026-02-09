import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Set page config
st.set_page_config(page_title="Registration Dashboard", layout="wide")

# Valid columns based on header.txt
# FKProgramID,RegistrationCreatedDT,PKPersonID,SKPersonID,FirstName,LastName,FullName,DateOfBirth,MemberSinceDate,SKOwnerBSAOrgID,SKCouncilID,CouncilName,CouncilAddress,CouncilCity,CouncilState,CouncilCounty,CouncilZip,CouncilHQCity,PersonalAddress,City,state,country,Email,PhoneNumber

DATA_FILE = "Reporting_Data_with_Headers.csv"

@st.cache_data
def load_data(filepath):
    try:
        # Load data
        df = pd.read_csv(filepath)
        
        # Convert RegistrationCreatedDT to datetime
        df['RegistrationCreatedDT'] = pd.to_datetime(df['RegistrationCreatedDT'], errors='coerce')
        
        # Parse Dates
        df['DateOfBirth'] = pd.to_datetime(df['DateOfBirth'], errors='coerce')
        df['MemberSinceDate'] = pd.to_datetime(df['MemberSinceDate'], errors='coerce')

        return df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None

def main():
    st.title("Registration Dashboard")
    
    # Load Data
    with st.spinner("Loading data..."):
        df_raw = load_data(DATA_FILE)
    
    if df_raw is None:
        return

    # Sidebar Filters
    st.sidebar.header("Filters")
    
    # Date Range Filter
    # Default to data range if available, otherwise fallback
    data_min = df_raw['RegistrationCreatedDT'].min()
    data_max = df_raw['RegistrationCreatedDT'].max()
    
    if pd.isna(data_min): data_min = datetime(2000, 1, 1)
    if pd.isna(data_max): data_max = datetime.now()
    
    # Allow selection from 1900 to 2100
    min_allowed = datetime(1900, 1, 1).date()
    max_allowed = datetime(2100, 12, 31).date()

    start_date = st.sidebar.date_input("Start Date", value=data_min.date(), min_value=min_allowed, max_value=max_allowed)
    end_date = st.sidebar.date_input("End Date", value=data_max.date(), min_value=min_allowed, max_value=max_allowed)
    
    if start_date > end_date:
        st.sidebar.error("Start date must be before end date.")
    
    # Council Filter
    all_councils = sorted(list(df_raw['CouncilName'].dropna().astype(str).unique()))
    selected_councils = st.sidebar.multiselect("Select Council(s)", all_councils, default=[])
    
    # Program Filter (assuming FKProgramID is categorical)
    all_programs = sorted(list(df_raw['FKProgramID'].dropna().astype(str).unique()))
    selected_programs = st.sidebar.multiselect("Select Program(s)", all_programs, default=[])
    
    # State Filter
    all_states = sorted(list(df_raw['state'].dropna().astype(str).unique()))
    selected_states = st.sidebar.multiselect("Select State(s)", all_states, default=[])

    # Apply Filters
    df = df_raw.copy()
    
    # Filter by Date
    if start_date and end_date:
        df = df[(df['RegistrationCreatedDT'].dt.date >= start_date) & 
                (df['RegistrationCreatedDT'].dt.date <= end_date)]
    
    # Filter by Council
    if selected_councils:
        df = df[df['CouncilName'].astype(str).isin(selected_councils)]
        
    # Filter by Program
    if selected_programs:
        df = df[df['FKProgramID'].astype(str).isin(selected_programs)]
        
    # Filter by State
    if selected_states:
        df = df[df['state'].astype(str).isin(selected_states)]

    # --- KPI Section ---
    st.header("Top-Level KPIs")
    
    total_registrations = len(df)
    
    # Calculate Periods relative to Max Date in Filtered Data (or Today?)
    # Using max date in dataset as 'current' reference typically works best for static datasets
    ref_date = df['RegistrationCreatedDT'].max()
    
    if pd.isna(ref_date):
        st.warning("No date data available to calculate trends.")
        ref_date = datetime.now()

    # Last 1 Month
    last_1_month_date = ref_date - pd.DateOffset(months=1)
    last_1_month_count = len(df[df['RegistrationCreatedDT'] >= last_1_month_date])
    
    # Last 1 Year
    last_1_year_date = ref_date - pd.DateOffset(years=1)
    last_1_year_count = len(df[df['RegistrationCreatedDT'] >= last_1_year_date])
    
    # Last 2 Years
    last_2_years_date = ref_date - pd.DateOffset(years=2)
    last_2_years_count = len(df[df['RegistrationCreatedDT'] >= last_2_years_date])
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Registrations", f"{total_registrations:,}")
    col2.metric("Last 1 Month", f"{last_1_month_count:,}")
    col3.metric("Last 1 Year", f"{last_1_year_count:,}")
    col4.metric("Last 2 Years", f"{last_2_years_count:,}")
    
    st.markdown("---")

    # --- Charts Row 1: Trend & Geography ---
    col_trend, col_geo = st.columns([2, 1])
    
    with col_trend:
        st.subheader("Registration Trend Over Time")
        # Resample by Month
        df_trend = df.set_index('RegistrationCreatedDT').resample('M').size().reset_index(name='Count')
        
        # Line Chart
        fig_trend = px.line(df_trend, x='RegistrationCreatedDT', y='Count', 
                            title='Registrations by Month',
                            markers=True)
        fig_trend.update_layout(xaxis_title='Date', yaxis_title='Registrations')
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_geo:
        st.subheader("Geographical Distribution")
        
        # State Mapping Dictionary
        us_state_to_abbrev = {
            "ALABAMA": "AL", "ALASKA": "AK", "ARIZONA": "AZ", "ARKANSAS": "AR", "CALIFORNIA": "CA", "COLORADO": "CO",
            "CONNECTICUT": "CT", "DELAWARE": "DE", "FLORIDA": "FL", "GEORGIA": "GA", "HAWAII": "HI", "IDAHO": "ID",
            "ILLINOIS": "IL", "INDIANA": "IN", "IOWA": "IA", "KANSAS": "KS", "KENTUCKY": "KY", "LOUISIANA": "LA",
            "MAINE": "ME", "MARYLAND": "MD", "MASSACHUSETTS": "MA", "MICHIGAN": "MI", "MINNESOTA": "MN", "MISSISSIPPI": "MS",
            "MISSOURI": "MO", "MONTANA": "MT", "NEBRASKA": "NE", "NEVADA": "NV", "NEW HAMPSHIRE": "NH", "NEW JERSEY": "NJ",
            "NEW MEXICO": "NM", "NEW YORK": "NY", "NORTH CAROLINA": "NC", "NORTH DAKOTA": "ND", "OHIO": "OH",
            "OKLAHOMA": "OK", "OREGON": "OR", "PENNSYLVANIA": "PA", "RHODE ISLAND": "RI", "SOUTH CAROLINA": "SC",
            "SOUTH DAKOTA": "SD", "TENNESSEE": "TN", "TEXAS": "TX", "UTAH": "UT", "VERMONT": "VT", "VIRGINIA": "VA",
            "WASHINGTON": "WA", "WEST VIRGINIA": "WV", "WISCONSIN": "WI", "WYOMING": "WY", "DISTRICT OF COLUMBIA": "DC"
        }

        # By State
        df_state = df['state'].value_counts().reset_index()
        df_state.columns = ['State', 'Count']
        
        # Map full state names to abbreviations
        df_state['StateCode'] = df_state['State'].map(us_state_to_abbrev)
        
        # Choropleth Map
        fig_geo = px.choropleth(df_state, 
                                locationmode="USA-states", 
                                locations='StateCode', 
                                color='Count',
                                scope="usa",
                                hover_name='State',
                                title='Registrations by State',
                                color_continuous_scale='Blues')
        
        st.plotly_chart(fig_geo, use_container_width=True)
    
    # --- Charts Row 2: Council Insights ---
    st.subheader("Council Insights")
    
    col_council_chart, col_council_table = st.columns([2, 1])
    
    with col_council_chart:
        # Top 10 Councils
        df_council = df['CouncilName'].value_counts().reset_index()
        df_council.columns = ['CouncilName', 'Count']
        
        fig_council = px.bar(df_council.head(10), x='Count', y='CouncilName', 
                             title='Top 10 Councils by Registrations',
                             orientation='h',
                             color='Count', color_continuous_scale='Viridis')
        fig_council.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_council, use_container_width=True)
        
    with col_council_table:
        st.caption("Top Council Details")
        st.dataframe(df_council.head(10), use_container_width=True)

    # --- Data Quality Section ---
    with st.expander("Raw Data"):
        # total_rows = len(df)
        # missing_city = df['City'].isnull().sum()
        # missing_state = df['state'].isnull().sum()
        # missing_council = df['CouncilName'].isnull().sum()
        
        # dq_col1, dq_col2, dq_col3 = st.columns(3)
        # dq_col1.metric("Missing City %", f"{(missing_city/total_rows)*100:.2f}%" if total_rows else "0%")
        # dq_col2.metric("Missing State %", f"{(missing_state/total_rows)*100:.2f}%" if total_rows else "0%")
        # dq_col3.metric("Missing Council %", f"{(missing_council/total_rows)*100:.2f}%" if total_rows else "0%")
        
        if st.checkbox("Show Raw Data Sample"):
            st.dataframe(df.head(50))

if __name__ == "__main__":
    main()
