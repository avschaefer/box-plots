import streamlit as st
import pandas as pd
import plotly.express as px
import os

def load_and_clean_data(uploaded_file):
    """
    Reads the Excel file, cleans it, and classifies columns.
    Returns: df, numeric_cols, categorical_cols
    """
    try:
        try:
            df = pd.read_excel(uploaded_file, sheet_name='Data-Entry', engine='openpyxl')
        except ValueError:
            df = pd.read_excel(uploaded_file, engine='openpyxl')
            st.warning("Sheet 'Data-Entry' not found. Loaded the first sheet instead.")

        df.dropna(how='all', inplace=True)

        # predefined known columns
        potential_numeric = ['Weight', 'Volume', 'Density', 'Viscosity']
        
        # Force known numeric types
        numeric_cols = []
        for col in potential_numeric:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                numeric_cols.append(col)
        
        # Force Volume_Target to string
        if 'Volume_Target' in df.columns:
            df['Volume_Target'] = df['Volume_Target'].astype(str)
            df['Volume_Target'] = df['Volume_Target'].apply(lambda x: x.replace('.0', '') if x.endswith('.0') else x)

        # Identify categorical columns (object/string or date)
        # We start with specific ones requested, but can also auto-detect others
        potential_categorical = ['Fluid', 'Device', 'Volume_Target', 'Operator', 'Date']
        categorical_cols = [c for c in potential_categorical if c in df.columns]

        return df, numeric_cols, categorical_cols

    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None, [], []

def main():
    st.set_page_config(page_title="Box Plot Configurator", layout="wide")
    st.title("Box Plot Configurator")

    # --- Sidebar: Control Panel ---
    st.sidebar.header("Configuration")
    
    # Upload
    uploaded_file = st.sidebar.file_uploader("Upload Excel File", type=["xlsx"])
    if not uploaded_file:
        if os.path.exists("date-entry.xlsx"):
            uploaded_file = "date-entry.xlsx"
            st.sidebar.info("Using default file: date-entry.xlsx")
        else:
            st.warning("Please upload an Excel file.")
            st.stop()

    df, numeric_cols, categorical_cols = load_and_clean_data(uploaded_file)
    if df is None:
        st.stop()
    
    if not numeric_cols:
        st.error("No numeric columns found (Weight, Volume, Density, Viscosity).")
        st.stop()
    if not categorical_cols:
        st.error("No categorical columns found (Fluid, Device, Volume_Target, Operator, Date).")
        st.stop()

    # --- Section A: Data Mapping ---
    with st.sidebar.expander("Section A: Data Mapping", expanded=True):
        y_axis_col = st.radio("Y-Axis (Metric)", numeric_cols)
        
        # Default indices for selection convenience
        idx_outer = 0
        idx_inner = 1 if len(categorical_cols) > 1 else 0
        
        x_axis_col = st.selectbox("X-Axis (Outer Group)", categorical_cols, index=idx_outer)
        color_col = st.selectbox("Sub-Group (Inner Color)", categorical_cols, index=idx_inner)

    # --- Section B: Chart Text & Labels ---
    with st.sidebar.expander("Section B: Labels"):
        chart_title = st.text_input("Chart Title", f"{y_axis_col} by {x_axis_col}")
        x_label = st.text_input("X-Axis Label", x_axis_col)
        y_label = st.text_input("Y-Axis Label", y_axis_col)
        legend_title = st.text_input("Legend Title", color_col)

    # --- Section C: Visual Styling ---
    with st.sidebar.expander("Section C: Styling"):
        # Extract available Plotly quantitative colors
        # Just hardcoding a few common ones for simplicity
        palettes = {
            "Plotly": px.colors.qualitative.Plotly,
            "Viridis": px.colors.sequential.Viridis, 
            "Pastel": px.colors.qualitative.Pastel,
            "G10": px.colors.qualitative.G10
        }
        selected_palette_name = st.selectbox("Color Palette", list(palettes.keys()))
        selected_palette = palettes[selected_palette_name]
        
        points_display = st.radio("Point Display", ["All Points", "Outliers Only", "None"])
        points_map = {"All Points": "all", "Outliers Only": "outliers", "None": False}
        
        notched = st.checkbox("Notched Box", value=False)

    # --- Section D: Dimensions & Scaling ---
    with st.sidebar.expander("Section D: Dimensions"):
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            chart_width = st.number_input("Width (px)", value=800, step=50)
        with col_d2:
            chart_height = st.number_input("Height (px)", value=600, step=50)
            
        use_log = st.radio("Y-Axis Scale", ["Linear", "Logarithmic"]) == "Logarithmic"
        
        use_manual_range = st.checkbox("Manual Y-Range")
        if use_manual_range:
            c_min, c_max = st.columns(2)
            y_min = c_min.number_input("Min", value=0.0)
            y_max = c_max.number_input("Max", value=100.0)
            y_range = [y_min, y_max]
        else:
            y_range = None

    # --- Main Page: Visualization ---
    
    # Build hover data
    hover_data = []
    if 'Comments' in df.columns:
        hover_data.append('Comments')
    
    try:
        fig = px.box(
            df,
            x=x_axis_col,
            y=y_axis_col,
            color=color_col,
            points=points_map[points_display],
            notched=notched,
            hover_data=hover_data,
            color_discrete_sequence=selected_palette if selected_palette_name in ["Plotly", "Pastel", "G10"] else None,
            # For sequential colors like Viridis, we might need a different approach or just pass the list, 
            # but px.box handles color_discrete_sequence well for categories.
            log_y=use_log,
            width=chart_width,
            height=chart_height,
            title=chart_title
        )
        
        # Apply labels and layout updates
        fig.update_layout(
            xaxis_title=x_label,
            yaxis_title=y_label,
            legend_title=legend_title
        )
        
        if y_range:
            fig.update_yaxes(range=y_range)
            
        st.plotly_chart(fig)
        
        # Configuration Note
        st.caption(f"Configuration: Grouping by {x_axis_col} > {color_col}. N={len(df)} samples.")
        
    except Exception as e:
        st.error(f"Error creating plot: {e}")

if __name__ == "__main__":
    main()
