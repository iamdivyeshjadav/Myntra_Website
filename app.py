
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------- PAGE SETTINGS ----------------
st.set_page_config(
    page_title="Myntra Commerce Dashboard",
    page_icon="🛍️",
    layout="wide"
)

DATA = Path(__file__).parent / "data"

# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data():
    orders = pd.read_csv(DATA / "myntra_orders_master.csv")
    products = pd.read_csv(DATA / "myntra_product_catalog.csv")
    web = pd.read_csv(DATA / "myntra_web_catalog.csv")

    orders["Order_Date"] = pd.to_datetime(
        orders["Order_Date"], errors="coerce", dayfirst=True
    )

    numeric_columns = [
        "Quantity", "Selling_Price", "Gross_Merchandise_Value",
        "Discount", "Net_Revenue"
    ]

    for column in numeric_columns:
        orders[column] = pd.to_numeric(
            orders[column], errors="coerce"
        ).fillna(0)

    for column in ["XS", "S", "M", "L", "XL"]:
        products[column] = pd.to_numeric(
            products[column], errors="coerce"
        ).fillna(0)

    products = products.drop_duplicates("SKU")
    web = web.drop_duplicates("SKU")

    catalog = products.merge(
        web[["SKU", "Web_Rating", "Review_Count"]],
        on="SKU",
        how="left"
    )

    return orders, catalog


st.title("🛍️ MYNTRA COMMERCE INTELLIGENCE")
st.caption("Sales, product and order performance dashboard")

try:
    orders, catalog = load_data()
except FileNotFoundError as error:
    st.error(
        "A required CSV file is missing. Check that all three CSV files "
        "are inside the data folder."
    )
    st.code(str(error))
    st.stop()

# ---------------- SIDEBAR ----------------
st.sidebar.title("MYNTRA")
st.sidebar.caption("DASHBOARD MENU")

page = st.sidebar.radio(
    "Select Page",
    ["Sales Overview", "Product Analysis", "Data Explorer"]
)

st.sidebar.divider()
st.sidebar.subheader("Dashboard Filters")

valid_dates = orders["Order_Date"].dropna()

if valid_dates.empty:
    st.error("No valid order dates were found in the master CSV.")
    st.stop()

start_date = valid_dates.min().date()
end_date = valid_dates.max().date()

date_range = st.sidebar.date_input(
    "Order Date Range",
    value=(start_date, end_date),
    min_value=start_date,
    max_value=end_date
)


def filter_options(column):
    options = sorted(orders[column].dropna().astype(str).unique())
    return st.sidebar.multiselect(
        column.replace("_", " "),
        options
    )


brands = filter_options("Brand_Name")
categories = filter_options("Category")
city_tiers = filter_options("City_Tier")
statuses = filter_options("Order_Status")
genders = filter_options("Gender")

# ---------------- APPLY FILTERS ----------------
filtered = orders.copy()

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start, end = date_range
    filtered = filtered[
        (filtered["Order_Date"].dt.date >= start) &
        (filtered["Order_Date"].dt.date <= end)
    ]

if brands:
    filtered = filtered[filtered["Brand_Name"].isin(brands)]

if categories:
    filtered = filtered[filtered["Category"].isin(categories)]

if city_tiers:
    filtered = filtered[filtered["City_Tier"].isin(city_tiers)]

if statuses:
    filtered = filtered[filtered["Order_Status"].isin(statuses)]

if genders:
    filtered = filtered[filtered["Gender"].isin(genders)]

st.sidebar.caption(f"{len(filtered):,} order rows after filters")

# ---------------- COMMON FUNCTIONS ----------------
def money(value):
    return f"₹{value:,.0f}"


def show_kpis(data):
    revenue = data["Net_Revenue"].sum()
    total_orders = data["Order_ID"].nunique()
    units = data["Quantity"].sum()
    average_order = revenue / total_orders if total_orders else 0

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Net Revenue", money(revenue))
    c2.metric("Total Orders", f"{total_orders:,}")
    c3.metric("Units Ordered", f"{units:,.0f}")
    c4.metric("Average Order Value", money(average_order))


