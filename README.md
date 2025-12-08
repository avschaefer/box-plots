# Box Plot Generator

A Streamlit application for generating box plots from experimental data. This tool allows users to visualize and analyze data with customizable grouping, filtering, and statistical summaries.

## Features

- **Data Upload**: Upload Excel files (`.xlsx`) containing experimental data.
- **Data Template**: Download a standardized data template directly from the app.
- **Flexible Grouping**:
  - **Outer Group**: Facets the chart into separate columns (e.g., Target Volume).
  - **Inner Group**: Groups data within each facet (e.g., Operator).
- **Filtering**: Filter data by Experiment ID.
- **Customizable Visualization**:
  - Adjustable chart dimensions (width/height).
  - Custom Y-axis range.
  - Toggle point display (All, Outliers Only, None).
  - Notched box plots.
  - Custom color mapping with G10 palette.
  - Editable chart titles and axis labels.
- **Statistical Summary**: Automatically generates a table showing sample count, mean, standard deviation, and coefficient of variation (CV%) for each group and pooled data.

## Installation

1.  **Clone the repository** or download the source code.
2.  **Install the required dependencies**:

    ```bash
    pip install -r requirements.txt
    ```

## Usage

1.  **Run the Streamlit app**:

    ```bash
    streamlit run app.py
    ```

2.  **Upload Data**:
    - Use the sidebar to upload your Excel file.
    - If no file is uploaded, the app checks for a default `date-entry.xlsx` file in the directory.
    - A template is available for download in the sidebar ("Download Data Template").

3.  **Configure Plot**:
    - Select **Experiment ID(s)** to filter the data.
    - Choose **Outer Group** and **Inner Group** for categorization.
    - Adjust labels, styling, and dimensions in the sidebar sections.

## Data Format

The application expects an Excel file with a sheet named `Data-Entry` (or falls back to the first sheet).
Key columns detected:
- **Numeric**: `Volume`, `Weight`, `Density`, `Viscosity`
- **Categorical**: `Fluid`, `Device`, `Operator`, `Target Volume` (and variations like `Target_Volume`)
- **ID**: `Experiment ID`

Ensure your data includes a `Volume` column as it is the primary metric for the box plots.

## Dependencies

-   `streamlit`
-   `pandas`
-   `plotly`
-   `openpyxl`
