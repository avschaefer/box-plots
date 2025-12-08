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
        
        # Handle Target Volume column (check both possible names - updated to handle space)
        target_volume_col = None
        for col_name in ['Target Volume', 'Target_Volume', 'Volume_Target', 'TARGET VOLUME']:
            if col_name in df.columns:
                target_volume_col = col_name
                df[target_volume_col] = df[target_volume_col].astype(str)
                df[target_volume_col] = df[target_volume_col].apply(lambda x: x.replace('.0', '') if x.endswith('.0') else x)
                break

        # Identify categorical columns (object/string) - Explicitly excluding Date per requirements
        # Check for various possible column name variations
        potential_categorical = ['Fluid', 'Device', 'Operator']
        if target_volume_col:
            potential_categorical.append(target_volume_col)
        
        # Find matching columns (case-insensitive check)
        categorical_cols = []
        df_cols_lower = {col.lower(): col for col in df.columns}
        for cat in potential_categorical:
            if cat in df.columns:
                categorical_cols.append(cat)
            elif cat.lower() in df_cols_lower:
                categorical_cols.append(df_cols_lower[cat.lower()])

        return df, numeric_cols, categorical_cols

    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None, [], []

def main():
    st.set_page_config(page_title="Box Plot Generator", layout="wide")
    
    # --- Sidebar: Control Panel ---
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
    
    if 'Volume' not in numeric_cols:
        st.error("'Volume' column is missing from the data.")
        st.stop()
    
    if not categorical_cols:
        st.error("No categorical columns found (Fluid, Device, Target_Volume, Operator).")
        st.stop()
    
    # --- Experiment ID Filter ---
    experiment_id_col = None
    for col_name in ['Experiment ID', 'Experiment_ID', 'ExperimentID']:
        if col_name in df.columns:
            experiment_id_col = col_name
            break
    
    if experiment_id_col:
        # Get unique Experiment IDs
        unique_experiment_ids = sorted(df[experiment_id_col].unique())
        
        # Convert to string for consistent handling
        unique_experiment_ids = [str(id) for id in unique_experiment_ids]
        
        # Filter by Experiment ID - start with no selection
        selected_experiment_ids = st.sidebar.multiselect(
            "Experiment ID",
            options=unique_experiment_ids,
            default=[],  # Start with no selection - user must select
            help="Select one or more Experiment IDs to filter the data"
        )
        
        if not selected_experiment_ids:
            st.warning("Please select at least one Experiment ID to view data.")
            st.stop()
        
        # Filter dataframe by selected Experiment IDs
        df = df[df[experiment_id_col].astype(str).isin(selected_experiment_ids)]
        
        if len(df) == 0:
            st.error("No data found for the selected Experiment ID(s).")
            st.stop()

    # Create display names for categorical columns (replace underscores with spaces)
    def format_column_name(col_name):
        """Replace underscores with spaces for display"""
        return col_name.replace('_', ' ')
    
    categorical_cols_display = [format_column_name(col) for col in categorical_cols]
    
    # Create mapping from display name back to actual column name
    display_to_actual = {format_column_name(col): col for col in categorical_cols}

    # --- Section A: Data Mapping ---
    with st.sidebar.expander("Section A: Grouping", expanded=True):
        # Y-Axis is hardcoded to Volume
        # Default: Outer Group = Target Volume, Inner Group = Operator
        idx_outer = 0
        idx_inner = 0
        
        # Find Target Volume column for outer group (check various possible names - updated to handle space)
        target_volume_idx = None
        for col_name in ['Target Volume', 'Target_Volume', 'Volume_Target', 'TARGET VOLUME']:
            if col_name in categorical_cols:
                target_volume_idx = categorical_cols.index(col_name)
                break
        
        # Find Operator column for inner group
        operator_idx = None
        if 'Operator' in categorical_cols:
            operator_idx = categorical_cols.index('Operator')
        
        # Set defaults
        if target_volume_idx is not None:
            idx_outer = target_volume_idx
        
        if operator_idx is not None:
            idx_inner = operator_idx
        elif len(categorical_cols) > 1:
            # Fallback: use first available column that's not the outer group
            idx_inner = 1 if idx_outer == 0 else 0
        
        x_axis_col_display = st.selectbox("Outer Group", categorical_cols_display, index=idx_outer)
        color_col_display = st.selectbox("Inner Group", categorical_cols_display, index=idx_inner)
        
        # Convert display names back to actual column names
        x_axis_col = display_to_actual[x_axis_col_display]
        color_col = display_to_actual[color_col_display]

    # --- Section B: Chart Text & Labels ---
    with st.sidebar.expander("Section B: Labels"):
        chart_title = st.text_input("Chart Title", f"Volume by {x_axis_col_display}")
        
        # Get unique values for labeling
        outer_group_values = sorted(df[x_axis_col].unique())
        inner_group_values = sorted(df[color_col].unique())
        
        st.markdown("**Outer Group Labels**")
        outer_group_labels = {}
        for val in outer_group_values:
            default_label = f"{x_axis_col_display} {val}"
            outer_group_labels[val] = st.text_input(
                f"Label for '{val}'",
                value=default_label,
                key=f"outer_label_{val}"
            )
        
        st.markdown("**Inner Group Labels**")
        inner_group_labels = {}
        for val in inner_group_values:
            default_label = f"{color_col_display} {val}"
            inner_group_labels[val] = st.text_input(
                f"Label for '{val}'",
                value=default_label,
                key=f"inner_label_{val}"
            )
        
        y_label = st.text_input("Y-Axis Label", "Volume")

    # --- Section C: Visual Styling ---
    with st.sidebar.expander("Section C: Styling", expanded=True):
        points_display = st.radio("Point Display", ["All Points", "Outliers Only", "None"])
        points_map = {"All Points": "all", "Outliers Only": "outliers", "None": False}
        
        notched = st.checkbox("Notched Box", value=False)
        
        st.markdown("### Color Mapping")
        
        # G10 Palette - use actual G10 colors but exclude yellow and cyan
        # G10 colors: #3366CC, #DC3912, #FF9900, #109618, #990099, #0099C6, #DD4477, #66AA00, #B82E2E, #316395
        # Exclude: #0099C6 (cyan), #66AA00 (lime/yellow-green - yellow-ish)
        # Reordered: Blue, Green first (default colors), then Red, Orange, Purple, Pink
        g10_colors_hex = [
            "#3366CC",  # Blue
            "#109618",  # Green
            "#DC3912",  # Red
            "#FF9900",  # Orange
            "#990099",  # Purple
            "#DD4477"   # Pink
        ]
        
        # Map G10 hex colors to readable names
        g10_color_names = {
            "#3366CC": "Blue",
            "#109618": "Green",
            "#DC3912": "Red",
            "#FF9900": "Orange",
            "#990099": "Purple",
            "#DD4477": "Pink"
        }
        
        st.markdown("**Legend Colors**")
        
        # Get unique values for the color group
        unique_groups = sorted(df[color_col].unique())
        
        # Limit to maximum 6 groups
        if len(unique_groups) > 6:
            st.warning(f"Only the first 6 groups will be displayed. Found {len(unique_groups)} groups.")
            unique_groups = unique_groups[:6]
        
        color_map = {}
        
        for i, group in enumerate(unique_groups):
            current_default_index = i % len(g10_colors_hex)
            default_color_hex = g10_colors_hex[current_default_index]
            
            # Use columns for layout: [Color Selectbox] [Color Block & Name]
            # Adjust column width to give more space to the label part
            c1, c2 = st.columns([1.5, 3])
            
            with c1:
                picked_color_hex = st.selectbox(
                    "Color",
                    g10_colors_hex,
                    index=current_default_index,
                    key=f"sel_{group}",
                    format_func=lambda x: g10_color_names[x],
                    label_visibility="collapsed"
                )
            
            with c2:
                # Display the Color Block and Group Name
                st.markdown(
                    f"""
                    <div style="display: flex; align-items: center; height: 38px;">
                        <div style="width: 24px; height: 24px; background-color: {picked_color_hex}; border-radius: 4px; border: 1px solid #ccc; margin-right: 12px; box-shadow: 0 1px 2px rgba(0,0,0,0.1);"></div>
                        <span style="font-weight: 500; font-size: 14px;">{group}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            
            color_map[group] = picked_color_hex
    
    # --- Data Template Download ---
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Data Template")
    
    # Read the template file
    template_path = "data-template.xlsx"
    if os.path.exists(template_path):
        with open(template_path, "rb") as template_file:
            template_data = template_file.read()
            st.sidebar.download_button(
                label="Download Data Template",
                data=template_data,
                file_name="data-template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    else:
        st.sidebar.warning("Template file not found.")

    # --- Main Page: Visualization ---
    
    # Calculate default Y-axis range based on data
    volume_max = df['Volume'].max()
    volume_min = df['Volume'].min()
    
    # Default Y max: 15% higher than max datapoint (between 10-20%)
    default_y_max = int(volume_max * 1.15)
    # Default Y min: 0
    default_y_min = 0
    
    # Dimensions & Scale Settings (Compact Bar)
    st.markdown("### Chart Settings")
    
    # Create columns with limited width for inputs
    col_d1, col_d2, col_spacer1 = st.columns([1, 1, 5])
    with col_d1:
        chart_width = st.number_input("Width (px)", value=800, step=50)
    with col_d2:
        chart_height = st.number_input("Height (px)", value=600, step=50)
    
    col_d3, col_d4, col_spacer2 = st.columns([1, 1, 5])
    with col_d3:
        y_min = st.number_input("Y Min", value=default_y_min, step=10)
    with col_d4:
        y_max = st.number_input("Y Max", value=default_y_max, step=10)
    
    # Always apply range
    y_range = [y_min, y_max]

    st.markdown("---")

    # Create a copy of dataframe for labeling
    df_labeled = df.copy()
    
    # Apply outer group labels
    df_labeled[x_axis_col] = df_labeled[x_axis_col].map(outer_group_labels)
    
    # Apply inner group labels
    df_labeled[color_col] = df_labeled[color_col].map(inner_group_labels)
    
    # Build hover data
    hover_data = []
    if 'Comments' in df.columns:
        hover_data.append('Comments')
    
    try:
        # Use inner group for x-axis, outer group for facet columns
        # This way x-axis shows inner group values (operator 1, operator 2)
        # and outer group creates separate columns (target volume 50, target volume 100)
        fig = px.box(
            df_labeled,
            x=color_col,  # Inner group on x-axis
            y='Volume', # Hardcoded
            facet_col=x_axis_col,  # Outer group as facets
            color=color_col,
            points=points_map[points_display],
            notched=notched,
            hover_data=hover_data,
            color_discrete_map={inner_group_labels[k]: v for k, v in color_map.items()},
            width=chart_width,
            height=chart_height,
            title=chart_title
        )
        
        # Apply labels and layout updates
        fig.update_layout(
            width=chart_width,
            height=chart_height,
            xaxis_title="",  # Remove x-axis title
            yaxis_title=y_label,
            legend_title=""  # Remove legend title
        )
        
        # Update facet column titles to show only outer group labels (remove column name)
        fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1] if "=" in a.text else a.text))
        
        # Remove any x-axis category title by updating all x-axes
        for axis in fig.layout:
            if 'xaxis' in axis.lower() and axis != 'xaxis':
                fig.layout[axis].title.text = ""
        
        if y_range:
            fig.update_yaxes(range=y_range)
            
        st.plotly_chart(fig, use_container_width=False)
        
        # --- Statistics Summary Table ---
        st.markdown("---")
        st.markdown("### Statistics Summary")
        
        # Calculate statistics for each group combination, organized by outer then inner
        stats_by_outer = {}
        
        # Group by outer group and inner group
        grouped = df_labeled.groupby([x_axis_col, color_col])['Volume']
        
        for (outer_val, inner_val), group_data in grouped:
            if outer_val not in stats_by_outer:
                stats_by_outer[outer_val] = {}
            
            n_samples = len(group_data)
            mean_val = group_data.mean()
            std_val = group_data.std()
            cv_val = (std_val / mean_val * 100) if mean_val != 0 else 0  # Coefficient of Variation as percentage
            
            stats_by_outer[outer_val][inner_val] = {
                '# Samples': n_samples,
                'Mean': round(mean_val, 2),
                'Std Dev': round(std_val, 2),
                'CV (%)': round(cv_val, 2)
            }
        
        # Calculate pooled statistics (all data combined)
        pooled_n = len(df_labeled['Volume'])
        pooled_mean = df_labeled['Volume'].mean()
        pooled_std = df_labeled['Volume'].std()
        pooled_cv = (pooled_std / pooled_mean * 100) if pooled_mean != 0 else 0
        
        # Build HTML table with merged header cells (smaller font and narrower width, left-aligned)
        html_table = '<table style="border-collapse: collapse; width: auto; max-width: 80%; font-family: Arial, sans-serif; font-size: 12px;">'
        
        # First header row: Outer groups with merged cells
        html_table += '<thead><tr style="background-color: #f0f0f0;">'
        html_table += '<th style="border: 1px solid #ddd; padding: 6px; text-align: left; font-size: 12px;">Statistic</th>'
        
        outer_groups = sorted(stats_by_outer.keys())
        for outer_val in outer_groups:
            inner_count = len(stats_by_outer[outer_val])
            html_table += f'<th colspan="{inner_count}" style="border: 1px solid #ddd; padding: 6px; text-align: center; font-size: 12px;">{outer_val}</th>'
        
        html_table += '<th style="border: 1px solid #ddd; padding: 6px; text-align: center; font-size: 12px;">Pooled</th>'
        html_table += '</tr>'
        
        # Second header row: Inner groups
        html_table += '<tr style="background-color: #f0f0f0;">'
        html_table += '<th style="border: 1px solid #ddd; padding: 6px; text-align: left; font-size: 12px;"></th>'  # Empty cell above Statistic
        
        for outer_val in outer_groups:
            for inner_val in sorted(stats_by_outer[outer_val].keys()):
                html_table += f'<th style="border: 1px solid #ddd; padding: 6px; text-align: center; font-size: 12px;">{inner_val}</th>'
        
        html_table += '<th style="border: 1px solid #ddd; padding: 6px; text-align: center; font-size: 12px;"></th>'  # Empty cell above Pooled
        html_table += '</tr></thead>'
        
        # Data rows
        html_table += '<tbody>'
        stats_order = ['# Samples', 'Mean', 'Std Dev', 'CV (%)']
        for stat in stats_order:
            html_table += '<tr>'
            html_table += f'<td style="border: 1px solid #ddd; padding: 6px; font-weight: bold; font-size: 12px;">{stat}</td>'
            
            # Data for each outer/inner combination
            for outer_val in outer_groups:
                for inner_val in sorted(stats_by_outer[outer_val].keys()):
                    value = stats_by_outer[outer_val][inner_val][stat]
                    html_table += f'<td style="border: 1px solid #ddd; padding: 6px; text-align: center; font-size: 12px;">{value}</td>'
            
            # Pooled data
            if stat == '# Samples':
                pooled_value = pooled_n
            elif stat == 'Mean':
                pooled_value = round(pooled_mean, 2)
            elif stat == 'Std Dev':
                pooled_value = round(pooled_std, 2)
            elif stat == 'CV (%)':
                pooled_value = round(pooled_cv, 2)
            
            html_table += f'<td style="border: 1px solid #ddd; padding: 6px; text-align: center; font-size: 12px;">{pooled_value}</td>'
            html_table += '</tr>'
        
        html_table += '</tbody></table>'
        
        st.markdown(html_table, unsafe_allow_html=True)
        
    except Exception as e:
        st.error(f"Error creating plot: {e}")

if __name__ == "__main__":
    main()