# ---------------- SALES OVERVIEW ----------------
if page == "Sales Overview":

    st.header("📊 Sales Overview")

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        monthly = filtered.dropna(subset=["Order_Date"]).copy()
        monthly["Month"] = (
            monthly["Order_Date"].dt.to_period("M").astype(str)
        )

        trend = (
            monthly.groupby("Month", as_index=False)["Net_Revenue"]
            .sum()
            .sort_values("Month")
        )

        fig = px.area(
            trend,
            x="Month",
            y="Net_Revenue",
            title="Monthly Net Revenue",
            markers=True
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        status = (
            filtered.groupby("Order_Status", as_index=False)["Order_ID"]
            .nunique()
        )

        fig = px.pie(
            status,
            names="Order_Status",
            values="Order_ID",
            hole=0.5,
            title="Order Status"
        )
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    with left:
        brand_data = (
            filtered.groupby("Brand_Name", as_index=False)["Net_Revenue"]
            .sum()
            .nlargest(10, "Net_Revenue")
            .sort_values("Net_Revenue")
        )

        fig = px.bar(
            brand_data,
            x="Net_Revenue",
            y="Brand_Name",
            orientation="h",
            title="Top 10 Brands by Revenue"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        city_data = (
            filtered.groupby("City_Tier", as_index=False)["Net_Revenue"]
            .sum()
        )

        fig = px.bar(
            city_data,
            x="City_Tier",
            y="Net_Revenue",
            color="City_Tier",
            title="Revenue by City Tier"
        )
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    with left:
        category_data = (
            filtered.groupby("Category", as_index=False)["Net_Revenue"]
            .sum()
            .nlargest(10, "Net_Revenue")
            .sort_values("Net_Revenue")
        )

        fig = px.bar(
            category_data,
            x="Net_Revenue",
            y="Category",
            orientation="h",
            title="Top Categories by Revenue"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        gender_data = (
            filtered.groupby("Gender", as_index=False)["Net_Revenue"]
            .sum()
        )

        fig = px.pie(
            gender_data,
            names="Gender",
            values="Net_Revenue",
            hole=0.5,
            title="Revenue by Gender"
        )
        st.plotly_chart(fig, use_container_width=True)


# ---------------- PRODUCT ANALYSIS ----------------
elif page == "Product Analysis":

    st.header("📦 Product Analysis")

    product_data = filtered.merge(
        catalog,
        on="SKU",
        how="left",
        suffixes=("", "_catalog")
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Products in Orders", f"{product_data['SKU'].nunique():,}")
    c2.metric("Catalog Products", f"{catalog['SKU'].nunique():,}")

    average_rating = catalog["Web_Rating"].mean()
    c3.metric(
        "Average Web Rating",
        f"{average_rating:.2f} / 5" if pd.notna(average_rating) else "N/A"
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        category_revenue = (
            product_data.groupby("Category", as_index=False)["Net_Revenue"]
            .sum()
            .nlargest(10, "Net_Revenue")
            .sort_values("Net_Revenue")
        )

        fig = px.bar(
            category_revenue,
            x="Net_Revenue",
            y="Category",
            orientation="h",
            title="Category Revenue"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        sizes = ["XS", "S", "M", "L", "XL"]

        inventory = pd.DataFrame({
            "Size": sizes,
            "Inventory": [catalog[size].sum() for size in sizes]
        })

        fig = px.bar(
            inventory,
            x="Size",
            y="Inventory",
            title="Size-wise Inventory"
        )
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    with left:
        season_inventory = (
            catalog.groupby("Season")[["XS", "S", "M", "L", "XL"]]
            .sum()
            .reset_index()
        )

        season_long = season_inventory.melt(
            id_vars="Season",
            var_name="Size",
            value_name="Units"
        )

        fig = px.bar(
            season_long,
            x="Size",
            y="Units",
            color="Season",
            barmode="group",
            title="Inventory by Season and Size"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        top_brands = (
            product_data.groupby("Brand_Name", as_index=False)["Quantity"]
            .sum()
            .nlargest(10, "Quantity")
            .sort_values("Quantity")
        )

        fig = px.bar(
            top_brands,
            x="Quantity",
            y="Brand_Name",
            orientation="h",
            title="Top Brands by Units Ordered"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Product Details")

    product_table = (
        product_data.groupby(
            ["SKU", "Product_Name", "Brand_Name", "Category"],
            as_index=False
        )
        .agg(
            Orders=("Order_ID", "nunique"),
            Units=("Quantity", "sum"),
            Net_Revenue=("Net_Revenue", "sum")
        )
        .sort_values("Net_Revenue", ascending=False)
    )

    st.dataframe(product_table, use_container_width=True, hide_index=True)


# ---------------- DATA EXPLORER ----------------
elif page == "Data Explorer":

    st.header("🔎 Data Explorer")

    st.write("Explore your filtered Myntra order records.")

    st.metric("Filtered Records", f"{len(filtered):,}")

    st.dataframe(
        filtered.sort_values("Order_Date", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    csv_data = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="⬇ Download Filtered Orders",
        data=csv_data,
        file_name="myntra_filtered_orders.csv",
        mime="text/csv"
    )

# ---------------- FOOTER ----------------
st.divider()
st.caption("Myntra Commerce Intelligence | Built with Python, Streamlit and Plotly")
